from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import FactorScore

FACTOR_SPECS: dict[str, dict[str, int]] = {
    "growth": {
        "revenue_cagr_3y": 1,
        "revenue_cagr_5y": 1,
        "pat_cagr_3y": 1,
        "eps_cagr_3y": 1,
        "latest_q_sales_yoy": 1,
        "latest_q_pat_yoy": 1,
        "growth_acceleration": 1,
        "pat_outpacing_sales": 1,
        "opm_trend": 1,
    },
    "quality": {
        "roe": 1,
        "roce": 1,
        "cfo_to_op": 1,
        "debt_to_equity": -1,
        "debtor_days": -1,
        "promoter_holding": 1,
        "promoter_change_1y": 1,
    },
    "momentum": {
        "return_1m": 1,
        "return_3m": 1,
        "return_6m": 1,
        "return_12m": 1,
        "above_50dma": 1,
        "above_200dma": 1,
        "dist_52w_high_pct": -1,
        "volume_expansion": 1,
    },
    "valuation": {
        "peg": -1,
        "pe": -1,
        "earnings_yield": 1,
    },
    "risk": {
        "volatility": -1,
        "max_drawdown_pct": -1,
        "avg_turnover_cr": 1,
    },
}

WEIGHTS: dict[str, float] = {
    "growth": 0.30,
    "quality": 0.25,
    "momentum": 0.25,
    "valuation": 0.10,
    "risk": 0.10,
}

METRIC_COLUMNS: list[str] = sorted(
    {column for spec in FACTOR_SPECS.values() for column in spec}
)


def _percentile(
    values: pd.Series, sectors: pd.Series, *, min_group: int = 8
) -> pd.Series:
    global_rank = values.rank(pct=True, na_option="keep")
    sector_rank = values.groupby(sectors).rank(pct=True, na_option="keep")
    counts = values.groupby(sectors).transform("count")
    return sector_rank.where(counts >= min_group, global_rank)


def score_frame(frame: pd.DataFrame) -> pd.DataFrame:
    df = frame.copy()
    if df.empty:
        return df

    if "sector" not in df:
        df["sector"] = "Unknown"
    df["sector"] = df["sector"].fillna("Unknown")

    for pillar, spec in FACTOR_SPECS.items():
        parts: list[pd.Series] = []
        for column, direction in spec.items():
            if column not in df:
                continue
            values = pd.to_numeric(df[column], errors="coerce")
            if values.notna().sum() == 0:
                continue
            rank = _percentile(values, df["sector"])
            score = rank * 100 if direction > 0 else (1 - rank) * 100
            parts.append(score)

        if parts:
            pillar_score = pd.concat(parts, axis=1).mean(axis=1, skipna=True)
            df[pillar] = pillar_score.fillna(50.0)
        else:
            df[pillar] = 50.0

    df["composite"] = sum(df[pillar] * weight for pillar, weight in WEIGHTS.items())
    return df


def _clean(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    return value


def persist_scores(session: Session, scored: pd.DataFrame) -> int:
    now = datetime.utcnow()
    saved = 0
    for _, row in scored.iterrows():
        company_id = int(row["company_id"])
        record = session.scalar(
            select(FactorScore).where(FactorScore.company_id == company_id)
        )
        if record is None:
            record = FactorScore(company_id=company_id)
            session.add(record)
        record.as_of = now
        for pillar in WEIGHTS:
            setattr(record, pillar, _clean(row.get(pillar)))
        record.composite = _clean(row.get("composite"))
        metrics = {}
        for column in METRIC_COLUMNS:
            if column in row:
                metrics[column] = _clean(row[column])
        metrics["sector"] = row.get("sector")
        record.metrics = metrics
        saved += 1
    return saved
