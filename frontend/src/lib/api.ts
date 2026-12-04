export type ScoreSet = {
  growth: number | null
  quality: number | null
  momentum: number | null
  valuation: number | null
  risk: number | null
  composite: number | null
  as_of: string | null
  metrics: Record<string, number | boolean | string | null>
}

export type Company = {
  id: number
  name: string
  slug: string | null
  url: string | null
  sector: string | null
  industry: string | null
  bse_code: string | null
  nse_code: string | null
  market_cap_cr: number | null
  current_price: number | null
  high_52w: number | null
  low_52w: number | null
  pe: number | null
  book_value: number | null
  dividend_yield: number | null
  roce: number | null
  roe: number | null
  face_value: number | null
  last_updated: string | null
  scores?: ScoreSet | null
}

export type Statement = {
  period_label: string
  period_end: string
  sales?: number | null
  expenses?: number | null
  operating_profit?: number | null
  opm_pct?: number | null
  interest?: number | null
  depreciation?: number | null
  profit_before_tax?: number | null
  tax_pct?: number | null
  net_profit?: number | null
  eps?: number | null
  promoters?: number | null
  fiis?: number | null
  diis?: number | null
  government?: number | null
  public?: number | null
}

export type PricePoint = {
  date: string
  close: number | null
  dma50: number | null
  volume: number | null
}

export type CompanyDetail = {
  company: Company
  scores: ScoreSet | null
  annual: Statement[]
  quarterly: Statement[]
  shareholding: Statement[]
  prices: PricePoint[]
}

export type CompanyListResponse = {
  count: number
  items: Company[]
}

export type SectorResponse = {
  items: { sector: string; count: number }[]
}

export type HealthResponse = {
  status: string
  companies: number
  active_companies: number
  scored: number
  crawl: Record<string, number>
  database: string
}

export type ScreenResponse = {
  count: number
  items: Array<Record<string, number | string | null>>
}

export type AddCompanyResponse = {
  created: boolean
  company: Company
  prices: number
  rescored: boolean
}

const BASE = '/api'

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${BASE}${path}`)
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`)
  }
  return (await response.json()) as T
}

export type CompanyQuery = {
  q?: string
  sector?: string
  min_mcap?: number
  max_mcap?: number
  min_score?: number
  sort?: string
  limit?: number
  offset?: number
}

export const api = {
  health: () => get<HealthResponse>('/health'),
  sectors: () => get<SectorResponse>('/sectors'),
  companies: (query: CompanyQuery = {}) => {
    const params = new URLSearchParams()
    Object.entries(query).forEach(([key, value]) => {
      if (value !== undefined && value !== '') params.set(key, String(value))
    })
    return get<CompanyListResponse>(`/companies?${params.toString()}`)
  },
  company: (id: number) => get<CompanyDetail>(`/companies/${id}`),
  addCompany: async (ticker: string): Promise<AddCompanyResponse> => {
    const response = await fetch(`${BASE}/companies`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ticker }),
    })
    if (!response.ok) {
      let detail = `${response.status} ${response.statusText}`
      try {
        const body = (await response.json()) as { detail?: string }
        if (body?.detail) detail = body.detail
      } catch {
        // keep the status text
      }
      throw new Error(detail)
    }
    return (await response.json()) as AddCompanyResponse
  },
  runScreen: async (filters: Record<string, unknown>, limit = 50): Promise<ScreenResponse> => {
    const response = await fetch(`${BASE}/screens/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filters, limit }),
    })
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`)
    return (await response.json()) as ScreenResponse
  },
  auth: () => get<{ authenticated: boolean; message: string }>('/admin/auth'),
}
