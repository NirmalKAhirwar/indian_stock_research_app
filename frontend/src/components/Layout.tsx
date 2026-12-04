import { useQuery } from '@tanstack/react-query'
import {
  BookOpen,
  CircleDot,
  Filter,
  GitCompareArrows,
  LayoutDashboard,
  Search,
  TrendingUp,
} from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import { fmtCr } from '../lib/format'
import AddCompany from './AddCompany'

const navigation = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/screener', label: 'Screener', icon: Filter, end: false },
  { to: '/compare', label: 'Compare', icon: GitCompareArrows, end: false },
  { to: '/playbook', label: 'Playbook', icon: BookOpen, end: false },
]

function SearchBox() {
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()

  const { data } = useQuery({
    queryKey: ['search', query],
    queryFn: () => api.companies({ q: query, limit: 8 }),
    enabled: query.trim().length >= 1,
  })

  const go = (id: number) => {
    navigate(`/company/${id}`)
    setOpen(false)
    setQuery('')
  }

  return (
    <div className="relative w-full max-w-md">
      <Search
        size={15}
        className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500"
      />
      <input
        value={query}
        onChange={(event) => {
          setQuery(event.target.value)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => window.setTimeout(() => setOpen(false), 120)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && data?.items.length) go(data.items[0].id)
          if (event.key === 'Escape') setOpen(false)
        }}
        placeholder="Search company, symbol or BSE code…"
        className="w-full rounded-lg border border-slate-800 bg-slate-900/70 py-2 pl-9 pr-3 text-sm text-slate-200 outline-none transition placeholder:text-slate-500 focus:border-emerald-500/60 focus:bg-slate-900"
      />
      {open && query.trim() && (
        <div className="absolute left-0 right-0 top-full z-30 mt-2 overflow-hidden rounded-xl border border-slate-800 bg-[#0b1220] shadow-2xl shadow-black/40">
          {data?.items.length ? (
            data.items.map((company) => (
              <button
                key={company.id}
                type="button"
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => go(company.id)}
                className="flex w-full items-center justify-between gap-3 border-b border-slate-800/60 px-3 py-2.5 text-left transition last:border-0 hover:bg-slate-800/50"
              >
                <span className="min-w-0">
                  <span className="block truncate text-sm text-slate-100">{company.name}</span>
                  <span className="block text-[11px] text-slate-500">
                    {company.nse_code || company.bse_code || '—'} · {company.sector || 'Unknown'}
                  </span>
                </span>
                <span className="shrink-0 text-[11px] text-slate-500">
                  {fmtCr(company.market_cap_cr)}
                </span>
              </button>
            ))
          ) : (
            <div className="px-3 py-3 text-xs text-slate-500">No matches yet.</div>
          )}
        </div>
      )}
    </div>
  )
}

export default function Layout() {
  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-800/70 bg-slate-950/50 p-5 md:flex">
        <div className="flex items-center gap-2.5">
          <div className="rounded-lg bg-emerald-400/10 p-2 text-emerald-300">
            <TrendingUp size={18} />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-wide text-white">StockLab</div>
            <div className="text-[10px] uppercase tracking-[0.22em] text-slate-500">
              India
            </div>
          </div>
        </div>

        <nav className="mt-8 space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition ${
                    isActive
                      ? 'bg-emerald-400/10 text-emerald-200'
                      : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
                  }`
                }
              >
                <Icon size={16} />
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="mt-auto space-y-3 text-[11px] leading-relaxed text-slate-500">
          <p>
            Personal research tool built on public Screener.in data. Nothing here is
            investment advice.
          </p>
          <p>Requests are throttled and cached. Refresh responsibly.</p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-slate-800/70 bg-[#070b12]/85 px-4 py-3 backdrop-blur md:px-6">
          <div className="flex items-center gap-2 md:hidden">
            <div className="rounded-md bg-emerald-400/10 p-1.5 text-emerald-300">
              <TrendingUp size={15} />
            </div>
            <span className="text-xs font-semibold tracking-wide text-white">StockLab</span>
          </div>
          <SearchBox />
          <AddCompany />
          <div className="ml-auto hidden items-center gap-2 text-xs text-slate-500 lg:flex">
            <CircleDot size={12} className="text-emerald-400" />
            live database
          </div>
        </header>

        <nav className="flex gap-1 overflow-x-auto border-b border-slate-800/70 bg-slate-950/40 px-3 py-2 md:hidden">
          {navigation.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `inline-flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11px] transition ${
                    isActive
                      ? 'bg-emerald-400/10 text-emerald-200'
                      : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
                  }`
                }
              >
                <Icon size={13} />
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 md:px-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
