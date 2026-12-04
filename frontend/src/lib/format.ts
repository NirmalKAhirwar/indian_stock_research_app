export function isNum(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

export function fmtNum(value: number | null | undefined, digits = 1): string {
  if (!isNum(value)) return '—'
  return value.toLocaleString('en-IN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}

export function fmtInt(value: number | null | undefined): string {
  if (!isNum(value)) return '—'
  return Math.round(value).toLocaleString('en-IN')
}

export function fmtCr(value: number | null | undefined): string {
  if (!isNum(value)) return '—'
  if (Math.abs(value) >= 100_000) {
    return `₹${(value / 100_000).toFixed(2)} L Cr`
  }
  return `₹${Math.round(value).toLocaleString('en-IN')} Cr`
}

export function fmtPct(value: number | null | undefined, digits = 1): string {
  if (!isNum(value)) return '—'
  return `${value.toFixed(digits)}%`
}

export function fmtPrice(value: number | null | undefined): string {
  if (!isNum(value)) return '—'
  return `₹${value.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
}

export function scoreColor(score: number | null | undefined): string {
  if (!isNum(score)) return 'text-slate-500'
  if (score >= 70) return 'text-emerald-400'
  if (score >= 55) return 'text-cyan-300'
  if (score >= 40) return 'text-amber-300'
  return 'text-rose-400'
}

export function scoreBg(score: number | null | undefined): string {
  if (!isNum(score)) return 'bg-slate-700'
  if (score >= 70) return 'bg-emerald-400'
  if (score >= 55) return 'bg-cyan-400'
  if (score >= 40) return 'bg-amber-400'
  return 'bg-rose-400'
}

export function fmtDate(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
}

export function metric(
  metrics: Record<string, number | boolean | string | null> | undefined,
  key: string,
): number | null {
  if (!metrics) return null
  const value = metrics[key]
  return typeof value === 'number' ? value : null
}
