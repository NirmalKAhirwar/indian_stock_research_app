from __future__ import annotations

import calendar
import re
from datetime import date

_MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

_PLACEHOLDERS = {
    "",
    "-",
    "--",
    "—",
    "–",
    "na",
    "n/a",
    "xx",
    "xxx",
    "xxxx",
    "xx.xx",
    "x.xx",
    "xx.xxx",
    "xxx.xx",
}

_SUFFIX_RE = re.compile(r"(cr\.?|crore|lakh|lac|lacs|bn|mn|billion|million)$", re.IGNORECASE)


def parse_number(value: object) -> float | None:
    """Parse an Indian-formatted numeric cell, e.g. '₹ 9,03,555', '+16%', '(123)'."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if not text:
        return None

    text = text.replace("₹", "").replace("%", "").replace(",", "").replace(" ", "")
    text = text.replace("\u00a0", "")

    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1]

    text = text.replace("+", "")
    text = _SUFFIX_RE.sub("", text)

    if text.lower() in _PLACEHOLDERS:
        return None
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return None

    number = float(text)
    return -number if negative else number


def parse_percent(value: object) -> float | None:
    return parse_number(value)


def parse_period(label: str) -> date | None:
    """Convert 'Mar 2025' / 'Sep 2026' into an end-of-month date. TTM -> None."""
    if not label:
        return None
    match = re.match(r"([A-Za-z]{3})[a-z]*\s+(\d{4})", label.strip())
    if not match:
        return None
    month = _MONTHS.get(match.group(1).lower())
    if not month:
        return None
    year = int(match.group(2))
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, last_day)


def clean_label(label: str) -> str:
    text = label.replace("\u00a0", " ").strip()
    text = text.rstrip("+").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_label(label: str) -> str:
    return clean_label(label).lower()
