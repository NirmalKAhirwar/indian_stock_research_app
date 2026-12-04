from __future__ import annotations

import math
from statistics import mean, pstdev
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import (
    AnnualFinancial,
    BalanceSheet,
    CashFlow,
    Company,
    FactorScore,
    Price,
    QuarterlyFinancial,
    Ratio,
    Shareholding,
)


def _safe_div(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def _cagr(first: float | None, last: float | None, years: int) -> float | None:
    if first is None or last is None or first <= 0 or last <= 0 or years <= 0:
        return None
    return ((last / first) ** (1 / years) - 1) * 100


def _mean(values: list[float | None]) -> float | None:
    clean = [v for v in values if v is not None]
    return mean(clean) if clean else None


def _pct_change(current: float | None, previous: float | None) -> float | None:
    if current is None or previous is None or previous == 0:
        return None
    return (current / previous - 1) * 100


def _load(session: Session, model, company_id: int, order_column=None) -> list:  # noqa: ANN001
    column = order_column or getattr(model, "period_end", None) or model.date
    return list(
        session.scalars(
            select(model).where(model.company_id == company_id).order_by(column)
        )
    )


def compute_metrics(session: Session, company: Company) -> dict[str, Any]:
    annual = _load(session, AnnualFinancial, company.id)
    quarterly = _load(session, QuarterlyFinancial, company.id)
    balance = _load(session, BalanceSheet, company.id)
    cash = _load(session, CashFlow, company.id)
    ratios = _load(session, Ratio, company.id)
    shareholding = _load(session, Shareholding, company.id)
    prices = _load(session, Price, company.id, order_column=Price.date)

    metrics: dict[str, Any] = {
        "company_id": company.id,
        "name": company.name,
        "slug": company.slug,
        "nse_code": company.nse_code,
        "bse_code": company.bse_code,
        "sector": company.sector or "Unknown",
        "industry": company.industry,
        "market_cap_cr": company.market_cap_cr,
        "current_price": company.current_price,
        "pe": company.pe,
        "book_value": company.book_value,
        "dividend_yield": company.dividend_yield,
        "roe": company.roe,
        "roce": company.roce,
    }

    # ------------------------------------------------------------------ growth
    if annual:
        by_year = {a.period_end.year: a for a in annual}
        last = annual[-1]
        base3 = by_year.get(last.period_end.year - 3)
        base5 = by_year.get(last.period_end.year - 5)
        metrics["revenue_cagr_3y"] = _cagr(base3.sales if base3 else None, last.sales, 3)
        metrics["revenue_cagr_5y"] = _cagr(base5.sales if base5 else None, last.sales, 5)
        metrics["pat_cagr_3y"] = _cagr(
            base3.net_profit if base3 else None, last.net_profit, 3
        )
        metrics["eps_cagr_3y"] = _cagr(base3.eps if base3 else None, last.eps, 3) or metrics["pat_cagr_3y"]
        metrics["opm_pct"] = last.opm_pct
        metrics["latest_annual_sales"] = last.sales
        metrics["latest_annual_net_profit"] = last.net_profit
        metrics["latest_annual_eps"] = last.eps
        previous_opm = _mean([a.opm_pct for a in annual[-4:-1]])
        metrics["opm_trend"] = (
            last.opm_pct - previous_opm
            if last.opm_pct is not None and previous_opm is not None
            else None
        )
        metrics["sales_growth_pct"] = last.sales_growth_pct

    if quarterly:
        by_key = {(q.period_end.year, q.period_end.month): q for q in quarterly}
        last_q = quarterly[-1]
        prior = by_key.get((last_q.period_end.year - 1, last_q.period_end.month))
        metrics["latest_q_sales_yoy"] = _pct_change(
            last_q.sales, prior.sales if prior else None
        )
        metrics["latest_q_pat_yoy"] = _pct_change(
            last_q.net_profit, prior.net_profit if prior else None
        )
        metrics["latest_q_sales"] = last_q.sales
        metrics["latest_q_net_profit"] = last_q.net_profit
        metrics["latest_q_opm_pct"] = last_q.opm_pct
        if metrics.get("latest_q_sales_yoy") is not None and metrics.get("revenue_cagr_3y") is not None:
            metrics["growth_acceleration"] = (
                metrics["latest_q_sales_yoy"] - metrics["revenue_cagr_3y"]
            )
        if (
            metrics.get("latest_q_pat_yoy") is not None
            and metrics.get("latest_q_sales_yoy") is not None
        ):
            # Operating leverage: profit should grow faster than sales.
            metrics["pat_outpacing_sales"] = float(
                metrics["latest_q_pat_yoy"] > metrics["latest_q_sales_yoy"]
            )

    # ----------------------------------------------------------------- quality
    if balance:
        latest_bs = balance[-1]
        equity = (latest_bs.equity_capital or 0) + (latest_bs.reserves or 0)
        metrics["debt_to_equity"] = _safe_div(latest_bs.borrowings, equity)
        metrics["borrowings"] = latest_bs.borrowings
        metrics["equity"] = equity
        metrics["deposits"] = latest_bs.deposits

    if cash and annual:
        latest_cf = cash[-1]
        metrics["cfo_to_op"] = _safe_div(latest_cf.operating_cf, annual[-1].operating_profit)
        metrics["operating_cf"] = latest_cf.operating_cf

    if ratios:
        latest_ratio = ratios[-1]
        metrics["debtor_days"] = latest_ratio.debtor_days
        metrics["inventory_days"] = latest_ratio.inventory_days
        metrics["cash_conversion_cycle"] = latest_ratio.cash_conversion_cycle
        metrics["roce_table"] = latest_ratio.roce_pct

    if shareholding:
        latest_shp = shareholding[-1]
        metrics["promoter_holding"] = latest_shp.promoters
        metrics["fii_holding"] = latest_shp.fiis
        metrics["dii_holding"] = latest_shp.diis
        prior_shp = None
        for item in shareholding:
            if item.period_end.year <= latest_shp.period_end.year - 1:
                prior_shp = item
        if prior_shp and latest_shp.promoters is not None and prior_shp.promoters is not None:
            metrics["promoter_change_1y"] = latest_shp.promoters - prior_shp.promoters

    # --------------------------------------------------------------- valuation
    if company.pe and company.pe > 0:
        metrics["earnings_yield"] = 100 / company.pe
    eps_cagr = metrics.get("eps_cagr_3y")
    if company.pe and company.pe > 0 and eps_cagr and eps_cagr > 0:
        metrics["peg"] = company.pe / eps_cagr

    # ---------------------------------------------------------------- momentum
    if len(prices) >= 30:
        closes = [p.close for p in prices if p.close is not None]
        volumes = [p.volume for p in prices if p.volume is not None]
        if len(closes) >= 30:
            last_close = closes[-1]
            metrics["current_price"] = last_close

            def ret(offset: int) -> float | None:
                if len(closes) > offset:
                    return _pct_change(last_close, closes[-1 - offset])
                return None

            metrics["return_1m"] = ret(21)
            metrics["return_3m"] = ret(63)
            metrics["return_6m"] = ret(126)
            metrics["return_12m"] = ret(252)

            if len(closes) >= 50:
                metrics["above_50dma"] = float(last_close > mean(closes[-50:]))
            if len(closes) >= 200:
                metrics["above_200dma"] = float(last_close > mean(closes[-200:]))

            window = closes[-252:]
            if window:
                high = max(window)
                metrics["dist_52w_high_pct"] = (
                    (high - last_close) / high * 100 if high > 0 else None
                )
                peak = window[0]
                max_dd = 0.0
                for value in window:
                    peak = max(peak, value)
                    if peak > 0:
                        max_dd = max(max_dd, (peak - value) / peak * 100)
                metrics["max_drawdown_pct"] = max_dd

            if len(closes) >= 20:
                daily = [
                    (closes[i] / closes[i - 1] - 1)
                    for i in range(1, len(closes))
                    if closes[i - 1]
                ]
                if daily:
                    metrics["volatility"] = pstdev(daily[-252:]) * math.sqrt(252) * 100

            if volumes and len(volumes) >= 60:
                recent = mean(volumes[-20:])
                base = mean(volumes[-60:])
                metrics["volume_expansion"] = _safe_div(recent, base)

            if volumes and len(closes) == len(volumes):
                turnover = [
                    (closes[i] * volumes[i]) / 1e7
                    for i in range(max(0, len(closes) - 60), len(closes))
                ]
                metrics["avg_turnover_cr"] = mean(turnover) if turnover else None

    return metrics


def compute_all_metrics(session: Session) -> pd.DataFrame:
    companies = list(session.scalars(select(Company).where(Company.is_active.is_(True))))
    rows: list[dict[str, Any]] = []
    for company in companies:
        rows.append(compute_metrics(session, company))
        # Keep memory flat across thousands of companies: drop statements and
        # price rows loaded for the company we just scored.
        session.expunge_all()
    return pd.DataFrame(rows)


def load_metrics_frame(session: Session) -> pd.DataFrame:
    """Load the latest stored metrics without recomputing."""
    rows: list[dict[str, Any]] = []
    results = session.execute(
        select(Company, FactorScore).outerjoin(
            FactorScore, FactorScore.company_id == Company.id
        ).where(Company.is_active.is_(True))
    ).all()
    for company, score in results:
        row: dict[str, Any] = {
            "company_id": company.id,
            "name": company.name,
            "slug": company.slug,
            "nse_code": company.nse_code,
            "bse_code": company.bse_code,
            "sector": company.sector or "Unknown",
            "industry": company.industry,
            "market_cap_cr": company.market_cap_cr,
            "current_price": company.current_price,
            "pe": company.pe,
            "roe": company.roe,
            "roce": company.roce,
        }
        if score is not None:
            row.update(
                {
                    "growth": score.growth,
                    "quality": score.quality,
                    "momentum": score.momentum,
                    "valuation": score.valuation,
                    "risk": score.risk,
                    "composite": score.composite,
                }
            )
            if score.metrics:
                row.update(score.metrics)
        rows.append(row)
    return pd.DataFrame(rows)
