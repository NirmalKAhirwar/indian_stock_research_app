from __future__ import annotations

import queue
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta

import typer
from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from sqlalchemy import or_, select

from .client import ScreenerClient
from .config import settings
from .db import init_db, session_scope
from .factors import compute_all_metrics, load_metrics_frame
from .models import Company, CrawlTask, FactorScore, Price
from .parser import parse_company_page
from .rules import load_rules, run_screen
from .scoring import persist_scores, score_frame
from .scraper import (
    crawl_summary,
    fetch_company_page,
    fetch_parsed_company,
    fetch_price_payload,
    save_company,
    save_prices,
    scrape_prices,
    seed_crawl_tasks,
)
from .universe import nse_refs, sitemap_refs

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="StockLab: personal Indian equity screener (Screener.in public data).",
)
console = Console()


def _cell(value) -> str:  # noqa: ANN001
    """String for a table cell, treating None/NaN as empty."""
    if value is None:
        return ""
    try:
        if value != value:  # NaN
            return ""
    except (TypeError, ValueError):
        pass
    return str(value)


def _fmt(value, digits: int = 1) -> str:  # noqa: ANN001
    if value is None:
        return "-"
    try:
        if value != value:  # NaN
            return "-"
    except (TypeError, ValueError):
        pass
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def _task_rank(slug: str) -> int:
    """Crawl canonical symbol URLs before numeric BSE codes and internal ids."""
    if slug.startswith("id/"):
        return 2
    if slug.isdigit():
        return 1
    return 0


def _known_company_id(session, task: CrawlTask) -> int | None:
    """Return an existing company id for non-canonical sitemap URLs.

    The sitemap lists the same company under a symbol, a numeric BSE code and an
    internal ``id/{id}`` URL. Once we have the company, those duplicates can be
    marked done without another HTTP request.
    """
    slug = task.slug
    if slug.startswith("id/"):
        try:
            company_id = int(slug[3:])
        except ValueError:
            return None
        return company_id if session.get(Company, company_id) is not None else None
    if slug.isdigit():
        return session.scalar(select(Company.id).where(Company.bse_code == slug))
    return None


# SQLite allows a single writer. Parallel workers fetch over the network at the
# same time, then briefly take this lock to commit, so writes never interleave.
_DB_WRITE_LOCK = threading.Lock()


def _mark_failed(slug: str, exc: Exception) -> None:
    with _DB_WRITE_LOCK:
        with session_scope() as session:
            task = session.get(CrawlTask, slug)
            if task is not None:
                task.status = "failed"
                task.attempts += 1
                task.last_error = str(exc)[:500]


def _crawl_one(
    client: ScreenerClient,
    slug: str,
    *,
    prices: bool,
) -> tuple[str, int]:
    """Crawl a single task: network first, then a short serialized DB write.

    Returns ``(status, price_rows)`` where status is ``ok`` / ``failed`` /
    ``skipped``. Network I/O runs in parallel across workers; database commits
    are serialized because SQLite has one writer.
    """
    with session_scope() as session:
        task = session.get(CrawlTask, slug)
        if task is None:
            return "skipped", 0
        url = task.url
        known_id = _known_company_id(session, task)
        need_prices = False
        if known_id is not None and prices:
            need_prices = (
                session.scalar(
                    select(Price.id).where(Price.company_id == known_id).limit(1)
                )
                is None
            )

    parsed = None
    final_url = url
    price_payload = None
    try:
        if known_id is not None:
            if need_prices:
                price_payload = fetch_price_payload(client, known_id)
        else:
            parsed, final_url = fetch_parsed_company(client, url)
            if prices:
                price_payload = fetch_price_payload(client, parsed.screener_id)
    except Exception as exc:  # noqa: BLE001
        _mark_failed(slug, exc)
        return "failed", 0

    scraped = 0
    try:
        with _DB_WRITE_LOCK:
            with session_scope() as session:
                if known_id is not None:
                    company_id = known_id
                else:
                    assert parsed is not None
                    company = save_company(session, parsed, final_url)
                    company_id = company.id
                if price_payload is not None:
                    scraped = save_prices(session, company_id, price_payload)
                task = session.get(CrawlTask, slug)
                if task is not None:
                    task.status = "done"
                    task.last_error = None
                    if known_id is None:
                        task.attempts += 1
                        task.url = final_url
        return "ok", scraped
    except Exception as exc:  # noqa: BLE001
        _mark_failed(slug, exc)
        return "failed", 0


