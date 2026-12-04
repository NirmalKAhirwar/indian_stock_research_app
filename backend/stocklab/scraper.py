from __future__ import annotations

import json
import re
from datetime import date, datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from .client import ScreenerClient
from .config import settings
from .models import (
    AnnualFinancial,
    BalanceSheet,
    CashFlow,
    Company,
    CompanyAlias,
    CrawlTask,
    Price,
    QuarterlyFinancial,
    Ratio,
    Shareholding,
)
from .numbers import parse_number
from .parser import ParsedCompany, ParseError, _slug_from_url, parse_company_page


_MERGED_NAME = re.compile(r"\(\s*merged\s*\)", re.IGNORECASE)


def _is_merged_name(name: str | None) -> bool:
    """Screener keeps historical pages for companies merged into others."""
    return bool(_MERGED_NAME.search(name or ""))


def _slug_rank(slug: str | None) -> int:
    """Lower is better: exchange symbol < numeric BSE code < internal id."""
    if not slug:
        return 9
    if slug.startswith("id/"):
        return 2
    if slug.isdigit():
        return 1
    return 0


def _upsert_company(session: Session, parsed: ParsedCompany, url: str) -> Company:
    company = session.get(Company, parsed.screener_id)
    now = datetime.utcnow()

    if company is None:
        # The same Screener id can be reached from several sitemap URLs (symbol,
        # numeric BSE code, internal id) and, rarely, from two crawlers running
        # at once. Insert defensively so a duplicate is a no-op instead of an
        # IntegrityError that aborts the run.
        session.execute(
            sqlite_insert(Company)
            .values(id=parsed.screener_id, name=parsed.name or "")
            .on_conflict_do_nothing(index_elements=["id"])
        )
        company = session.get(Company, parsed.screener_id)
        if company is None:
            raise RuntimeError(
                f"could not upsert company {parsed.screener_id} ({parsed.slug})"
            )

    company.name = parsed.name or company.name
    if _slug_rank(parsed.slug) < _slug_rank(company.slug):
        company.slug = parsed.slug
    if url and _slug_rank(_slug_from_url(url)) < _slug_rank(
        _slug_from_url(company.url)
    ):
        company.url = url
    elif company.url is None:
        company.url = url
    company.sector = parsed.sector or company.sector
    company.industry = parsed.industry or company.industry
    company.bse_code = parsed.bse_code or company.bse_code
    company.nse_code = parsed.nse_code or company.nse_code
    company.is_active = not _is_merged_name(parsed.name or company.name)
    company.last_updated = now
    company.last_error = None

    for field, value in parsed.top.items():
        if value is not None:
            setattr(company, field, value)

    company.raw = {
        "top_ratios": parsed.raw_top,
        "title": getattr(parsed, "title", None),
    }

    session.flush()

    exists = session.scalar(select(CompanyAlias).where(CompanyAlias.url == url))
    if exists is None:
        session.add(CompanyAlias(url=url, company_id=company.id))

    return company


def _replace_statements(
    session: Session,
    model,
    company_id: int,  # noqa: ANN001
    records: list[dict],
) -> None:
    session.execute(delete(model).where(model.company_id == company_id))
    for record in records:
        payload = dict(record)
        payload["company_id"] = company_id
        session.add(model(**payload))


def save_company(session: Session, parsed: ParsedCompany, url: str) -> Company:
    company = _upsert_company(session, parsed, url)

    _replace_statements(session, AnnualFinancial, company.id, parsed.annual)
    _replace_statements(session, QuarterlyFinancial, company.id, parsed.quarterly)
    _replace_statements(session, BalanceSheet, company.id, parsed.balance_sheet)
    _replace_statements(session, CashFlow, company.id, parsed.cash_flow)
    _replace_statements(session, Ratio, company.id, parsed.ratios)
    _replace_statements(session, Shareholding, company.id, parsed.shareholding)

    return company


