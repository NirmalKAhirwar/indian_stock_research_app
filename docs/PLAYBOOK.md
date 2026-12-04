# Exponential Moves — An Honest Playbook

This is the part most screeners get wrong. A high score is **not** a prediction of
a 10x. The aim is to find a *small number of names worth deep research*, then let
verification and position sizing do the work.

---

## 1. What actually precedes large moves

Most multi-baggers in Indian equities come from one of four patterns. All of them
are visible in data **before** the price finishes moving, though never with
certainty.

### A. Earnings inflection (most durable)
- Revenue growth **accelerating** (latest quarter YoY > trailing 3y CAGR).
- Operating margin expanding while sales grow — operating leverage.
- PAT growing faster than sales (fixed costs absorbed, interest falling).
- Capacity coming online, new plant/order book, export approval, price hike.
- Low base + high incremental ROCE.

**Screen signature:** `latest_q_sales_yoy > revenue_cagr_3y`, `opm_trend > 0`,
`latest_q_pat_yoy > latest_q_sales_yoy`, `roce > 15`.

### B. Re-rating from a low base
- A business the market priced for failure starts compounding.
- Deleveraging (debt/equity falling), promoter buying, block deals by institutions.
- P/E re-rates as uncertainty falls; earnings also grow → double engine.

**Screen signature:** `pe` low relative to sector, `debt_to_equity` falling,
`promoter_change_1y >= 0`, positive 6-month momentum.

### C. Structural scarcity / policy tailwind
- Defence, railways, power capex, semiconductors, specialty chemicals, EMS.
- Order book and guidance rise faster than reported revenue.
- Sector-wide re-rating lifts even average operators — beware owning the worst
  operator in a hot sector.

**Screen signature:** sector momentum + rising sales + expanding margins.

### D. Supply squeeze (fastest, least reliable)
- Small float, high delivery volumes, sudden volume expansion, upper circuits.
- Frequently operator-driven. Easy to mistake for a fundamental story.

**Screen signature:** `volume_expansion` high, low market cap, low free float.
**Treat this as a warning, not a buy signal.**

---

## 2. The screen in this repo

`config/screens/exponential_candidates.yaml` combines A and B:

```bash
cd backend
uv run stocklab screen ../config/screens/exponential_candidates.yaml --limit 50
```

Filters: ₹300–25,000 Cr market cap, 3y revenue/EPS CAGR ≥ 18%, latest-quarter
sales and PAT growing ≥ 15%, ROCE ≥ 15%, debt/equity ≤ 1, PEG ≤ 2.5, price within
30% of its 52-week high, and turnover ≥ ₹1 Cr/day.

Why these bounds:
- **Below ~₹300 Cr** — liquidity and governance risk dominate; you cannot size.
- **Above ~₹25,000 Cr** — a 5x in 2 years requires enormous absolute earnings.
- **Turnover floor** — protects against names you can't exit.
- **52-week-high proximity** — fundamentals plus price confirmation; avoid catching falling knives.

---

## 3. Red flags that kill the thesis

Before buying anything from a screen, open the company page in this app and check:

| Red flag | Why it matters |
|---|---|
| Promoter pledge > 0 | Forced selling risk; often hidden leverage |
| Promoter holding falling | Insiders selling into strength |
| CFO / operating profit < 0.6 | Profits are accounting, not cash |
| Receivable days rising fast | Channel stuffing / weak customers |
| Inventory days rising fast | Demand is not real |
| Auditor resignation / qualified opinion | Governance |
| Related-party transactions > 5% of revenue | Value leakage |
| Micro-cap + low turnover | Manipulation, no exit |
| Sudden 3x with no earnings change | Pump, not inflection |
| Constant equity dilution | Growth funded by shareholders, not returns |

The company page computes several of these automatically. It cannot see auditor
resignations or related-party deals — read the annual report and concalls.

---

## 4. Process, not prediction

1. **Screen** weekly, not daily. Save the CSV for tracking.
2. **Verify** 5–10 names: latest annual report, last 3 concalls, investor
   presentation, credit rating report, exchange announcements.
3. **Track** the thesis in one sentence: *"Revenue will grow X% because Y, and
   margins will do Z."* If you can't write it, skip.
4. **Wait for confirmation** — one or two quarters of delivered numbers.
5. **Size** so a 100% loss is survivable. Micro-caps: ≤ 2–3% of capital.
6. **Review** after every result. Sell when the thesis breaks, not when the price dips.

---

## 5. Position sizing math

If a name can 5x but has a 40% chance of going to zero, the Kelly fraction is
negative unless your edge is real. Most "exponential" candidates are option-like:
size them like options.

- Core (quality compounders): 5–10% each.
- Growth candidates: 2–5% each.
- Speculative micro-caps: 0.5–2% each.
- Total speculative sleeve: ≤ 20% of portfolio.

---

## 6. Backtesting caveats

If you later backtest this:

- **Survivorship bias** — today's database excludes delisted failures.
- **Look-ahead bias** — Screener financials are restated; the numbers you see now
  are not what the market saw then.
- **Regime change** — 2020–21 liquidity conditions will not repeat identically.
- **Transaction costs & impact** — micro-cap backtests ignore slippage.

A clean way forward is to **snapshot the database monthly** (export CSV) and build
your own point-in-time history from here.

---

## 7. The uncomfortable truth

There is no reliable short-term exponential-return signal. If there were, it
would be arbitraged away. What works is a repeatable process: many small edges,
strict risk control, and avoiding the obvious traps. This tool narrows 5,000
companies to a few dozen candidates. The rest is judgement and work.

*Nothing here is investment advice.*
