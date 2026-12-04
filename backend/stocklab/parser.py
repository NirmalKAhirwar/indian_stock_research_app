from __future__ import annotations

import html
import re
from datetime import date

from bs4 import BeautifulSoup

from .numbers import clean_label, normalize_label, parse_number, parse_period


class ParseError(ValueError):
    pass


ANNUAL_MAP = {
    "sales": "sales",
    "revenue": "sales",
    "expenses": "expenses",
    "operating profit": "operating_profit",
    "financing profit": "operating_profit",
    "opm %": "opm_pct",
    "financing margin %": "opm_pct",
    "other income": "other_income",
    "interest": "interest",
    "depreciation": "depreciation",
    "profit before tax": "profit_before_tax",
    "tax %": "tax_pct",
    "net profit": "net_profit",
    "eps in rs": "eps",
    "eps": "eps",
    "dividend payout %": "dividend_payout",
    "sales growth": "sales_growth_pct",
    "revenue growth": "sales_growth_pct",
    "yoy sales growth": "sales_growth_pct",
    "yoy revenue growth": "sales_growth_pct",
}

QUARTER_MAP = {
    "sales": "sales",
    "revenue": "sales",
    "expenses": "expenses",
    "operating profit": "operating_profit",
    "financing profit": "operating_profit",
    "opm %": "opm_pct",
    "financing margin %": "opm_pct",
    "other income": "other_income",
    "interest": "interest",
    "depreciation": "depreciation",
    "profit before tax": "profit_before_tax",
    "tax %": "tax_pct",
    "net profit": "net_profit",
    "eps in rs": "eps",
    "eps": "eps",
}

BALANCE_MAP = {
    "equity capital": "equity_capital",
    "reserves": "reserves",
    "borrowings": "borrowings",
    "borrowing": "borrowings",
    "deposits": "deposits",
    "other liabilities": "other_liabilities",
    "total liabilities": "total_liabilities",
    "fixed assets": "fixed_assets",
    "cwip": "cwip",
    "investments": "investments",
    "other assets": "other_assets",
    "total assets": "total_assets",
}

CASHFLOW_MAP = {
    "cash from operating activity": "operating_cf",
    "cash from investing activity": "investing_cf",
    "cash from financing activity": "financing_cf",
    "net cash flow": "net_cf",
}

RATIO_MAP = {
    "debtor days": "debtor_days",
    "inventory days": "inventory_days",
    "days payable": "days_payable",
    "cash conversion cycle": "cash_conversion_cycle",
    "working capital days": "working_capital_days",
    "roce %": "roce_pct",
}

SHAREHOLDING_MAP = {
    "promoters": "promoters",
    "fiis": "fiis",
    "diis": "diis",
    "government": "government",
    "public": "public",
    "no. of shareholders": "num_shareholders",
}


def _text(element) -> str:  # noqa: ANN001
    if element is None:
        return ""
    return re.sub(r"\s+", " ", element.get_text(" ", strip=True)).strip()


def _slug_from_url(url: str | None) -> str | None:
    if not url or "/company/" not in url:
        return None
    url = html.unescape(url)
    path = url.split("/company/", 1)[1].strip("/")
    parts = path.split("/")
    if not parts or not parts[0]:
        return None
    if parts[0] == "id" and len(parts) > 1:
        return f"id/{parts[1]}"
    return parts[0]


def _table_columns(table) -> list[dict]:  # noqa: ANN001
    columns: list[dict] = []
    position = 0
    for th in table.select("thead th"):
        label = _text(th)
        key = th.get("data-date-key")
        if not key and not label:
            continue
        period_end: date | None
        if key:
            try:
                period_end = date.fromisoformat(key)
            except ValueError:
                period_end = parse_period(label)
        else:
            period_end = parse_period(label)
        columns.append({"pos": position, "label": label, "period_end": period_end})
        position += 1
    return columns


def _table_rows(table) -> list[tuple[str, list[str]]]:  # noqa: ANN001
    rows: list[tuple[str, list[str]]] = []
    for tr in table.select("tbody tr"):
        cells = tr.find_all(["th", "td"])
        if len(cells) < 2:
            continue
        label = clean_label(_text(cells[0]))
        values = [_text(cell) for cell in cells[1:]]
        rows.append((label, values))
    return rows