@app.command()
def init() -> None:
    """Create data directories and the SQLite schema."""
    settings.ensure_dirs()
    init_db()
    console.print(f"[green]initialised[/green] database at {settings.db_path}")


@app.command()
def auth() -> None:
    """Check whether cookies.json holds a logged-in Screener session."""
    with ScreenerClient() as client:
        ok, message = client.check_auth()
    style = "green" if ok else "yellow"
    console.print(f"[{style}]authenticated={ok}[/{style}] {message}")


@app.command("universe")
def universe_cmd() -> None:
    """Show how many companies are discoverable from each source."""
    with ScreenerClient() as client:
        sitemap = sitemap_refs(client)
        nse = nse_refs(client)
    console.print(f"sitemap: {len(sitemap)} company URLs")
    console.print(f"nse equity list: {len(nse)} symbols")
    console.print(f"symbols: {sum(1 for r in sitemap if not r['slug'].startswith('id/') and not r['slug'].isdigit())}")
    console.print(f"bse numeric: {sum(1 for r in sitemap if r['slug'].isdigit())}")
    console.print(f"internal ids: {sum(1 for r in sitemap if r['slug'].startswith('id/'))}")


@app.command()
def seed(
    source: str = typer.Option("nse", help="nse, sitemap, or all"),
) -> None:
    """Populate the crawl queue.

    ``nse`` is the fast path (largest liquid names). ``sitemap`` adds the long
    tail of BSE-only and older listings. ``all`` combines both, de-duplicated by
    slug, and is what a full-universe crawl needs.
    """
    settings.ensure_dirs()
    init_db()
    if source not in ("nse", "sitemap", "all"):
        raise typer.BadParameter("source must be 'nse', 'sitemap' or 'all'")
    with ScreenerClient() as client, session_scope() as session:
        refs: list[dict[str, str]] = []
        if source in ("nse", "all"):
            refs.extend(nse_refs(client))
        if source in ("sitemap", "all"):
            refs.extend(sitemap_refs(client))
        added = seed_crawl_tasks(session, refs)
        session.commit()
    console.print(f"[green]queued {added}[/green] new companies from {source}")


