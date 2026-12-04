import { useMutation } from '@tanstack/react-query'
import { Download, Filter, Play, RotateCcw } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState, ScorePill } from '../components/ui'
import { api, type ScreenResponse } from '../lib/api'
import { fmtCr, fmtNum } from '../lib/format'

type Range = { min?: number; max?: number }
type Filters = Record<string, Range | number | boolean | string>

const presets: Record<string, Filters> = {
  'Growth Accelerators': {
    market_cap_cr: { min: 500, max: 50000 },
    avg_turnover_cr: { min: 2 },
    revenue_cagr_3y: { min: 15 },
    eps_cagr_3y: { min: 15 },
    latest_q_sales_yoy: { min: 12 },
    latest_q_pat_yoy: { min: 15 },
    roce: { min: 15 },
    debt_to_equity: { max: 0.75 },
    peg: { max: 2 },
    return_6m: { min: -10 },
    dist_52w_high_pct: { max: 25 },
  },
  'Exponential Candidates': {
    market_cap_cr: { min: 300, max: 25000 },
    avg_turnover_cr: { min: 1 },
    revenue_cagr_3y: { min: 18 },
    eps_cagr_3y: { min: 18 },
    latest_q_sales_yoy: { min: 15 },
    latest_q_pat_yoy: { min: 15 },
    opm_trend: { min: 0 },
    roce: { min: 15 },
    debt_to_equity: { max: 1 },
    peg: { max: 2.5 },
    return_6m: { min: 0 },
    dist_52w_high_pct: { max: 30 },
  },
  'Earnings Inflection': {
    market_cap_cr: { min: 300, max: 50000 },
    avg_turnover_cr: { min: 1 },
    revenue_cagr_3y: { min: 15 },
    eps_cagr_3y: { min: 15 },
    latest_q_sales_yoy: { min: 15 },
    latest_q_pat_yoy: { min: 15 },
    growth_acceleration: { min: 0 },
    pat_outpacing_sales: true,
    opm_trend: { min: 0 },
    roce: { min: 15 },
    debt_to_equity: { max: 1 },
    peg: { max: 3 },
    return_6m: { min: 0 },
    dist_52w_high_pct: { max: 25 },
  },
  'Quality Compounders': {
    market_cap_cr: { min: 1000 },
    roe: { min: 15 },
    roce: { min: 15 },
    cfo_to_op: { min: 0.7 },
    debt_to_equity: { max: 0.5 },
    revenue_cagr_3y: { min: 10 },
    promoter_holding: { min: 30 },
  },
  'Momentum Leaders': {
    market_cap_cr: { min: 500 },
    return_6m: { min: 20 },
    return_12m: { min: 20 },
    above_200dma: true,
    dist_52w_high_pct: { max: 10 },
    avg_turnover_cr: { min: 2 },
  },
  'Turnaround Watch': {
    market_cap_cr: { min: 300 },
    opm_trend: { min: 0 },
    latest_q_pat_yoy: { min: 0 },
    latest_q_sales_yoy: { min: 10 },
    debt_to_equity: { max: 1.5 },
  },
}

const emptyFilters: Filters = {
  market_cap_cr: { min: 500, max: 100000 },
}

function rangeOf(filters: Filters, key: string): Range {
  const value = filters[key]
  return value && typeof value === 'object' ? (value as Range) : {}
}

function numeric(row: ScreenResponse['items'][number], key: string): number | null {
  const value = row[key]
  return typeof value === 'number' ? value : null
}

function text(row: ScreenResponse['items'][number], key: string): string {
  const value = row[key]
  return typeof value === 'string' ? value : ''
}

