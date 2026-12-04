from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from .client import ScreenerClient
from .config import settings
from .db import init_db, session_scope
from .factors import compute_all_metrics, load_metrics_frame
from .models import (
    AnnualFinancial,
    BalanceSheet,
    CashFlow,
    Company,
    CrawlTask,
    FactorScore,
    Price,
    QuarterlyFinancial,
    Ratio,
    Shareholding,
)
from .parser import ParseError, _slug_from_url
from .rules import run_screen
from .scoring import FACTOR_SPECS, WEIGHTS, persist_scores, score_frame
from .scraper import fetch_company_page, scrape_prices
from .universe import resolve_symbol


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_dirs()
    init_db()
    yield


app = FastAPI(
    title="StockLab API",
    version="0.1.0",
    description="Personal Indian equity screener built on public Screener.in data",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ScreenRequest(BaseModel):
    filters: dict[str, Any] = Field(default_factory=dict)
    limit: int = 50
    sort_by: str = "composite"


class AddCompanyRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=64)
    prices: bool = True
    rescore: bool = True


def _json(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _json_metric(value: Any) -> Any:
    if value is None:
        return None
    try:
        if value != value:  # NaN
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    return value


def company_dict(company: Company) -> dict[str, Any]:
    return {
        "id": company.id,
        "name": company.name,
        "slug": company.slug,
        "url": company.url,
        "sector": company.sector,
        "industry": company.industry,
        "bse_code": company.bse_code,
        "nse_code": company.nse_code,
        "is_active": company.is_active,
        "market_cap_cr": company.market_cap_cr,
        "current_price": company.current_price,
        "high_52w": company.high_52w,
        "low_52w": company.low_52w,
        "pe": company.pe,
        "book_value": company.book_value,
        "dividend_yield": company.dividend_yield,
        "roce": company.roce,
        "roe": company.roe,
        "face_value": company.face_value,
        "last_updated": _json(company.last_updated),
    }


def score_dict(score: FactorScore | None) -> dict[str, Any] | None:
    if score is None:
        return None
    return {
        "growth": score.growth,
        "quality": score.quality,
        "momentum": score.momentum,
        "valuation": score.valuation,
        "risk": score.risk,
        "composite": score.composite,
        "as_of": _json(score.as_of),
        "metrics": score.metrics or {},
    }


def _statement_dict(record) -> dict[str, Any]:  # noqa: ANN001
    data = {
        column.name: _json(getattr(record, column.name))
        for column in record.__table__.columns
        if column.name not in {"id", "company_id", "raw"}
    }
    return data


@app.get("/api/health")
def health() -> dict[str, Any]:
    with session_scope() as session:
        companies = session.query(Company).count()
        active_companies = (
            session.query(Company).filter(Company.is_active.is_(True)).count()
        )
        scores = (
            session.query(FactorScore)
            .join(Company, Company.id == FactorScore.company_id)
            .filter(Company.is_active.is_(True))
            .count()
        )
        crawl = {
            status: count
            for status, count in session.execute(
                select(CrawlTask.status, func.count()).group_by(CrawlTask.status)
            ).all()
        }
    return {
        "status": "ok",
        "companies": companies,
        "active_companies": active_companies,
        "scored": scores,
        "crawl": crawl,
        "database": str(settings.db_path),
    }


@app.get("/api/companies")
def list_companies(
    q: str = "",
    sector: str = "",
    min_mcap: float | None = None,
    max_mcap: float | None = None,
    min_score: float | None = None,
    sort: str = Query("composite", pattern="^(composite|market_cap_cr|name|growth|quality|momentum|valuation|risk)$"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    with session_scope() as session:
        statement = (
            select(Company, FactorScore)
            .outerjoin(FactorScore, FactorScore.company_id == Company.id)
            .where(Company.is_active.is_(True))
        )
        if q:
            pattern = f"%{q}%"
            statement = statement.where(
                or_(
                    Company.name.ilike(pattern),
                    Company.nse_code.ilike(pattern),
                    Company.bse_code.ilike(pattern),
                    Company.slug.ilike(pattern),
                )
            )
        if sector:
            statement = statement.where(Company.sector == sector)
        rows = session.execute(statement).all()

    items: list[dict[str, Any]] = []
    for company, score in rows:
        if min_mcap is not None and (company.market_cap_cr or 0) < min_mcap:
            continue
        if max_mcap is not None and (company.market_cap_cr or 0) > max_mcap:
            continue
        if min_score is not None and (score.composite if score else 0) < min_score:
            continue
        payload = company_dict(company)
        payload["scores"] = score_dict(score)
        items.append(payload)

    def sort_key(item: dict[str, Any]):
        if sort == "name":
            return item["name"] or ""
        if sort in ("composite", "growth", "quality", "momentum", "valuation", "risk"):
            return (item.get("scores") or {}).get(sort) or 0
        return item.get(sort) or 0

    items.sort(key=sort_key, reverse=sort != "name")
    total = len(items)
    return {"count": total, "items": items[offset : offset + limit]}


def _resolve_company_url(client: ScreenerClient, ticker: str) -> str:
    """Resolve a ticker to the best Screener company URL.

    Prefer the consolidated page (the sitemap's canonical URL) and fall back to
    a direct symbol URL when Screener's search returns nothing.
    """
    try:
        match = resolve_symbol(client, ticker)
    except Exception:  # noqa: BLE001
        match = None

    url = str((match or {}).get("url") or "")
    if not url:
        return f"/company/{ticker}/consolidated/"

    slug = _slug_from_url(url)
    if slug and not slug.startswith("id/"):
        return f"/company/{slug}/consolidated/"
    return url


@app.post("/api/companies")
def add_company(request: AddCompanyRequest) -> dict[str, Any]:
    """Add (or refresh) a single company by ticker and crawl it immediately.

    This is the CLI-free path: it resolves the symbol on Screener, fetches the
    public company page and price history, stores them, and marks the crawl task
    done so the background queue does not fetch it again.
    """
    ticker = request.ticker.strip().upper().lstrip("$")
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker is required")

    with session_scope() as session:
        existing = session.scalar(
            select(Company).where(
                or_(
                    Company.nse_code == ticker,
                    Company.slug == ticker,
                    Company.bse_code == ticker,
                )
            )
        )
        existing_id = existing.id if existing else None
        existing_url = existing.url if existing else None

    with ScreenerClient() as client:
        url = existing_url or _resolve_company_url(client, ticker)
        try:
            with session_scope() as session:
                company = fetch_company_page(client, session, url, use_cache=False)
                price_rows = (
                    scrape_prices(client, session, company.id, use_cache=False)
                    if request.prices
                    else 0
                )
                company_id = company.id
                created = existing_id is None or existing_id != company_id
                payload = company_dict(company)

                slug = company.slug or ticker
                task = session.get(CrawlTask, slug)
                if task is None:
                    session.add(
                        CrawlTask(
                            slug=slug,
                            url=url,
                            status="done",
                            attempts=1,
                        )
                    )
                else:
                    task.status = "done"
                    task.last_error = None
                    task.url = task.url or url
                    task.attempts += 1
        except ParseError as exc:
            raise HTTPException(
                status_code=404,
                detail=f"could not find a Screener company for '{ticker}': {exc}",
            ) from exc
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=502,
                detail=f"failed to crawl '{ticker}': {exc}",
            ) from exc

    rescored = False
    if request.rescore:
        with session_scope() as session:
            try:
                raw = compute_all_metrics(session)
                if not raw.empty:
                    scored = score_frame(raw)
                    row = scored[scored["company_id"] == company_id]
                    if not row.empty:
                        persist_scores(session, row)
                        rescored = True
            except Exception:  # noqa: BLE001
                rescored = False

    return {
        "created": created,
        "company": payload,
        "prices": price_rows,
        "rescored": rescored,
    }


@app.get("/api/companies/{company_id}")
def get_company(company_id: int) -> dict[str, Any]:
    with session_scope() as session:
        company = session.get(Company, company_id)
        if company is None:
            raise HTTPException(status_code=404, detail="company not found")
        score = session.scalar(
            select(FactorScore).where(FactorScore.company_id == company_id)
        )
        annual = list(
            session.scalars(
                select(AnnualFinancial)
                .where(AnnualFinancial.company_id == company_id)
                .order_by(AnnualFinancial.period_end)
            )
        )
        quarterly = list(
            session.scalars(
                select(QuarterlyFinancial)
                .where(QuarterlyFinancial.company_id == company_id)
                .order_by(QuarterlyFinancial.period_end)
            )
        )
        shareholding = list(
            session.scalars(
                select(Shareholding)
                .where(Shareholding.company_id == company_id)
                .order_by(Shareholding.period_end)
            )
        )
        prices = list(
            session.scalars(
                select(Price)
                .where(Price.company_id == company_id)
                .order_by(Price.date)
            )
        )

    return {
        "company": company_dict(company),
        "scores": score_dict(score),
        "annual": [_statement_dict(row) for row in annual],
        "quarterly": [_statement_dict(row) for row in quarterly],
        "shareholding": [_statement_dict(row) for row in shareholding],
        "prices": [
            {
                "date": row.date.isoformat(),
                "close": row.close,
                "dma50": row.dma50,
                "volume": row.volume,
            }
            for row in prices
        ],
    }


@app.get("/api/companies/{company_id}/financials")
def get_financials(company_id: int) -> dict[str, Any]:
    with session_scope() as session:
        if session.get(Company, company_id) is None:
            raise HTTPException(status_code=404, detail="company not found")

        def fetch(model):  # noqa: ANN001
            return list(
                session.scalars(
                    select(model)
                    .where(model.company_id == company_id)
                    .order_by(model.period_end)
                )
            )

        return {
            "annual": [_statement_dict(row) for row in fetch(AnnualFinancial)],
            "quarterly": [_statement_dict(row) for row in fetch(QuarterlyFinancial)],
            "balance_sheet": [_statement_dict(row) for row in fetch(BalanceSheet)],
            "cash_flow": [_statement_dict(row) for row in fetch(CashFlow)],
            "ratios": [_statement_dict(row) for row in fetch(Ratio)],
            "shareholding": [_statement_dict(row) for row in fetch(Shareholding)],
        }


@app.get("/api/companies/{company_id}/prices")
def get_prices(company_id: int, days: int = Query(400, ge=30, le=3000)) -> dict[str, Any]:
    with session_scope() as session:
        if session.get(Company, company_id) is None:
            raise HTTPException(status_code=404, detail="company not found")
        rows = list(
            session.scalars(
                select(Price).where(Price.company_id == company_id).order_by(Price.date)
            )
        )
    rows = rows[-days:]
    return {
        "company_id": company_id,
        "items": [
            {
                "date": row.date.isoformat(),
                "close": row.close,
                "dma50": row.dma50,
                "volume": row.volume,
            }
            for row in rows
        ],
    }


@app.get("/api/sectors")
def list_sectors() -> dict[str, Any]:
    with session_scope() as session:
        rows = session.execute(
            select(Company.sector, Company.id).where(Company.is_active.is_(True))
        ).all()
    counts: dict[str, int] = {}
    for sector, _company_id in rows:
        key = sector or "Unknown"
        counts[key] = counts.get(key, 0) + 1
    return {
        "items": [
            {"sector": sector, "count": count}
            for sector, count in sorted(counts.items(), key=lambda item: -item[1])
        ]
    }


@app.post("/api/screens/run")
def run_screen_endpoint(request: ScreenRequest) -> dict[str, Any]:
    with session_scope() as session:
        frame = load_metrics_frame(session)
        if frame.empty:
            return {"count": 0, "items": []}
        if "composite" not in frame or frame["composite"].isna().any():
            scored = score_frame(compute_all_metrics(session))
            persist_scores(session, scored)
            session.commit()
            frame = load_metrics_frame(session)
        try:
            result = run_screen(
                frame,
                request.filters,
                limit=request.limit,
                sort_by=request.sort_by,
            )
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=400, detail=f"invalid screen: {exc}") from exc

    columns = [
        "company_id",
        "nse_code",
        "name",
        "sector",
        "market_cap_cr",
        "current_price",
        "pe",
        "revenue_cagr_3y",
        "eps_cagr_3y",
        "latest_q_sales_yoy",
        "latest_q_pat_yoy",
        "roe",
        "roce",
        "debt_to_equity",
        "peg",
        "return_6m",
        "dist_52w_high_pct",
        "avg_turnover_cr",
        "promoter_holding",
        "growth",
        "quality",
        "momentum",
        "valuation",
        "risk",
        "composite",
    ]
    items = []
    for _, row in result.iterrows():
        payload = {column: _json_metric(row.get(column)) for column in columns}
        payload["company_id"] = int(row["company_id"])
        items.append(payload)
    return {"count": len(items), "items": items}


@app.get("/api/factors")
def factor_definitions() -> dict[str, Any]:
    return {
        "weights": WEIGHTS,
        "factors": FACTOR_SPECS,
    }


@app.get("/api/admin/auth")
def auth_status() -> dict[str, Any]:
    with ScreenerClient() as client:
        ok, message = client.check_auth()
    return {"authenticated": ok, "message": message}
