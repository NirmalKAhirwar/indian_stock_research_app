import { useQuery } from '@tanstack/react-query'
import {
  ArrowUpRight,
  Building2,
  Database,
  ListChecks,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { ScorePill, StatCard } from '../components/ui'
import { api } from '../lib/api'
import { fmtCr, fmtNum } from '../lib/format'

export default function Dashboard() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: api.health,
    refetchInterval: 15_000,
  })
  const top = useQuery({
    queryKey: ['top-companies'],
    queryFn: () => api.companies({ limit: 12, sort: 'composite' }),
  })
  const sectors = useQuery({ queryKey: ['sectors'], queryFn: api.sectors })
  const auth = useQuery({ queryKey: ['auth'], queryFn: api.auth })

  const totalSectors = sectors.data?.items.length ?? 0
  const crawl = health.data?.crawl ?? {}
  const pending = (crawl.pending ?? 0) + (crawl.failed ?? 0)
  const crawled = crawl.done ?? 0
  const totalQueue = crawled + pending
  const crawlPct = totalQueue ? Math.round((crawled / totalQueue) * 100) : 0

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">
            Sector-relative quality, growth, momentum and risk scores across the Indian
            market.
          </p>
        </div>
        <Link
          to="/screener"
          className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-400/10 px-3 py-2 text-xs font-medium text-emerald-200 transition hover:bg-emerald-400/15"
        >
          Open screener <ArrowUpRight size={14} />
        </Link>
      </header>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard
          label="Companies"
          value={health.data?.active_companies ?? '—'}
          sub={`${health.data?.companies ?? 0} tracked · merged hidden`}
          icon={<Building2 size={16} />}
        />
        <StatCard
          label="Scored"
          value={health.data?.scored ?? '—'}
          sub="latest factor run"
          icon={<Sparkles size={16} />}
        />
        <StatCard
          label="Crawl queue"
          value={pending ? pending.toLocaleString('en-IN') : '—'}
          sub={`${crawlPct}% · ${crawled.toLocaleString('en-IN')} crawled`}
          icon={<ListChecks size={16} />}
        />
        <StatCard
          label="Sectors"
          value={totalSectors || '—'}
          sub="used for relative ranking"
          icon={<Database size={16} />}
        />
        <StatCard
          label="Screener session"
          value={auth.data?.authenticated ? 'Connected' : 'Public only'}
          sub={auth.data?.message ?? 'checking cookies…'}
          icon={<ShieldCheck size={16} />}
        />
      </section>

      <section className="grid gap-4 lg:grid-cols-[1fr_320px]">
        <div className="overflow-hidden rounded-xl border border-slate-800/80 bg-slate-900/30">
          <div className="flex items-center justify-between border-b border-slate-800/70 px-4 py-3">
            <div>
              <h2 className="text-sm font-medium text-slate-200">Top composite scores</h2>
              <p className="text-[11px] text-slate-500">
                A candidate list — verify the business before acting.
              </p>
            </div>
            <span className="text-[11px] text-slate-500">
              {top.data?.count ?? 0} companies
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900/60 text-[10px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-2 font-medium">#</th>
                  <th className="px-4 py-2 font-medium">Company</th>
                  <th className="px-4 py-2 font-medium">Sector</th>
                  <th className="px-4 py-2 text-right font-medium">Mcap</th>
                  <th className="px-4 py-2 text-right font-medium">Growth</th>
                  <th className="px-4 py-2 text-right font-medium">Quality</th>
                  <th className="px-4 py-2 text-right font-medium">Mom.</th>
                  <th className="px-4 py-2 text-right font-medium">P/E</th>
                  <th className="px-4 py-2 text-right font-medium">Score</th>
                </tr>
              </thead>
              <tbody>
                {top.data?.items.map((company, index) => {
                  const scores = company.scores
                  return (
                    <tr
                      key={company.id}
                      className="border-t border-slate-800/50 transition hover:bg-slate-800/30"
                    >
                      <td className="px-4 py-2 text-slate-600">{index + 1}</td>
                      <td className="px-4 py-2">
                        <Link
                          to={`/company/${company.id}`}
                          className="font-medium text-slate-200 hover:text-emerald-300"
                        >
                          {company.name}
                        </Link>
                        <div className="text-[10px] text-slate-500">
                          {company.nse_code || company.bse_code || '—'}
                        </div>
                      </td>
                      <td className="max-w-[160px] truncate px-4 py-2 text-slate-400">
                        {company.sector || 'Unknown'}
                      </td>
                      <td className="px-4 py-2 text-right text-slate-300 tabular">
                        {fmtCr(company.market_cap_cr)}
                      </td>
                      <td className="px-4 py-2 text-right tabular">
                        <ScorePill value={scores?.growth} />
                      </td>
                      <td className="px-4 py-2 text-right tabular">
                        <ScorePill value={scores?.quality} />
                      </td>
                      <td className="px-4 py-2 text-right tabular">
                        <ScorePill value={scores?.momentum} />
                      </td>
                      <td className="px-4 py-2 text-right text-slate-300 tabular">
                        {fmtNum(company.pe, 1)}
                      </td>
                      <td className="px-4 py-2 text-right tabular">
                        <ScorePill value={scores?.composite} />
                      </td>
                    </tr>
                  )
                })}
                {!top.data?.items.length && (
                  <tr>
                    <td colSpan={9} className="px-4 py-10 text-center text-slate-500">
                      No companies yet. Run <code className="text-slate-300">stocklab seed</code>{' '}
                      and <code className="text-slate-300">stocklab crawl</code>.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
            <h2 className="text-sm font-medium text-slate-200">Sector coverage</h2>
            <p className="mb-3 text-[11px] text-slate-500">
              Scores are percentile-ranked inside each sector when it has 8+ names.
            </p>
            <div className="space-y-2">
              {sectors.data?.items.slice(0, 9).map((sector) => {
                const max = sectors.data?.items[0]?.count || 1
                return (
                  <div key={sector.sector}>
                    <div className="flex justify-between text-[11px]">
                      <span className="truncate pr-2 text-slate-400">{sector.sector}</span>
                      <span className="text-slate-500 tabular">{sector.count}</span>
                    </div>
                    <div className="mt-1 h-1 overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full bg-cyan-400/70"
                        style={{ width: `${(sector.count / max) * 100}%` }}
                      />
                    </div>
                  </div>
                )
              })}
            </div>
          </div>

          <div className="rounded-xl border border-amber-500/20 bg-amber-400/5 p-4">
            <h2 className="text-sm font-medium text-amber-200">Reality check</h2>
            <p className="mt-1 text-[11px] leading-relaxed text-amber-100/70">
              “Exponential” short-term moves are rare and mostly driven by earnings
              surprises plus re-rating. This tool ranks expectancy, not certainty. Most
              micro-cap spikes are traps: check pledge, cash conversion, promoter selling
              and liquidity before risking money.
            </p>
            <Link
              to="/playbook"
              className="mt-2 inline-flex items-center gap-1 text-[11px] text-amber-200/90 hover:text-amber-100"
            >
              Read the playbook <ArrowUpRight size={11} />
            </Link>
          </div>

          <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4 text-[11px] text-slate-500">
            <div className="mb-1 text-slate-300">Composite weights</div>
            Growth 30% · Quality 25% · Momentum 25% · Valuation 10% · Risk 10%
            <div className="mt-2">
              Latest ROCE / ROE are shown from the company snapshot; growth is annual +
              latest-quarter YoY.
            </div>
            <div className="mt-2 text-slate-600">
              {health.data && <>DB: {health.data.database.split('/').slice(-1)[0]}</>}
            </div>
          </div>
        </aside>
      </section>
    </div>
  )
}
