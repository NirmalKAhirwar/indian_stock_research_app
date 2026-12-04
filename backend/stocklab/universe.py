from __future__ import annotations

import csv
import html
import io
import json
import re

from .client import ScreenerClient
from .config import settings

SITEMAP_PAGES = (
    "/sitemap-companies.xml",
    "/sitemap-companies.xml?p=2",
    "/sitemap-companies.xml?p=3",
)
NSE_EQUITY_LIST = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"


def _slug_from_loc(loc: str) -> str | None:
    loc = html.unescape(loc)
    if "/company/" not in loc:
        return None
    path = loc.split("/company/", 1)[1].strip("/")
    parts = path.split("/")
    if not parts or not parts[0]:
        return None
    if parts[0] == "id" and len(parts) > 1:
        return f"id/{parts[1]}"
    return parts[0]


def _rank(slug: str) -> int:
    """Symbol URLs first, then BSE numeric codes, then internal ids."""
    if slug.startswith("id/"):
        return 2
    if slug.isdigit():
        return 1
    return 0


def sitemap_refs(client: ScreenerClient) -> list[dict[str, str]]:
    found: dict[str, str] = {}
    for page in SITEMAP_PAGES:
        try:
            result = client.get(page, ttl_hours=settings.cache_ttl_universe_hours)
        except Exception:
            continue
        if result.status != 200:
            continue
        for raw_loc in re.findall(r"<loc>([^<]+)</loc>", result.text):
            # Sitemap XML escapes ampersands (M&amp;M); store the real symbol.
            loc = html.unescape(raw_loc)
            slug = _slug_from_loc(loc)
            if not slug:
                continue
            current = found.get(slug)
            if current is None or ("consolidated" in loc and "consolidated" not in current):
                found[slug] = loc

    items = sorted(found.items(), key=lambda item: (_rank(item[0]), item[0]))
    return [{"slug": slug, "url": url} for slug, url in items]


def nse_refs(client: ScreenerClient) -> list[dict[str, str]]:
    try:
        result = client.get(NSE_EQUITY_LIST, ttl_hours=24)
    except Exception:
        return []
    if result.status != 200:
        return []

    reader = csv.DictReader(io.StringIO(result.text))
    refs: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw_row in reader:
        row = {(key or "").strip().upper(): (value or "").strip() for key, value in raw_row.items()}
        symbol = row.get("SYMBOL", "").upper()
        series = row.get("SERIES", "").upper()
        if not symbol or series not in ("EQ", "BE"):
            continue
        if symbol in seen:
            continue
        seen.add(symbol)
        refs.append({"slug": symbol, "url": f"/company/{symbol}/consolidated/"})
    return refs


def search_companies(client: ScreenerClient, query: str, *, limit: int = 8) -> list[dict]:
    try:
        result = client.get(
            "/api/company/search/",
            params={"q": query},
            ttl_hours=settings.cache_ttl_search_hours,
        )
    except Exception:
        return []
    if result.status != 200:
        return []
    try:
        data = json.loads(result.text)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return data[:limit]


def resolve_symbol(client: ScreenerClient, symbol: str) -> dict | None:
    results = search_companies(client, symbol)
    if not results:
        return None
    target = f"/company/{symbol.upper()}"
    for item in results:
        if str(item.get("url", "")).upper().startswith(target):
            return item
    return results[0]
