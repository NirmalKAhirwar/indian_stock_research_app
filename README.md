# StockLab — Personal Indian Equity Screener

A local research tool that crawls **public Screener.in data**, stores it in SQLite,
scores companies on growth / quality / momentum / valuation / risk, and serves a
FastAPI + React interface for screening and comparison.

> **Not investment advice.** This ranks *candidates* for further research. It does
> not predict returns. Short-term "exponential" moves are rare, usually driven by
> earnings surprises or re-rating, and micro-cap spikes are frequently manipulation.
> Always verify pledge, cash conversion, promoter selling, related-party deals and
> liquidity before risking money.

---

## What it does

- Discovers companies from the Screener sitemap (~8,100 URLs) and the NSE equity list.
- Crawls company pages through a throttled, disk-cached HTTP client (1 request / 1.2 s).
- Parses annual & quarterly P&L, balance sheet, cash flow, ratios, shareholding and top ratios.
- Stores ~400 days of price / 50-DMA / volume per company.
- Computes sector-relative percentile factor scores.
- Exposes a REST API and a React UI (dashboard, screener, company detail, compare, playbook).
- Runs YAML rule files from the CLI for reproducible screens and CSV exports.

---

## Stack

| Layer    | Choice |
|----------|--------|
| Language | Python 3.12 (`uv`) |
| API      | FastAPI + Pydantic v2 |
| Storage  | SQLite (WAL) via SQLAlchemy 2 |
| Scraping | httpx + BeautifulSoup/lxml |
| Analytics| pandas + numpy |
| CLI      | Typer + Rich |
| Frontend | React 19 + Vite + TypeScript + Tailwind v4 + Recharts + TanStack Query |

---

## Setup

```bash
# 1. backend
cd backend
uv sync --extra dev

# 2. create data dirs + schema
uv run stocklab init

# 3. optional: check your Screener session
uv run stocklab auth
```

### Cookies (optional)

`cookies.json` in the project root can contain a logged-in Screener session as a
Cookie-Editor JSON export (list of `{name, value, domain, path}` dicts). Public
company pages, prices and sitemaps work **without** cookies; auth only unlocks
screen exports and `/screen/raw/`.

Commit nothing containing cookies. `.gitignore` already excludes `cookies.json`.

### Build the universe

```bash
# Largest liquid names (NSE list, ~2,600)
uv run stocklab seed --source nse

# Full universe: NSE + sitemap long tail (BSE-only / older listings)
uv run stocklab seed --source all

# Crawl. Safe to interrupt; re-run resumes pending tasks.
uv run stocklab crawl --all

# Faster crawl: 4 polite workers (~4x requests/sec). Use 1 for the old pace.
uv run stocklab crawl --all --concurrency 4

# Retry failures once
uv run stocklab crawl --all --retry-failed

# Weekly / post-results refresh of stale companies (bypasses the cache)
uv run stocklab refresh --days 7

# Repair companies whose consolidated page omitted the sector/industry block
uv run stocklab refresh --null-sector --no-prices

# Spot-check a single company
uv run stocklab crawl --symbols TCS,INFY,HDFCBANK
```

Expected full crawl time: roughly 4–6 hours at the default polite throttle. It is
resumable, so run it in a `tmux`/background shell.

### Score and screen

```bash
uv run stocklab factors
uv run stocklab screen ../config/screens/growth_accelerators.yaml --limit 40
uv run stocklab export --rescore          # ranked CSV in data/exports/
uv run stocklab stats
```

Screens live in `config/screens/*.yaml`:

- `growth_accelerators.yaml` — mid/small caps with accelerating growth and sane leverage.
- `exponential_candidates.yaml` — inflection + price confirmation shortlist (see the playbook).
- `earnings_inflection.yaml` — strict accelerating-growth + operating-leverage screen.
- `quality_compounders.yaml` — high ROCE/ROE, cash-backed profits, low debt.
- `smoke_test.yaml` — loose filter to verify the pipeline.

Read **[docs/PLAYBOOK.md](docs/PLAYBOOK.md)** for what actually precedes large moves,
the red flags that kill a thesis, and position-sizing rules.

A rule file supports ranges (`{min, max}`), scalars, booleans and operators such
as `">= 15"`, plus `top_quintile` / `bottom_quintile`.

### Run the app

```bash
# terminal 1 — API on :8000
cd backend && uv run stocklab serve

# terminal 2 — UI on :5173 (proxies /api to :8000)
cd frontend && npm install && npm run dev
```

Or `./dev.sh` from the project root. Production build: `cd frontend && npm run build`.

The header has **Add company**: enter an NSE symbol or BSE code, and the API
resolves it on Screener, crawls the page and 400-day price history, stores it,
scores it, and opens the company page. No CLI needed. The same flow is available
directly as `POST /api/companies` with `{"ticker": "TCS"}`.

---

## Scoring model

Each pillar is the mean percentile rank of its metrics, computed **inside the
company's sector** when the sector has ≥ 8 names, otherwise across the universe.
Higher is better (0–100).

| Pillar      | Weight | Inputs |
|-------------|-------:|--------|
| Growth      | 30% | Revenue CAGR 3y/5y, PAT & EPS CAGR 3y, latest-quarter sales/PAT YoY, growth acceleration, PAT outpacing sales, OPM trend |
| Quality     | 25% | ROE, ROCE, CFO/operating profit, debt/equity (inverse), debtor days (inverse), promoter holding & 1y change |
| Momentum    | 25% | 1/3/6/12-month returns, above 50/200 DMA, distance from 52w high (inverse), volume expansion |
| Valuation   | 10% | PEG (inverse), P/E (inverse), earnings yield |
| Risk        | 10% | Volatility (inverse), max drawdown (inverse), average turnover |

Composite = weighted sum. Missing metrics are skipped per pillar, so sparse
companies still score but with wider uncertainty. Banks/NBFCs use Screener's bank
row labels (`Revenue`, `Financing Profit`, `Financing Margin %`).

### Honest limitations

- **No causality, no forecasts.** The score is cross-sectional ranking, not expected return.
- **Survivorship & look-ahead bias.** Screener data is current/restated; delisted names are absent.
- **Sparse history.** Some companies only expose a few years on Screener; CAGRs become `NaN` and are skipped.
- **Sector labels are noisy.** Screener's broad sector is used; mixed conglomerates rank oddly.
- **Micro-cap trap risk.** Low float, low turnover and operator-driven names can score well on momentum. Use the automatic red flags on the company page.
- **Data freshness.** Pages are cached for 7 days, prices for 12 hours. Re-crawl before acting.

---

## Project layout

```
backend/stocklab/
  client.py      throttled cached HTTP client
  universe.py    sitemap + NSE discovery, search resolver
  parser.py      company page parser
  scraper.py     upserts, price ingestion, crawl queue
  factors.py     metric computation
  scoring.py     sector-relative percentile scoring
  rules.py       YAML screen engine
  cli.py         Typer commands
  main.py        FastAPI app
config/screens/  rule files
frontend/src/    React app
data/            SQLite DB, cache, exports (gitignored)
```

---

## Compliance

Personal use only. Respect Screener.in's terms and `robots.txt`; the client
throttles requests and caches aggressively. Do not redistribute scraped data.
Nothing here is investment advice or a solicitation.
