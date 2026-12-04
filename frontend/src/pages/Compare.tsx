import { useQuery } from '@tanstack/react-query'
import { GitCompareArrows, Plus, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Company, type CompanyDetail } from '../lib/api'
import { fmtCr, fmtNum, fmtPct, metric } from '../lib/format'

const METRIC_ROWS: Array<{
  label: string
  get: (detail: CompanyDetail) => string
}> = [
  { label: 'Sector', get: (d) => d.company.sector || 'Unknown' },
  { label: 'Market cap', get: (d) => fmtCr(d.company.market_cap_cr) },
  { label: 'Price', get: (d) => fmtNum(d.company.current_price, 2) },
  { label: 'P/E', get: (d) => fmtNum(d.company.pe, 1) },
  { label: 'Composite', get: (d) => fmtNum(d.scores?.composite ?? null, 1) },
  { label: 'Growth', get: (d) => fmtNum(d.scores?.growth ?? null, 1) },
  { label: 'Quality', get: (d) => fmtNum(d.scores?.quality ?? null, 1) },
  { label: 'Momentum', get: (d) => fmtNum(d.scores?.momentum ?? null, 1) },
  { label: 'Valuation', get: (d) => fmtNum(d.scores?.valuation ?? null, 1) },
  { label: 'Risk', get: (d) => fmtNum(d.scores?.risk ?? null, 1) },
  { label: 'Revenue CAGR 3y', get: (d) => fmtPct(metric(d.scores?.metrics, 'revenue_cagr_3y')) },
  { label: 'EPS CAGR 3y', get: (d) => fmtPct(metric(d.scores?.metrics, 'eps_cagr_3y')) },
  { label: 'Latest qtr sales YoY', get: (d) => fmtPct(metric(d.scores?.metrics, 'latest_q_sales_yoy')) },
  { label: 'Latest qtr PAT YoY', get: (d) => fmtPct(metric(d.scores?.metrics, 'latest_q_pat_yoy')) },
  { label: 'ROE', get: (d) => fmtPct(metric(d.scores?.metrics, 'roe')) },
  { label: 'ROCE', get: (d) => fmtPct(metric(d.scores?.metrics, 'roce')) },
  { label: 'Debt / equity', get: (d) => fmtNum(metric(d.scores?.metrics, 'debt_to_equity'), 2) },
  { label: 'CFO / operating profit', get: (d) => fmtNum(metric(d.scores?.metrics, 'cfo_to_op'), 2) },
  { label: 'PEG', get: (d) => fmtNum(metric(d.scores?.metrics, 'peg'), 2) },
  { label: '6 month return', get: (d) => fmtPct(metric(d.scores?.metrics, 'return_6m')) },
  { label: 'From 52w high', get: (d) => fmtPct(metric(d.scores?.metrics, 'dist_52w_high_pct')) },
  { label: 'Avg turnover', get: (d) => `${fmtNum(metric(d.scores?.metrics, 'avg_turnover_cr'), 2)} Cr` },
]

function useCompanyDetails(ids: number[]) {
  return useQuery({
    queryKey: ['compare', ids],
    queryFn: async () => {
      const details = await Promise.all(ids.map((id) => api.company(id)))
      return details
    },
    enabled: ids.length > 0,
  })
}

function AddCompany({ selected, onAdd }: { selected: number[]; onAdd: (company: Company) => void }) {
  const [query, setQuery] = useState('')
  const { data } = useQuery({
    queryKey: ['compare-search', query],
    queryFn: () => api.companies({ q: query, limit: 8 }),
    enabled: query.trim().length >= 1,
  })

  return (
    <div className="relative">
      <input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Add a company to compare…"
        className="w-full rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-xs text-slate-200 outline-none placeholder:text-slate-500 focus:border-emerald-500/60"
      />
      {query.trim() && data?.items.length ? (
        <div className="absolute left-0 right-0 top-full z-20 mt-1.5 overflow-hidden rounded-lg border border-slate-800 bg-[#0b1220] shadow-xl">
          {data.items
            .filter((company) => !selected.includes(company.id))
            .map((company) => (
              <button
                key={company.id}
                type="button"
                onClick={() => {
                  onAdd(company)
                  setQuery('')
                }}
                className="flex w-full items-center justify-between gap-2 border-b border-slate-800/60 px-3 py-2 text-left text-xs last:border-0 hover:bg-slate-800/50"
              >
                <span className="truncate text-slate-200">{company.name}</span>
                <span className="flex shrink-0 items-center gap-1 text-[10px] text-slate-500">
                  {company.nse_code || '—'} <Plus size={11} />
                </span>
              </button>
            ))}
        </div>
      ) : null}
    </div>
  )
}