@app.command()
def crawl(
    limit: int = typer.Option(50, help="Max companies to crawl in this run (0 = no limit)"),
    symbols: str = typer.Option("", help="Comma-separated symbols, e.g. TCS,INFY"),
    prices: bool = typer.Option(True, "--prices/--no-prices"),
    retry_failed: bool = typer.Option(False, help="Also retry previously failed tasks"),
    all_: bool = typer.Option(False, "--all", help="Drain the whole queue, resumable"),
    concurrency: int = typer.Option(
        4,
        "--concurrency",
        "-c",
        min=1,
        max=16,
        help="Parallel workers; aggregate rate is roughly concurrency / 1.2 req/s",
    ),
    delay: float | None = typer.Option(
        None,
        help="Per-worker delay in seconds (default: STOCKLAB_REQUEST_DELAY_SECONDS)",
    ),
) -> None:
    """Crawl company pages and (optionally) price history.

    Safe to interrupt and re-run: completed tasks are marked ``done`` and never
    fetched twice (outside the page cache). Use ``--all`` for a full-universe run.

    Each worker behaves like a polite single crawler, so ``-c 4`` is about four
    times faster but also makes roughly four times as many requests per second.
    Lower it if Screener starts returning 429s.
    """
    settings.ensure_dirs()
    init_db()
    if all_:
        limit = 0
    worker_delay = settings.request_delay_seconds if delay is None else max(0.0, delay)

    with session_scope() as session:
        if symbols:
            refs = [
                {"slug": symbol.strip().upper(), "url": f"/company/{symbol.strip().upper()}/consolidated/"}
                for symbol in symbols.split(",")
                if symbol.strip()
            ]
            seed_crawl_tasks(session, refs)
            session.commit()

        statuses = ["pending", "failed"] if retry_failed else ["pending"]
        pending_slugs = list(
            session.scalars(
                select(CrawlTask.slug)
                .where(CrawlTask.status.in_(statuses))
            )
        )
    pending_slugs.sort(key=lambda slug: (_task_rank(slug), slug))
    tasks = pending_slugs if not limit else pending_slugs[:limit]
    if not tasks:
        console.print("[yellow]no tasks to crawl; run `stocklab seed --source all` first[/yellow]")
        return

    if concurrency > 1:
        console.print(
            f"[cyan]parallel crawl[/cyan] workers={concurrency} "
            f"delay={worker_delay:.2f}s ≈ {concurrency / worker_delay:.1f} req/s"
        )

    # Symbols first, then BSE codes, then internal ids. Completing each phase
    # before the next means duplicate URLs resolve to an existing company and
    # are skipped without another page fetch.
    phases = [
        ("symbols", [slug for slug in tasks if _task_rank(slug) == 0]),
        ("bse", [slug for slug in tasks if _task_rank(slug) == 1]),
        ("ids", [slug for slug in tasks if _task_rank(slug) == 2]),
    ]

    ok = failed = price_rows = 0
    progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TextColumn("ok={task.fields[ok]} fail={task.fields[fail]}"),
        TimeElapsedColumn(),
        console=console,
    )
    with progress:
        bar = progress.add_task(
            f"crawling ×{concurrency}", total=len(tasks), ok=0, fail=0
        )

        def record(status: str, scraped: int) -> None:
            nonlocal ok, failed, price_rows
            price_rows += scraped
            if status == "ok":
                ok += 1
            elif status == "failed":
                failed += 1

        if concurrency <= 1:
            client = ScreenerClient(delay=worker_delay)
            try:
                for phase_name, phase in phases:
                    progress.update(bar, description=f"{phase_name:<14}")
                    for slug in phase:
                        status, scraped = _crawl_one(client, slug, prices=prices)
                        record(status, scraped)
                        progress.update(
                            bar,
                            advance=1,
                            ok=ok,
                            fail=failed,
                            description=f"{slug:<14}",
                        )
            finally:
                client.close()
        else:
            client_pool: queue.Queue[ScreenerClient] = queue.Queue()
            for _ in range(concurrency):
                client_pool.put(ScreenerClient(delay=worker_delay))

            def worker(slug: str) -> tuple[str, int]:
                client = client_pool.get()
                try:
                    return _crawl_one(client, slug, prices=prices)
                finally:
                    client_pool.put(client)

            try:
                with ThreadPoolExecutor(max_workers=concurrency) as executor:
                    for phase_name, phase in phases:
                        if not phase:
                            continue
                        progress.update(bar, description=f"{phase_name:<14}")
                        futures = {
                            executor.submit(worker, slug): slug for slug in phase
                        }
                        for future in as_completed(futures):
                            status, scraped = future.result()
                            record(status, scraped)
                            progress.update(bar, advance=1, ok=ok, fail=failed)
            finally:
                while not client_pool.empty():
                    client_pool.get_nowait().close()

    console.print(
        f"[green]crawled {ok}[/green] ok, [red]{failed}[/red] failed, "
        f"{price_rows:,} price rows"
    )
    with session_scope() as session:
        console.print(crawl_summary(session))


