import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Loader2, Plus, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate } from 'react-router-dom'
import { api } from '../lib/api'

export default function AddCompany() {
  const [open, setOpen] = useState(false)
  const [ticker, setTicker] = useState('')
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: (value: string) => api.addCompany(value),
    onSuccess: (data) => {
      queryClient.invalidateQueries()
      setOpen(false)
      setTicker('')
      setError(null)
      navigate(`/company/${data.company.id}`)
    },
    onError: (err: Error) => setError(err.message),
  })

  useEffect(() => {
    if (!open) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !mutation.isPending) setOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, mutation.isPending])

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    const value = ticker.trim()
    if (!value || mutation.isPending) return
    setError(null)
    mutation.mutate(value)
  }

  return (
    <>
      <button
        type="button"
        onClick={() => {
          setOpen(true)
          setError(null)
        }}
        className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-400/10 px-2.5 py-2 text-xs font-medium text-emerald-200 transition hover:bg-emerald-400/15"
        title="Add a company by ticker"
      >
        <Plus size={14} />
        <span className="hidden sm:inline">Add company</span>
      </button>

      {open &&
        createPortal(
          <div
            className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 px-4 pt-24 backdrop-blur-sm"
            onMouseDown={(event) => {
              if (event.target === event.currentTarget && !mutation.isPending) setOpen(false)
            }}
          >
            <div className="w-full max-w-md rounded-xl border border-slate-800 bg-[#0b1220] p-5 shadow-2xl shadow-black/60">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold text-slate-100">Add company by ticker</h2>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Fetches the public Screener page and price history now, then adds it to
                    the local database.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  disabled={mutation.isPending}
                  className="rounded-md p-1 text-slate-500 transition hover:bg-slate-800 hover:text-slate-300 disabled:opacity-40"
                  aria-label="Close"
                >
                  <X size={16} />
                </button>
              </div>

              <form onSubmit={submit} className="mt-4 space-y-3">
                <input
                  autoFocus
                  value={ticker}
                  onChange={(event) => setTicker(event.target.value.toUpperCase())}
                  placeholder="e.g. TCS, INFY, HDFCBANK, 500001"
                  className="w-full rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2.5 text-sm text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-emerald-500/60 focus:bg-slate-900"
                  spellCheck={false}
                  autoComplete="off"
                />

                {error && (
                  <p className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-[11px] text-rose-200">
                    {error}
                  </p>
                )}

                <div className="flex items-center justify-between gap-3">
                  <span className="text-[10px] leading-relaxed text-slate-600">
                    Works for NSE symbols and BSE numeric codes. Requests are throttled.
                  </span>
                  <button
                    type="submit"
                    disabled={mutation.isPending || !ticker.trim()}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-400/15 px-3 py-2 text-xs font-medium text-emerald-100 transition hover:bg-emerald-400/20 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {mutation.isPending ? (
                      <>
                        <Loader2 size={13} className="animate-spin" /> Crawling…
                      </>
                    ) : (
                      <>
                        <Plus size={13} /> Add &amp; crawl
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>
          </div>,
          document.body,
        )}
    </>
  )
}