export default function Compare() {
  const [selected, setSelected] = useState<Array<Pick<Company, 'id' | 'name' | 'nse_code'>>>([])
  const ids = selected.map((company) => company.id)
  const details = useCompanyDetails(ids)

  const ordered = useMemo(() => details.data ?? [], [details.data])

  const add = (company: Company) => {
    setSelected((previous) =>
      previous.some((item) => item.id === company.id) || previous.length >= 5
        ? previous
        : [...previous, { id: company.id, name: company.name, nse_code: company.nse_code }],
    )
  }

  return (
    <div className="space-y-5">
      <header>
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-white">
          <GitCompareArrows size={20} className="text-emerald-300" /> Compare
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Put up to five companies side by side. Scores are percentile ranks, so compare them
          within the same sector where possible.
        </p>
      </header>

      <section className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_auto]">
          <AddCompany selected={ids} onAdd={add} />
          <div className="flex flex-wrap items-center gap-2">
            {selected.map((company) => (
              <span
                key={company.id}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-300"
              >
                {company.nse_code || company.name}
                <button
                  type="button"
                  onClick={() => setSelected((previous) => previous.filter((item) => item.id !== company.id))}
                  className="text-slate-500 hover:text-rose-300"
                  aria-label={`Remove ${company.name}`}
                >
                  <X size={11} />
                </button>
              </span>
            ))}
            {selected.length > 0 && (
              <button
                type="button"
                onClick={() => setSelected([])}
                className="text-[11px] text-slate-500 hover:text-slate-300"
              >
                Clear all
              </button>
            )}
          </div>
        </div>
      </section>

      {!selected.length && (
        <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/20 p-12 text-center">
          <div className="text-sm font-medium text-slate-300">Nothing to compare yet</div>
          <div className="mt-1 text-xs text-slate-500">
            Search above to add companies, or open one from the{' '}
            <Link to="/" className="text-emerald-300 underline-offset-2 hover:underline">
              dashboard
            </Link>
            .
          </div>
        </div>
      )}

      {details.isLoading && (
        <div className="py-10 text-center text-xs text-slate-500">Loading companies…</div>
      )}

      {!!ordered.length && (
        <section className="overflow-hidden rounded-xl border border-slate-800/80 bg-slate-900/30">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-xs">
              <thead className="bg-slate-900/60 text-[10px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="sticky left-0 bg-slate-900/95 px-4 py-2 font-medium">Metric</th>
                  {ordered.map((detail) => (
                    <th key={detail.company.id} className="px-4 py-2 font-medium">
                      <Link
                        to={`/company/${detail.company.id}`}
                        className="text-slate-200 hover:text-emerald-300"
                      >
                        {detail.company.name}
                      </Link>
                      <div className="text-[10px] font-normal normal-case text-slate-500">
                        {detail.company.nse_code || detail.company.bse_code || '—'}
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {METRIC_ROWS.map((row) => (
                  <tr key={row.label} className="border-t border-slate-800/50">
                    <td className="sticky left-0 bg-[#0a1020] px-4 py-2 text-slate-400">
                      {row.label}
                    </td>
                    {ordered.map((detail) => (
                      <td
                        key={`${detail.company.id}-${row.label}`}
                        className="px-4 py-2 text-slate-200 tabular"
                      >
                        {row.get(detail)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}