@app.command()
def refresh(
    days: float = typer.Option(7, help="Re-crawl companies not updated in N days (0 = all)"),
    limit: int = typer.Option(0, help="Max companies to refresh this run (0 = all)"),
    prices: bool = typer.Option(True, "--prices/--no-prices"),
    null_sector: bool = typer.Option(
        False, "--null-sector", help="Only companies missing a sector (repair pass)"
    ),
) -> None:
    """Refresh stale company pages, bypassing the HTTP cache.

    The initial ``crawl`` only visits tasks that are still pending. Use this
    weekly (or after results season) to update fundamentals and price history.
    Use ``--null-sector`` to re-fetch companies whose sector/industry block was
    missing from their consolidated page.
    """
    settings.ensure_dirs()
    init_db()
    cutoff = datetime.utcnow() - timedelta(days=days) if days else None

    with session_scope() as session:
        query = select(Company.id).where(Company.is_active.is_(True))
        if null_sector:
            query = query.where(Company.sector.is_(None))
        elif cutoff is not None:
            query = query.where(
                or_(Company.last_updated.is_(None), Company.last_updated < cutoff)
            )
        company_ids = list(
            session.scalars(query.order_by(Company.last_updated.asc()))
        )
    if limit:
        company_ids = company_ids[:limit]
    if not company_ids:
        console.print("[green]everything is fresh[/green]")
        return

    ok = failed = price_rows = 0
    progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TextColumn("ok={task.fields[ok]} fail={task.fields[fail]}"),
        TimeElapsedColumn(),
        console=console,
    )
    with ScreenerClient() as client, progress:
        bar = progress.add_task("refreshing", total=len(company_ids), ok=0, fail=0)
        for company_id in company_ids:
            with session_scope() as session:
                company = session.get(Company, company_id)
                if company is None:
                    continue
                url = company.url or (
                    f"/company/{company.slug}/consolidated/" if company.slug else None
                )
                if not url:
                    continue
                progress.update(bar, description=f"{(company.slug or '')[:14]:<14}")
            scraped_prices = 0
            try:
                with session_scope() as session:
                    updated = fetch_company_page(
                        client, session, url, use_cache=False
                    )
                    if prices:
                        scraped_prices = scrape_prices(
                            client, session, updated.id, use_cache=False
                        )
                price_rows += scraped_prices
                ok += 1
            except Exception as exc:  # noqa: BLE001
                failed += 1
                with session_scope() as session:
                    company = session.get(Company, company_id)
                    if company is not None:
                        company.last_error = str(exc)[:500]
            progress.update(bar, advance=1, ok=ok, fail=failed)

    console.print(
        f"[green]refreshed {ok}[/green] ok, [red]{failed}[/red] failed, "
        f"{price_rows:,} price rows"
    )


@app.command("parse-test")
def parse_test(symbol: str) -> None:
    """Fetch one company and print a parser summary."""
    url = f"/company/{symbol.upper()}/consolidated/"
    with ScreenerClient() as client:
        result = client.get(url, ttl_hours=None)
        parsed = parse_company_page(result.text, url=url)
    console.print(f"[bold]{parsed.name}[/bold] (id={parsed.screener_id})")
    console.print(f"sector={parsed.sector} industry={parsed.industry}")
    console.print(f"annual={len(parsed.annual)} quarterly={len(parsed.quarterly)} ratios={len(parsed.ratios)}")
    console.print({k: v for k, v in parsed.top.items() if v is not None})


@app.command()
def factors() -> None:
    """Recompute factor scores for every active company."""
    settings.ensure_dirs()
    init_db()
    with session_scope() as session:
        frame = compute_all_metrics(session)
        if frame.empty:
            console.print("[yellow]no companies yet; run `stocklab crawl` first[/yellow]")
            return
        scored = score_frame(frame)
        saved = persist_scores(session, scored)
    table = Table(title=f"Scored {saved} companies", expand=False)
    factor_columns = (
        ("Sym", "nse_code", "left"),
        ("Company", "name", "left"),
        ("Sector", "sector", "left"),
        ("G", "growth", "right"),
        ("Q", "quality", "right"),
        ("M", "momentum", "right"),
        ("V", "valuation", "right"),
        ("R", "risk", "right"),
        ("Score", "composite", "right"),
    )
    for header, key, justify in factor_columns:
        table.add_column(
            header,
            justify=justify,
            no_wrap=True,
            overflow="ellipsis",
            max_width=30 if key == "name" else 20 if key == "sector" else 6,
            min_width=4 if justify == "right" else None,
        )
    for _, row in scored.sort_values("composite", ascending=False).head(15).iterrows():
        table.add_row(
            _cell(row.get("nse_code")),
            _cell(row.get("name"))[:30],
            _cell(row.get("sector"))[:20],
            *[
                _fmt(row.get(column))
                for column in ("growth", "quality", "momentum", "valuation", "risk", "composite")
            ],
        )
    console.print(table)


