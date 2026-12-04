from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

_COMPARATORS = {
    ">=": lambda series, value: series >= value,
    "<=": lambda series, value: series <= value,
    ">": lambda series, value: series > value,
    "<": lambda series, value: series < value,
    "==": lambda series, value: series == value,
    "!=": lambda series, value: series != value,
}


def load_rules(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if "filters" not in data:
        raise ValueError("screen file must contain a 'filters' mapping")
    return data


def _as_bool(series: pd.Series) -> pd.Series:
    return series.fillna(0).astype(bool)


def _condition_mask(series: pd.Series, condition: Any) -> pd.Series:
    if isinstance(condition, bool):
        return series.notna() & (_as_bool(series) == condition)
    if isinstance(condition, (int, float)):
        return series == condition
    if isinstance(condition, dict):
        mask = pd.Series(True, index=series.index)
        if "min" in condition:
            mask &= series >= condition["min"]
        if "max" in condition:
            mask &= series <= condition["max"]
        if "eq" in condition:
            mask &= series == condition["eq"]
        return mask
    if isinstance(condition, str):
        text = condition.strip().lower()
        if text == "top_quintile":
            return series >= series.quantile(0.8)
        if text == "bottom_quintile":
            return series <= series.quantile(0.2)
        if text in ("true", "false"):
            return series.notna() & (_as_bool(series) == (text == "true"))
        match = re.match(r"(>=|<=|>|<|==|!=)\s*(-?\d+(?:\.\d+)?)", text)
        if match:
            operator, raw_value = match.groups()
            return _COMPARATORS[operator](series, float(raw_value))
    raise ValueError(f"unsupported condition: {condition!r}")


def apply_filters(frame: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    output = frame.copy()
    for column, condition in filters.items():
        if column not in output.columns:
            continue
        if isinstance(condition, (bool, str)) and (
            isinstance(condition, bool) or condition.lower() in ("true", "false")
        ):
            series = output[column]
        else:
            series = pd.to_numeric(output[column], errors="coerce")
        mask = _condition_mask(series, condition)
        output = output[mask.fillna(False)]
    return output


def run_screen(
    frame: pd.DataFrame,
    filters: dict[str, Any],
    *,
    limit: int = 50,
    sort_by: str = "composite",
) -> pd.DataFrame:
    output = apply_filters(frame, filters)
    if sort_by in output.columns:
        output = output.sort_values(sort_by, ascending=False, na_position="last")
    return output.head(limit)