export default function Screener() {
  const [filters, setFilters] = useState<Filters>(emptyFilters)
  const [activePreset, setActivePreset] = useState('')
  const [sortKey, setSortKey] = useState('composite')
  const mutation = useMutation({
    mutationFn: (nextFilters: Filters) => api.runScreen(nextFilters, 100),
  })

  const setRange = (key: string, bound: 'min' | 'max', raw: string) => {
    setFilters((previous) => {
      const current = { ...rangeOf(previous, key) }
      if (raw === '') delete current[bound]
      else current[bound] = Number(raw)
      const next = { ...previous }
      if (current.min === undefined && current.max === undefined) delete next[key]
      else next[key] = current
      return next
    })
  }

  const setBoolean = (key: string, value: boolean) => {
    setFilters((previous) => {
      const next = { ...previous }
      if (value) next[key] = true
      else delete next[key]
      return next
    })
  }

  const run = (next: Filters = filters) => {
    mutation.mutate(next)
  }

  const applyPreset = (name: string) => {
    setActivePreset(name)
    const next = presets[name]
    setFilters(next)
    run(next)
  }

  const reset = () => {
    setActivePreset('')
    setFilters(emptyFilters)
    mutation.reset()
  }

  const rows = useMemo(() => {
    const items = mutation.data?.items ?? []
    return [...items].sort((a, b) => {
      const left = numeric(a, sortKey)
      const right = numeric(b, sortKey)
      if (left == null) return 1
      if (right == null) return -1
      return right - left
    })
  }, [mutation.data, sortKey])

  const exportCsv = () => {
    if (!rows.length) return
    const headers = Object.keys(rows[0])
    const lines = [
      headers.join(','),
      ...rows.map((row) =>
        headers
          .map((header) => {
            const value = row[header]
            const raw = value == null ? '' : String(value)
            return /[",\n]/.test(raw) ? `"${raw.replaceAll('"', '""')}"` : raw
          })
          .join(','),
      ),
    ]
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `stocklab_screen_${Date.now()}.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Screener</h1>
          <p className="mt-1 text-sm text-slate-500">
            Build a rule set over fundamentals, momentum and valuation. Results are ranked
            by composite score.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {Object.keys(presets).map((name) => (
            <button
              key={name}
              type="button"
              onClick={() => applyPreset(name)}
              className={`rounded-lg border px-2.5 py-1.5 text-[11px] transition ${
                activePreset === name
                  ? 'border-emerald-400/50 bg-emerald-400/10 text-emerald-200'
                  : 'border-slate-700 bg-slate-900/50 text-slate-400 hover:border-slate-600 hover:text-slate-200'
              }`}
            >
              {name}
            </button>
          ))}
        </div>
      </header>

      <section className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-4">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm text-slate-300">
            <Filter size={15} /> Filters
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={reset}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] text-slate-400 hover:text-slate-200"
            >
              <RotateCcw size={12} /> Reset
            </button>
            <button
              type="button"
              onClick={() => run()}
              disabled={mutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-400 px-3 py-1.5 text-[11px] font-semibold text-emerald-950 transition hover:bg-emerald-300 disabled:opacity-60"
            >
              <Play size={12} /> {mutation.isPending ? 'Running…' : 'Run screen'}
            </button>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <RangeField
            label="Market cap (₹ Cr)"
            low={rangeOf(filters, 'market_cap_cr').min}
            high={rangeOf(filters, 'market_cap_cr').max}
            onChange={(bound, value) => setRange('market_cap_cr', bound, value)}
          />
          <NumberField
            label="Min composite score"
            value={rangeOf(filters, 'composite').min}
            placeholder="e.g. 60"
            onChange={(value) => setRange('composite', 'min', value)}
          />
          <NumberField
            label="Min revenue CAGR 3y (%)"
            value={rangeOf(filters, 'revenue_cagr_3y').min}
            placeholder="e.g. 15"
            onChange={(value) => setRange('revenue_cagr_3y', 'min', value)}
          />
          <NumberField
            label="Min EPS CAGR 3y (%)"
            value={rangeOf(filters, 'eps_cagr_3y').min}
            placeholder="e.g. 15"
            onChange={(value) => setRange('eps_cagr_3y', 'min', value)}
          />
          <NumberField
            label="Min ROE (%)"
            value={rangeOf(filters, 'roe').min}
            placeholder="e.g. 15"
            onChange={(value) => setRange('roe', 'min', value)}
          />
          <NumberField
            label="Min ROCE (%)"
            value={rangeOf(filters, 'roce').min}
            placeholder="e.g. 15"
            onChange={(value) => setRange('roce', 'min', value)}
          />
          <NumberField
            label="Max debt / equity"
            value={rangeOf(filters, 'debt_to_equity').max}
            placeholder="e.g. 0.75"
            onChange={(value) => setRange('debt_to_equity', 'max', value)}
          />
          <NumberField
            label="Min 6m return (%)"
            value={rangeOf(filters, 'return_6m').min}
            placeholder="e.g. 0"
            onChange={(value) => setRange('return_6m', 'min', value)}
          />
          <NumberField
            label="Max distance from 52w high (%)"
            value={rangeOf(filters, 'dist_52w_high_pct').max}
            placeholder="e.g. 20"
            onChange={(value) => setRange('dist_52w_high_pct', 'max', value)}
          />
          <NumberField
            label="Min avg turnover (₹ Cr)"
            value={rangeOf(filters, 'avg_turnover_cr').min}
            placeholder="e.g. 2"
            onChange={(value) => setRange('avg_turnover_cr', 'min', value)}
          />
          <label className="flex items-end gap-2 pb-1 text-xs text-slate-400">
            <input
              type="checkbox"
              checked={Boolean(filters.above_200dma)}
              onChange={(event) => setBoolean('above_200dma', event.target.checked)}
              className="h-4 w-4 rounded border-slate-700 bg-slate-900 accent-emerald-400"
            />
            Price above 200 DMA
          </label>
        </div>
      </section>

      <section className="overflow-hidden rounded-xl border border-slate-800/80 bg-slate-900/30">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/70 px-4 py-3">
          <div>
            <h2 className="text-sm font-medium text-slate-200">
              Results {mutation.data ? `· ${rows.length} matches` : ''}
            </h2>
            <p className="text-[11px] text-slate-500">
              Verify names individually — a high score is a starting point, not a signal.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={sortKey}
              onChange={(event) => setSortKey(event.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-[11px] text-slate-300 outline-none"
            >
              <option value="composite">Sort: Composite</option>
              <option value="growth">Sort: Growth</option>
              <option value="quality">Sort: Quality</option>
              <option value="momentum">Sort: Momentum</option>
              <option value="valuation">Sort: Valuation</option>
              <option value="market_cap_cr">Sort: Market cap</option>
            </select>
            <button
              type="button"
              onClick={exportCsv}
              disabled={!rows.length}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] text-slate-400 hover:text-slate-200 disabled:opacity-40"
            >
              <Download size={12} /> CSV
            </button>
          </div>
        </div>

        {mutation.isError && (
          <div className="px-4 py-6 text-xs text-rose-300">
            Screen failed. Is the API running on port 8000?
          </div>
        )}

        {!mutation.data && !mutation.isPending && (
          <div className="p-4">
            <EmptyState
              title="No screen run yet"
              body="Pick a preset above or set your own filters, then hit Run screen."
            />
          </div>
        )}

        {mutation.isPending && (
          <div className="px-4 py-10 text-center text-xs text-slate-500">
            Scoring and filtering…
          </div>
        )}

        {!!rows.length && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900/60 text-[10px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-2 font-medium">Company</th>
                  <th className="px-4 py-2 font-medium">Sector</th>
                  <th className="px-4 py-2 text-right font-medium">Mcap</th>
                  <th className="px-4 py-2 text-right font-medium">P/E</th>
                  <th className="px-4 py-2 text-right font-medium">Rev 3y</th>
                  <th className="px-4 py-2 text-right font-medium">ROE</th>
                  <th className="px-4 py-2 text-right font-medium">D/E</th>
                  <th className="px-4 py-2 text-right font-medium">6m</th>
                  <th className="px-4 py-2 text-right font-medium">Growth</th>
                  <th className="px-4 py-2 text-right font-medium">Quality</th>
                  <th className="px-4 py-2 text-right font-medium">Mom.</th>
                  <th className="px-4 py-2 text-right font-medium">Score</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr
                    key={String(row.company_id)}
                    className="border-t border-slate-800/50 transition hover:bg-slate-800/30"
                  >
                    <td className="px-4 py-2">
                      <Link
                        to={`/company/${row.company_id}`}
                        className="font-medium text-slate-200 hover:text-emerald-300"
                      >
                        {text(row, 'name')}
                      </Link>
                      <div className="text-[10px] text-slate-500">{text(row, 'nse_code')}</div>
                    </td>
                    <td className="max-w-[150px] truncate px-4 py-2 text-slate-400">
                      {text(row, 'sector') || 'Unknown'}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300 tabular">
                      {fmtCr(numeric(row, 'market_cap_cr'))}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300 tabular">
                      {fmtNum(numeric(row, 'pe'), 1)}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300 tabular">
                      {fmtNum(numeric(row, 'revenue_cagr_3y'), 1)}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300 tabular">
                      {fmtNum(numeric(row, 'roe'), 1)}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300 tabular">
                      {fmtNum(numeric(row, 'debt_to_equity'), 2)}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300 tabular">
                      {fmtNum(numeric(row, 'return_6m'), 1)}
                    </td>
                    <td className="px-4 py-2 text-right">
                      <ScorePill value={numeric(row, 'growth')} />
                    </td>
                    <td className="px-4 py-2 text-right">
                      <ScorePill value={numeric(row, 'quality')} />
                    </td>
                    <td className="px-4 py-2 text-right">
                      <ScorePill value={numeric(row, 'momentum')} />
                    </td>
                    <td className="px-4 py-2 text-right">
                      <ScorePill value={numeric(row, 'composite')} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

function NumberField({
  label,
  value,
  placeholder,
  onChange,
}: {
  label: string
  value: number | undefined
  placeholder?: string
  onChange: (value: string) => void
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[11px] text-slate-500">{label}</span>
      <input
        type="number"
        value={value ?? ''}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5 text-xs text-slate-200 outline-none placeholder:text-slate-600 focus:border-emerald-500/60"
      />
    </label>
  )
}

function RangeField({
  label,
  low,
  high,
  onChange,
}: {
  label: string
  low?: number
  high?: number
  onChange: (bound: 'min' | 'max', value: string) => void
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[11px] text-slate-500">{label}</span>
      <div className="flex gap-1.5">
        <input
          type="number"
          value={low ?? ''}
          placeholder="min"
          onChange={(event) => onChange('min', event.target.value)}
          className="w-full rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5 text-xs text-slate-200 outline-none placeholder:text-slate-600 focus:border-emerald-500/60"
        />
        <input
          type="number"
          value={high ?? ''}
          placeholder="max"
          onChange={(event) => onChange('max', event.target.value)}
          className="w-full rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5 text-xs text-slate-200 outline-none placeholder:text-slate-600 focus:border-emerald-500/60"
        />
      </div>
    </label>
  )
}