def _extract_section(soup: BeautifulSoup, section_id: str, mapping: dict[str, str]) -> list[dict]:  # noqa: ANN001
    section = soup.find("section", id=section_id) or soup.find(id=section_id)
    if not section:
        return []
    table = section.find("table")
    if not table:
        return []

    columns = _table_columns(table)
    rows = _table_rows(table)

    records: list[dict] = []
    for column in columns:
        if column["period_end"] is None:
            continue
        record: dict = {
            "period_end": column["period_end"],
            "period_label": column["label"],
            "raw": {},
        }
        for label, values in rows:
            if column["pos"] >= len(values):
                continue
            value = values[column["pos"]]
            record["raw"][label] = value
            key = mapping.get(normalize_label(label))
            if key:
                record[key] = parse_number(value)
        records.append(record)
    return records


def _parse_top_ratios(soup: BeautifulSoup) -> tuple[dict[str, float | None], dict[str, str]]:
    top: dict[str, float | None] = {}
    raw: dict[str, str] = {}

    ul = soup.find("ul", id="top-ratios")
    if not ul:
        return top, raw

    for li in ul.find_all("li", recursive=False):
        name_el = li.find("span", class_="name")
        value_el = li.find("span", class_="nowrap value")
        if name_el is not None and value_el is not None:
            name = _text(name_el)
            value = _text(value_el)
        else:
            spans = li.find_all("span")
            if len(spans) < 2:
                continue
            name = _text(spans[0])
            value = _text(spans[-1])
        raw[name] = value

    for name, value in raw.items():
        key = name.strip().lower()
        if key == "market cap":
            top["market_cap_cr"] = parse_number(value)
        elif key == "current price":
            top["current_price"] = parse_number(value)
        elif key == "high / low":
            cleaned = value.replace("₹", "")
            parts = [part for part in cleaned.split("/") if part.strip()]
            if len(parts) >= 2:
                top["high_52w"] = parse_number(parts[0])
                top["low_52w"] = parse_number(parts[1])
        elif key == "stock p/e":
            top["pe"] = parse_number(value)
        elif key == "book value":
            top["book_value"] = parse_number(value)
        elif key == "dividend yield":
            top["dividend_yield"] = parse_number(value)
        elif key == "roce":
            top["roce"] = parse_number(value)
        elif key == "roe":
            top["roe"] = parse_number(value)
        elif key == "face value":
            top["face_value"] = parse_number(value)

    return top, raw


class ParsedCompany:
    def __init__(self, **kwargs) -> None:  # noqa: ANN003
        self.__dict__.update(kwargs)


def parse_company_page(html: str, *, url: str | None = None) -> ParsedCompany:
    if not html or "Error 404" in html[:5000]:
        raise ParseError("page not found or empty")

    soup = BeautifulSoup(html, "lxml")
    title = _text(soup.title) if soup.title else ""
    if "Error 404" in title:
        raise ParseError("company page returned 404")

    id_match = re.search(r'data-company-id="(\d+)"', html)
    if not id_match:
        raise ParseError("could not find data-company-id")
    screener_id = int(id_match.group(1))

    h1 = soup.find("h1")
    name = _text(h1) if h1 else f"Company {screener_id}"

    broad = soup.find(attrs={"title": "Broad Industry"})
    industry_el = soup.find(attrs={"title": "Industry"})
    sector = _text(broad) or None
    industry = _text(industry_el) or None

    nse_match = re.search(r"NSE:\s*([A-Z0-9&.\-]+)", html)
    bse_match = re.search(r"BSE:\s*(\d+)", html)
    nse_code = nse_match.group(1) if nse_match else None
    bse_code = bse_match.group(1) if bse_match else None

    top, raw_top = _parse_top_ratios(soup)

    annual = _extract_section(soup, "profit-loss", ANNUAL_MAP)
    quarterly = _extract_section(soup, "quarters", QUARTER_MAP)
    balance_sheet = _extract_section(soup, "balance-sheet", BALANCE_MAP)
    cash_flow = _extract_section(soup, "cash-flow", CASHFLOW_MAP)
    ratios = _extract_section(soup, "ratios", RATIO_MAP)
    shareholding = _extract_section(soup, "shareholding", SHAREHOLDING_MAP)

    if not annual and not quarterly:
        raise ParseError("no financial tables found")

    return ParsedCompany(
        screener_id=screener_id,
        name=name,
        slug=_slug_from_url(url),
        url=url,
        sector=sector,
        industry=industry,
        bse_code=bse_code,
        nse_code=nse_code,
        top=top,
        raw_top=raw_top,
        annual=annual,
        quarterly=quarterly,
        balance_sheet=balance_sheet,
        cash_flow=cash_flow,
        ratios=ratios,
        shareholding=shareholding,
        title=title,
    )