def fetch_parsed_company(
    client: ScreenerClient,
    url: str,
    *,
    use_cache: bool = True,
) -> tuple[ParsedCompany, str]:
    """Fetch and parse a company page without touching the database."""
    ttl = settings.cache_ttl_company_hours if use_cache else None
    result = client.get(url, ttl_hours=ttl)
    if result.status == 404 and url.rstrip("/").endswith("/consolidated"):
        # NSE's list assumes every company publishes consolidated accounts.
        # Smaller/older listings sometimes only have a standalone page.
        url = url.replace("/consolidated/", "/")
        result = client.get(url, ttl_hours=ttl)
    parsed = parse_company_page(result.text, url=url)

    if parsed.sector is None and "/consolidated/" in url:
        # Some companies' consolidated page renders without the sector / peer
        # block (e.g. ABBOTINDIA), while the standalone page has it. Keep the
        # consolidated statements but backfill classification from standalone.
        alt_url = url.replace("/consolidated/", "/")
        try:
            alt = client.get(alt_url, ttl_hours=ttl)
            if alt.status == 200 and alt.text != result.text:
                alt_parsed = parse_company_page(alt.text, url=alt_url)
                if alt_parsed.sector:
                    parsed.sector = alt_parsed.sector
                    parsed.industry = alt_parsed.industry or parsed.industry
                    if not parsed.bse_code and alt_parsed.bse_code:
                        parsed.bse_code = alt_parsed.bse_code
                    if not parsed.nse_code and alt_parsed.nse_code:
                        parsed.nse_code = alt_parsed.nse_code
        except Exception:  # noqa: BLE001
            pass

    return parsed, url


def fetch_company_page(
    client: ScreenerClient,
    session: Session,
    url: str,
    *,
    use_cache: bool = True,
) -> Company:
    parsed, final_url = fetch_parsed_company(client, url, use_cache=use_cache)
    return save_company(session, parsed, final_url)


def scrape_company(
    client: ScreenerClient,
    session: Session,
    task: CrawlTask,
    *,
    use_cache: bool = True,
) -> Company:
    return fetch_company_page(client, session, task.url, use_cache=use_cache)


def fetch_price_payload(
    client: ScreenerClient,
    company_id: int,
    *,
    days: int = 400,
    use_cache: bool = True,
) -> dict | None:
    """Fetch the price/volume chart payload without touching the database."""
    url = f"/api/company/{company_id}/chart/?q=Price-DMA50-Volume&days={days}"
    try:
        ttl = settings.cache_ttl_prices_hours if use_cache else None
        payload = client.get_json(url, ttl_hours=ttl)
    except Exception:  # noqa: BLE001
        return None
    return payload if isinstance(payload, dict) else None


def save_prices(session: Session, company_id: int, payload: dict | None) -> int:
    datasets = payload.get("datasets", []) if isinstance(payload, dict) else []
    series: dict[str, dict[str, float]] = {}
    for dataset in datasets:
        metric = dataset.get("metric")
        if not metric:
            continue
        for item in dataset.get("values", []):
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            day = str(item[0])
            value = parse_number(item[1])
            if value is None:
                continue
            series.setdefault(day, {})[metric] = value

    if not series:
        return 0

    session.execute(delete(Price).where(Price.company_id == company_id))
    inserted = 0
    for day, values in series.items():
        try:
            parsed_day = date.fromisoformat(day)
        except ValueError:
            continue
        close = values.get("Price")
        if close is None:
            continue
        session.add(
            Price(
                company_id=company_id,
                date=parsed_day,
                close=close,
                dma50=values.get("DMA50"),
                volume=int(values["Volume"]) if values.get("Volume") is not None else None,
            )
        )
        inserted += 1
    return inserted


def scrape_prices(
    client: ScreenerClient,
    session: Session,
    company_id: int,
    *,
    days: int = 400,
    use_cache: bool = True,
) -> int:
    payload = fetch_price_payload(
        client, company_id, days=days, use_cache=use_cache
    )
    return save_prices(session, company_id, payload)


def seed_crawl_tasks(session: Session, refs: list[dict[str, str]]) -> int:
    existing = set(session.scalars(select(CrawlTask.slug)).all())
    added = 0
    for ref in refs:
        slug = ref["slug"]
        if slug in existing:
            continue
        session.add(CrawlTask(slug=slug, url=ref["url"], status="pending"))
        existing.add(slug)
        added += 1
    return added


def crawl_summary(session: Session) -> dict[str, int]:
    rows = session.execute(
        select(CrawlTask.status, CrawlTask.slug)
    ).all()
    summary: dict[str, int] = {}
    for status, _slug in rows:
        summary[status] = summary.get(status, 0) + 1
    return summary