@app.command()
def screen(
    rules: str = typer.Argument(..., help="Path to a screen YAML file"),
    limit: int = typer.Option(25, help="Rows to return"),
    out: str = typer.Option("", help="CSV output path"),
) -> None:
    """Run a screener rule file against the stored factor database."""
    settings.ensure_dirs()
    init_db()
    with session_scope() as session:
        frame = load_metrics_frame(session)
        if frame.empty:
            console.print("[yellow]no companies yet; run `stocklab crawl` first[/yellow]")
            return
        if "composite" not in frame or frame["composite"].isna().any():
            scored = score_frame(compute_all_metrics(session))
            persist_scores(session, scored)
            session.flush()
            session.commit()
            frame = load_metrics_frame(session)

        config = load_rules(rules)
        result = run_screen(
            frame,
            config.get("filters", {}),
            limit=limit,
            sort_by=config.get("sort_by", "composite"),
        )

    title = config.get("name", "Screen")
    table = Table(title=f"{title} — {len(result)} matches", expand=False)
    screen_columns = (
        ("Sym", "nse_code", "left"),
        ("Company", "name", "left"),
        ("Sector", "sector", "left"),
        ("Mcap", "mcap_cr", "right"),
        ("G", "growth", "right"),
        ("Q", "quality", "right"),
        ("M", "momentum", "right"),
        ("V", "valuation", "right"),
        ("R", "risk", "right"),
        ("Score", "composite", "right"),
    )
    for header, key, justify in screen_columns:
        table.add_column(
            header,
            justify=justify,
            no_wrap=True,
            overflow="ellipsis",
            max_width=30 if key == "name" else 20 if key == "sector" else 8,
            min_width=4 if justify == "right" else None,
        )

    for _, row in result.iterrows():
        table.add_row(
            _cell(row.get("nse_code")),
            _cell(row.get("name"))[:30],
            _cell(row.get("sector"))[:20],
            _fmt(row.get("market_cap_cr"), 0),
            _fmt(row.get("growth")),
            _fmt(row.get("quality")),
            _fmt(row.get("momentum")),
            _fmt(row.get("valuation")),
            _fmt(row.get("risk")),
            _fmt(row.get("composite")),
        )
    console.print(table)

    if out:
        output_path = out
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(settings.exports_dir / f"{title.lower().replace(' ', '_')}_{stamp}.csv")
    result.to_csv(output_path, index=False)
    console.print(f"[green]saved[/green] {output_path}")


@app.command("export")
def export_cmd(
    out: str = typer.Option("", help="CSV path (default: data/exports/universe_<timestamp>.csv)"),
    limit: int = typer.Option(0, help="Rows to write (0 = all)"),
    rescore: bool = typer.Option(False, "--rescore", help="Recompute factor scores first"),
) -> None:
    """Write the scored universe to a ranked CSV."""
    settings.ensure_dirs()
    init_db()
    with session_scope() as session:
        frame = None if rescore else load_metrics_frame(session)
        needs_score = (
            frame is None
            or frame.empty
            or "composite" not in frame
            or frame["composite"].isna().any()
        )
        if needs_score:
            raw = compute_all_metrics(session)
            if raw.empty:
                console.print("[yellow]no companies yet; run `stocklab crawl` first[/yellow]")
                return
            frame = score_frame(raw)
            persist_scores(session, frame)
            session.commit()

        assert frame is not None
        frame = frame.sort_values("composite", ascending=False, na_position="last")
        frame.insert(0, "rank", range(1, len(frame) + 1))
        if limit:
            frame = frame.head(limit)

    output_path = (
        out
        or str(settings.exports_dir / f"universe_{datetime.now():%Y%m%d_%H%M%S}.csv")
    )
    frame.to_csv(output_path, index=False)
    console.print(f"[green]exported {len(frame):,} rows[/green] → {output_path}")


@app.command()
def stats() -> None:
    """Show database and crawl status."""
    init_db()
    with session_scope() as session:
        companies = session.query(Company).count()
        active = session.query(Company).filter(Company.is_active.is_(True)).count()
        scored = (
            session.query(FactorScore)
            .join(Company, Company.id == FactorScore.company_id)
            .filter(Company.is_active.is_(True))
            .count()
        )
        summary = crawl_summary(session)
    console.print(f"companies: {companies} ({active} active)")
    console.print(f"scored: {scored}")
    console.print(f"crawl tasks: {summary}")


@app.command()
def serve(
    host: str = "127.0.0.1",
    port: int = 8000,
    reload: bool = False,
) -> None:
    """Run the FastAPI backend."""
    import uvicorn

    uvicorn.run("stocklab.main:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()
