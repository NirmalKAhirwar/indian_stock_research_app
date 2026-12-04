import type { ReactNode } from 'react'
import { scoreBg, scoreColor } from '../lib/format'

export function ScoreBar({
  label,
  value,
  hint,
}: {
  label: string
  value: number | null
  hint?: string
}) {
  const width = Math.max(0, Math.min(100, value ?? 0))
  return (
    <div>
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-xs text-slate-400">{label}</span>
        <span className={`text-xs font-semibold tabular ${scoreColor(value)}`}>
          {value == null ? '—' : value.toFixed(1)}
        </span>
      </div>
      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full rounded-full ${scoreBg(value)} transition-all`}
          style={{ width: `${width}%` }}
        />
      </div>
      {hint && <div className="mt-1 text-[10px] text-slate-500">{hint}</div>}
    </div>
  )
}

export function StatCard({
  label,
  value,
  sub,
  icon,
}: {
  label: string
  value: ReactNode
  sub?: ReactNode
  icon?: ReactNode
}) {
  return (
    <div className="rounded-xl border border-slate-800/80 bg-slate-900/40 p-4">
      <div className="flex items-center justify-between">
        <span className="text-[11px] uppercase tracking-wider text-slate-500">{label}</span>
        {icon && <span className="text-slate-500">{icon}</span>}
      </div>
      <div className="mt-2 text-xl font-semibold text-slate-100 tabular">{value}</div>
      {sub && <div className="mt-1 text-[11px] text-slate-500">{sub}</div>}
    </div>
  )
}

export function ScorePill({ value }: { value: number | null | undefined }) {
  return (
    <span
      className={`inline-flex min-w-[46px] justify-center rounded-md border border-slate-700/70 bg-slate-900 px-1.5 py-0.5 text-xs font-semibold tabular ${scoreColor(
        value,
      )}`}
    >
      {value == null ? '—' : value.toFixed(1)}
    </span>
  )
}

export function EmptyState({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/20 p-10 text-center">
      <div className="text-sm font-medium text-slate-300">{title}</div>
      <div className="mt-1 text-xs text-slate-500">{body}</div>
    </div>
  )
}
