import { AlertTriangle, ArrowUpRight, CheckCircle2, Scale, ShieldAlert } from 'lucide-react'
import { Link } from 'react-router-dom'

const patterns = [
  {
    name: 'Earnings inflection',
    tag: 'Most durable',
    body: 'Sales growth accelerates, operating margins expand while revenue grows, and profit grows faster than sales. This is operating leverage showing up in the numbers.',
    signature: 'Latest qtr sales YoY > 3y CAGR · OPM trend > 0 · PAT growth > sales growth',
  },
  {
    name: 'Re-rating from a low base',
    tag: 'Double engine',
    body: 'A business priced for failure starts compounding. Deleveraging, promoter buying and institutional accumulation reduce uncertainty while earnings recover.',
    signature: 'Low P/E vs sector · falling debt/equity · promoter change ≥ 0 · positive 6m return',
  },
  {
    name: 'Policy / scarcity tailwind',
    tag: 'Sector-wide',
    body: 'Defence, railways, power capex, semiconductors, specialty chemicals or EMS. Order books and guidance rise faster than reported revenue. Avoid the worst operator in a hot sector.',
    signature: 'Rising sector momentum · sales growth · expanding margins · order-book commentary',
  },
  {
    name: 'Supply squeeze',
    tag: 'Least reliable',
    body: 'Small float, sudden volume expansion and upper circuits. Frequently operator-driven. Treat this as a warning to investigate, never as a buy signal.',
    signature: 'Volume expansion · tiny market cap · low free float · no matching earnings change',
  },
]

const checks = [
  'Promoter pledge is zero, or explainable and falling.',
  'Promoter holding is stable or rising, not sliding quarter after quarter.',
  'Operating cash flow is at least ~60% of operating profit.',
  'Receivable and inventory days are not rising much faster than sales.',
  'No auditor resignation, qualified opinion or repeated related-party deals.',
  'The company can explain the growth: capacity, orders, pricing or a new market.',
  'Average daily turnover is high enough to exit a position without moving the price.',
  'A 100% loss on this position would not change your financial plan.',
]

const redFlags = [
  ['Promoter pledge > 0', 'Forced-selling risk and hidden leverage'],
  ['Promoter holding falling', 'Insiders selling into strength'],
  ['CFO / operating profit < 0.6', 'Profits are accounting, not cash'],
  ['Receivable days rising fast', 'Channel stuffing or weak customers'],
  ['Inventory days rising fast', 'Demand may not be real'],
  ['Micro-cap + low turnover', 'Manipulation and no exit'],
  ['Sudden 3x with no earnings change', 'Pump, not inflection'],
  ['Constant equity dilution', 'Growth funded by shareholders, not returns'],
]

