import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, ArrowLeft, ExternalLink } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ScoreBar, ScorePill } from '../components/ui'
import { api, type Statement } from '../lib/api'
import { fmtCr, fmtInt, fmtNum, fmtPct, fmtPrice, metric } from '../lib/format'

export default function CompanyPage() {
  const params = useParams<{ id: string }>()
  const companyId = Number(params.id)
  const { data, isLoading, isError } = useQuery({
    queryKey: ['company', companyId],
    queryFn: () => api.company(companyId),
    enabled: Number.isFinite(companyId),
  })

  if (isLoading) {
    return <div className="py-20 text-center text-sm text-slate-500">Loading company…</div>
  }
  if (isError || !data) {
    return (
      <div className="py-20 text-center text-sm text-rose-300">
        Company not found. <Link to="/" className="underline">Go back</Link>
      </div>
    )
  }

  const { company, scores, annual, quarterly, shareholding, prices } = data
  const metrics = scores?.metrics
  const chartData = prices
    .filter((point) => point.close != null)
    .map((point) => ({ date: point.date.slice(0, 10), close: point.close, dma50: point.dma50 }))

  const latestShareholding = shareholding[shareholding.length - 1]

  const flags: string[] = []
  const debtToEquity = metric(metrics, 'debt_to_equity')
  const cfoToOp = metric(metrics, 'cfo_to_op')
  const promoter = metric(metrics, 'promoter_holding')
  const revenueCagr = metric(metrics, 'revenue_cagr_3y')
  const qPat = metric(metrics, 'latest_q_pat_yoy')
  const turnover = metric(metrics, 'avg_turnover_cr')
  const distHigh = metric(metrics, 'dist_52w_high_pct')

  if (debtToEquity != null && debtToEquity > 1.5)
    flags.push('Debt/equity above 1.5 — check whether this is a lender or a leveraged business.')
  if (cfoToOp != null && cfoToOp < 0.5)
    flags.push('Operating cash flow is less than half of operating profit — earnings quality concern.')
  if (promoter != null && promoter < 25)
    flags.push('Promoter holding below 25% — low skin in the game.')
  if (revenueCagr != null && revenueCagr < 0)
    flags.push('Revenue has been shrinking over 3 years.')
  if (qPat != null && qPat < -20)
    flags.push('Latest quarter profit is down more than 20% year-on-year.')
  if (turnover != null && turnover < 1)
    flags.push('Average daily turnover below ₹1 Cr — liquidity and manipulation risk.')
  if (distHigh != null && distHigh > 35)
    flags.push('Price is more than 35% below its 52-week high — momentum is broken.')

  return (
    <div className="space-y-5">
      <Link
        to="/"
        className="inline-flex items-center gap-1 text-[11px] text-slate-500 hover:text-slate-300"
      >
        <ArrowLeft size={12} /> Back to dashboard
      </Link>

      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">{company.name}</h1>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-500">
            <span>{company.nse_code || company.bse_code || '—'}</span>
            {company.bse_code && <span>BSE: {company.bse_code}</span>}
            <span>{company.sector || 'Unknown sector'}</span>
            {company.industry && <span>{company.industry}</span>}
            {company.url && (
              <a
                href={`https://www.screener.in${company.url}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-slate-500 hover:text-emerald-300"
              >
                Screener <ExternalLink size={10} />
              </a>
            )}
          </div>
        </div>
        <div className="flex flex-wrap gap-4">
          <HeaderStat label="Price" value={fmtPrice(company.current_price)} />
          <HeaderStat label="Market cap" value={fmtCr(company.market_cap_cr)} />
          <HeaderStat label="P/E" value={fmtNum(company.pe, 1)} />
          <HeaderStat label="ROCE" value={fmtPct(company.roce)} />
          <HeaderStat
            label="52w range"
            value={`${fmtPrice(company.low_52w)} – ${fmtPrice(company.high_52w)}`}
          />
        </div>
      </header>

      <section className="grid gap-4 lg:grid-cols-[300px_1fr]">
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-medium text-slate-200">Factor scores</h2>
            <ScorePill value={scores?.composite} />
          </div>
          <div className="space-y-3">
            <ScoreBar label="Growth (30%)" value={scores?.growth ?? null} />
            <ScoreBar label="Quality (25%)" value={scores?.quality ?? null} />
            <ScoreBar label="Momentum (25%)" value={scores?.momentum ?? null} />
            <ScoreBar label="Valuation (10%)" value={scores?.valuation ?? null} />
            <ScoreBar label="Risk (10%)" value={scores?.risk ?? null} />
          </div>
          <p className="mt-3 text-[10px] leading-relaxed text-slate-500">
            Percentile ranks vs sector peers (or the full universe when the sector has fewer
            than 8 names).
          </p>
          {scores?.as_of && (
            <p className="mt-1 text-[10px] text-slate-600">
              Scored {new Date(scores.as_of).toLocaleDateString()}
            </p>
          )}
        </div>

        <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-medium text-slate-200">Price history</h2>
            <div className="flex items-center gap-3 text-[10px] text-slate-500">
              <span className="inline-flex items-center gap-1">
                <span className="h-0.5 w-4 bg-emerald-400" /> Close
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-0.5 w-4 border-t border-dashed border-cyan-400" /> 50 DMA
              </span>
            </div>
          </div>
          <div className="h-[300px]">
            {chartData.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                  <defs>
                    <linearGradient id="closeFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#34d399" stopOpacity={0.32} />
                      <stop offset="100%" stopColor="#34d399" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tick={{ fill: '#64748b', fontSize: 10 }}
                    minTickGap={50}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    tick={{ fill: '#64748b', fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                    width={60}
                    domain={['auto', 'auto']}
                  />
                  <Tooltip
                    contentStyle={{
                      background: '#0b1220',
                      border: '1px solid #1e293b',
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                    labelStyle={{ color: '#94a3b8' }}
                  />
                  <Area
                    type="monotone"
                    dataKey="close"
                    stroke="#34d399"
                    strokeWidth={1.8}
                    fill="url(#closeFill)"
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="dma50"
                    stroke="#38bdf8"
                    strokeWidth={1.2}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                No price history stored yet.
              </div>
            )}
          </div>
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
          <h2 className="mb-3 text-sm font-medium text-slate-200">Key metrics</h2>
          <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
            <Metric label="Revenue CAGR 3y" value={fmtPct(metric(metrics, 'revenue_cagr_3y'))} />
            <Metric label="EPS CAGR 3y" value={fmtPct(metric(metrics, 'eps_cagr_3y'))} />
            <Metric label="Latest qtr sales YoY" value={fmtPct(metric(metrics, 'latest_q_sales_yoy'))} />
            <Metric label="Latest qtr PAT YoY" value={fmtPct(metric(metrics, 'latest_q_pat_yoy'))} />
            <Metric label="ROE" value={fmtPct(metric(metrics, 'roe'))} />
            <Metric label="ROCE" value={fmtPct(metric(metrics, 'roce'))} />
            <Metric label="Debt / equity" value={fmtNum(metric(metrics, 'debt_to_equity'), 2)} />
            <Metric label="CFO / operating profit" value={fmtNum(metric(metrics, 'cfo_to_op'), 2)} />
            <Metric label="PEG" value={fmtNum(metric(metrics, 'peg'), 2)} />
            <Metric label="1 month return" value={fmtPct(metric(metrics, 'return_1m'))} />
            <Metric label="3 month return" value={fmtPct(metric(metrics, 'return_3m'))} />
            <Metric label="6 month return" value={fmtPct(metric(metrics, 'return_6m'))} />
            <Metric label="12 month return" value={fmtPct(metric(metrics, 'return_12m'))} />
            <Metric label="From 52w high" value={fmtPct(metric(metrics, 'dist_52w_high_pct'))} />
            <Metric label="Max drawdown" value={fmtPct(metric(metrics, 'max_drawdown_pct'))} />
            <Metric label="Volatility (ann.)" value={fmtPct(metric(metrics, 'volatility'))} />
            <Metric
              label="Volume expansion"
              value={fmtNum(metric(metrics, 'volume_expansion'), 2)}
            />
            <Metric label="Avg turnover" value={`${fmtNum(metric(metrics, 'avg_turnover_cr'), 2)} Cr`} />
          </div>
        </div>

        <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
          <h2 className="mb-3 text-sm font-medium text-slate-200">Shareholding</h2>
          {latestShareholding ? (
            <div className="space-y-2">
              <HoldingBar label="Promoters" value={latestShareholding.promoters ?? null} />
              <HoldingBar label="FIIs" value={latestShareholding.fiis ?? null} />
              <HoldingBar label="DIIs" value={latestShareholding.diis ?? null} />
              <HoldingBar label="Government" value={latestShareholding.government ?? null} />
              <HoldingBar label="Public" value={latestShareholding.public ?? null} />
              <div className="pt-1 text-[10px] text-slate-500">
                As of {latestShareholding.period_label}
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-500">No shareholding data.</div>
          )}
        </div>
      </section>

      <section className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
        <h2 className="mb-3 text-sm font-medium text-slate-200">Automatic red flags</h2>
        {flags.length ? (
          <ul className="space-y-1.5">
            {flags.map((flag) => (
              <li key={flag} className="flex items-start gap-2 text-xs text-amber-200/90">
                <AlertTriangle size={13} className="mt-0.5 shrink-0 text-amber-400" />
                {flag}
              </li>
            ))}
          </ul>
        ) : (
          <div className="text-xs text-emerald-300/80">
            No automatic red flags from the available data. That is not a clean bill of health —
            read the annual report and concalls.
          </div>
        )}
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <StatementTable title="Annual P&L (₹ Cr)" rows={annual.slice(-10).reverse()} quarterly={false} />
        <StatementTable title="Quarterly P&L (₹ Cr)" rows={quarterly.slice(-8).reverse()} quarterly />
      </section>
    </div>
  )
}

function HeaderStat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-slate-500">{label}</div>
      <div className="mt-0.5 text-sm font-semibold text-slate-100 tabular">{value}</div>
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-2 border-b border-slate-800/50 py-1">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium text-slate-200 tabular">{value}</span>
    </div>
  )
}

function HoldingBar({ label, value }: { label: string; value: number | null }) {
  return (
    <div>
      <div className="flex justify-between text-[11px]">
        <span className="text-slate-400">{label}</span>
        <span className="text-slate-300 tabular">{fmtPct(value)}</span>
      </div>
      <div className="mt-1 h-1 overflow-hidden rounded-full bg-slate-800">
        <div
          className="h-full rounded-full bg-cyan-400/70"
          style={{ width: `${Math.max(0, Math.min(100, value ?? 0))}%` }}
        />
      </div>
    </div>
  )
}

function StatementTable({
  title,
  rows,
  quarterly,
}: {
  title: string
  rows: Statement[]
  quarterly: boolean
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-slate-800/80 bg-slate-900/30">
      <div className="border-b border-slate-800/70 px-4 py-3 text-sm font-medium text-slate-200">
        {title}
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-900/60 text-[10px] uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-3 py-2 font-medium">Period</th>
              <th className="px-3 py-2 text-right font-medium">Sales</th>
              <th className="px-3 py-2 text-right font-medium">Net profit</th>
              <th className="px-3 py-2 text-right font-medium">OPM</th>
              <th className="px-3 py-2 text-right font-medium">EPS</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.period_end}-${quarterly}`} className="border-t border-slate-800/50">
                <td className="px-3 py-1.5 text-slate-300">{row.period_label}</td>
                <td className="px-3 py-1.5 text-right text-slate-300 tabular">{fmtInt(row.sales)}</td>
                <td className="px-3 py-1.5 text-right text-slate-300 tabular">{fmtInt(row.net_profit)}</td>
                <td className="px-3 py-1.5 text-right text-slate-300 tabular">{fmtPct(row.opm_pct)}</td>
                <td className="px-3 py-1.5 text-right text-slate-300 tabular">{fmtNum(row.eps, 2)}</td>
              </tr>
            ))}
            {!rows.length && (
              <tr>
                <td colSpan={5} className="px-3 py-6 text-center text-slate-500">
                  No data.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