export default function Playbook() {
  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Playbook</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">
            How to use the scores, what usually precedes large moves, and the checks that
            matter more than any screen.
          </p>
        </div>
        <Link
          to="/screener"
          className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-400/10 px-3 py-2 text-xs font-medium text-emerald-200 transition hover:bg-emerald-400/15"
        >
          Open screener <ArrowUpRight size={14} />
        </Link>
      </header>

      <section className="rounded-xl border border-amber-500/25 bg-amber-400/5 p-4">
        <div className="flex items-start gap-2.5">
          <AlertTriangle size={17} className="mt-0.5 shrink-0 text-amber-300" />
          <div>
            <h2 className="text-sm font-medium text-amber-200">The uncomfortable truth</h2>
            <p className="mt-1 text-xs leading-relaxed text-amber-100/75">
              There is no reliable short-term exponential-return signal. If there were, it
              would be arbitraged away. A high score is a research starting point, not a
              prediction. Most micro-cap spikes are traps. This tool narrows thousands of
              companies to a few dozen candidates; the rest is verification and position
              sizing. Nothing here is investment advice.
            </p>
          </div>
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-medium text-slate-200">What usually precedes large moves</h2>
        <div className="grid gap-3 md:grid-cols-2">
          {patterns.map((pattern) => (
            <article
              key={pattern.name}
              className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4"
            >
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-sm font-medium text-slate-100">{pattern.name}</h3>
                <span className="shrink-0 rounded-full border border-slate-700 px-2 py-0.5 text-[10px] text-slate-400">
                  {pattern.tag}
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">{pattern.body}</p>
              <p className="mt-3 border-t border-slate-800/70 pt-2 text-[10px] leading-relaxed text-cyan-300/70">
                {pattern.signature}
              </p>
            </article>
          ))}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-[1fr_340px]">
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
          <div className="mb-3 flex items-center gap-2">
            <ShieldAlert size={16} className="text-rose-300" />
            <h2 className="text-sm font-medium text-slate-200">Red flags that kill the thesis</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[10px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="py-1.5 pr-3 font-medium">Signal</th>
                  <th className="py-1.5 font-medium">Why it matters</th>
                </tr>
              </thead>
              <tbody>
                {redFlags.map(([signal, why]) => (
                  <tr key={signal} className="border-t border-slate-800/50">
                    <td className="whitespace-nowrap py-1.5 pr-3 text-slate-300">{signal}</td>
                    <td className="py-1.5 text-slate-500">{why}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-[10px] text-slate-600">
            The company page computes several of these automatically. It cannot see auditor
            resignations or related-party deals — read the annual report and concalls.
          </p>
        </div>

        <aside className="space-y-4">
          <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
            <div className="mb-3 flex items-center gap-2">
              <CheckCircle2 size={16} className="text-emerald-300" />
              <h2 className="text-sm font-medium text-slate-200">Before you buy</h2>
            </div>
            <ul className="space-y-2">
              {checks.map((check) => (
                <li key={check} className="flex items-start gap-2 text-[11px] leading-relaxed text-slate-400">
                  <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400/70" />
                  {check}
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
            <div className="mb-2 flex items-center gap-2">
              <Scale size={16} className="text-cyan-300" />
              <h2 className="text-sm font-medium text-slate-200">Position sizing</h2>
            </div>
            <div className="space-y-1.5 text-[11px] text-slate-400">
              <p>Quality compounders: 5–10% each.</p>
              <p>Growth candidates: 2–5% each.</p>
              <p>Speculative micro-caps: 0.5–2% each.</p>
              <p>Total speculative sleeve: ≤ 20% of portfolio.</p>
            </div>
            <p className="mt-3 text-[10px] leading-relaxed text-slate-600">
              Option-like names should be sized like options. If a 100% loss would change your
              plan, the position is too large.
            </p>
          </div>
        </aside>
      </section>

      <section className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
        <h2 className="text-sm font-medium text-slate-200">How the score is built</h2>
        <p className="mt-1 text-xs text-slate-500">
          Each metric is ranked as a percentile against sector peers (or the full universe
          when a sector has fewer than 8 names). Pillars are averaged, then weighted.
        </p>
        <div className="mt-3 grid gap-2 sm:grid-cols-5">
          {[
            ['Growth', '30%', 'Revenue / EPS CAGR, latest-quarter YoY, margin trend'],
            ['Quality', '25%', 'ROE, ROCE, cash conversion, leverage, promoter holding'],
            ['Momentum', '25%', '1/3/6/12m returns, DMA position, 52w high, volume'],
            ['Valuation', '10%', 'PEG, P/E, earnings yield'],
            ['Risk', '10%', 'Volatility, drawdown, liquidity'],
          ].map(([pillar, weight, detail]) => (
            <div key={pillar} className="rounded-lg border border-slate-800 bg-slate-950/40 p-2.5">
              <div className="flex items-baseline justify-between">
                <span className="text-xs font-medium text-slate-200">{pillar}</span>
                <span className="text-[10px] text-emerald-300">{weight}</span>
              </div>
              <p className="mt-1 text-[10px] leading-relaxed text-slate-500">{detail}</p>
            </div>
          ))}
        </div>
        <p className="mt-3 text-[10px] leading-relaxed text-slate-600">
          Process: screen weekly → verify 5–10 names → write the thesis in one sentence →
          wait for one or two quarters of delivery → size so a total loss is survivable →
          review after every result. Sell when the thesis breaks, not when the price dips.
        </p>
      </section>
    </div>
  )
}
