import type {
  ComparisonView,
  Hypothesis,
  Incident,
  MetricDefinition,
  MetricValue,
} from './catalogTypes'
import type {
  Account,
  BarsResponse,
  EquityPoint,
  JournalEntry,
  MarketFeed,
  MarketMode,
  Order,
  OrderSide,
  OrderType,
  Position,
  Quote,
  Timeframe,
  Trade,
  WatchlistItem,
} from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || JSON.stringify(body)
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  return res.json() as Promise<T>
}

export const api = {
  account: () => request<Account>('/api/account'),
  equityHistory: () => request<EquityPoint[]>('/api/equity-history'),
  watchlist: () => request<WatchlistItem[]>('/api/watchlist'),
  addWatchlist: (symbol: string, name = '', notes = '') =>
    request<WatchlistItem>('/api/watchlist', {
      method: 'POST',
      body: JSON.stringify({ symbol, name, notes }),
    }),
  removeWatchlist: (symbol: string) =>
    request<{ ok: boolean }>(`/api/watchlist/${symbol}`, { method: 'DELETE' }),
  bars: (opts: {
    symbol: string
    timeframe: Timeframe
    feed?: MarketFeed
    mode?: MarketMode
    start?: string
    end?: string
    refresh?: boolean
  }) => {
    const q = new URLSearchParams({
      timeframe: opts.timeframe,
      feed: opts.feed ?? 'unified',
      mode: opts.mode ?? 'delayed',
      refresh: String(opts.refresh ?? false),
    })
    if (opts.start) q.set('start', opts.start)
    if (opts.end) q.set('end', opts.end)
    return request<BarsResponse>(`/api/bars/${opts.symbol}?${q}`)
  },
  replay: (opts: {
    symbol: string
    timeframe: Timeframe
    feed?: MarketFeed
    start: string
    end: string
  }) => {
    const q = new URLSearchParams({
      timeframe: opts.timeframe,
      feed: opts.feed ?? 'unified',
      start: opts.start,
      end: opts.end,
    })
    return request<BarsResponse>(`/api/replay/${opts.symbol}?${q}`)
  },
  quote: (symbol: string) => request<Quote>(`/api/quote/${symbol}`),
  positions: () => request<Position[]>('/api/positions'),
  orders: () => request<Order[]>('/api/orders'),
  trades: () => request<Trade[]>('/api/trades'),
  placeOrder: (payload: {
    symbol: string
    side: OrderSide
    order_type?: OrderType
    qty: number
    limit_price?: number | null
    stop_price?: number | null
    notes?: string
    fill_price?: number | null
  }) =>
    request<{ order: Order; realized_pnl: number; cash: number }>('/api/orders', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  journal: () => request<JournalEntry[]>('/api/journal'),
  createJournal: (payload: { title: string; body: string; symbol?: string; tags?: string[] }) =>
    request<JournalEntry>('/api/journal', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteJournal: (id: number) =>
    request<{ ok: boolean }>(`/api/journal/${id}`, { method: 'DELETE' }),

  catalog: {
    metrics: (includeArchived = false) =>
      request<MetricDefinition[]>(
        `/api/catalog/metrics?include_archived=${includeArchived}`,
      ),
    createMetric: (body: Partial<MetricDefinition> & { key: string; name: string; value_type: string }) =>
      request<MetricDefinition>('/api/catalog/metrics', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    updateMetric: (id: number, body: Record<string, unknown>) =>
      request<MetricDefinition>(`/api/catalog/metrics/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(body),
      }),
    reorderMetrics: (ordered_ids: number[]) =>
      request<MetricDefinition[]>('/api/catalog/metrics/reorder', {
        method: 'POST',
        body: JSON.stringify({ ordered_ids }),
      }),
    incidents: () => request<Incident[]>('/api/catalog/incidents'),
    incident: (id: number) => request<Incident>(`/api/catalog/incidents/${id}`),
    createIncident: (body: Record<string, unknown>) =>
      request<Incident>('/api/catalog/incidents', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    updateIncident: (id: number, body: Record<string, unknown>) =>
      request<Incident>(`/api/catalog/incidents/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(body),
      }),
    upsertValue: (incidentId: number, metricKey: string, body: Record<string, unknown>) =>
      request<MetricValue>(`/api/catalog/incidents/${incidentId}/metrics/${metricKey}`, {
        method: 'PUT',
        body: JSON.stringify(body),
      }),
    compare: (incident_ids: number[] = [], metric_keys: string[] = []) =>
      request<{
        metrics: MetricDefinition[]
        rows: {
          incident: Incident
          values: Record<string, unknown>
          meta: Record<string, { verification_status?: string; confidence?: string }>
        }[]
      }>('/api/catalog/compare', {
        method: 'POST',
        body: JSON.stringify({ incident_ids, metric_keys }),
      }),
    views: () => request<ComparisonView[]>('/api/catalog/views'),
    saveView: (body: Record<string, unknown>, id?: number) =>
      request<ComparisonView>(id ? `/api/catalog/views/${id}` : '/api/catalog/views', {
        method: id ? 'PUT' : 'POST',
        body: JSON.stringify(body),
      }),
    hypotheses: () => request<Hypothesis[]>('/api/catalog/hypotheses'),
    saveHypothesis: (body: Record<string, unknown>, id?: number) =>
      request<Hypothesis>(
        id ? `/api/catalog/hypotheses/${id}` : '/api/catalog/hypotheses',
        { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) },
      ),
    evaluateHypothesis: (id: number) =>
      request<Hypothesis>(`/api/catalog/hypotheses/${id}/evaluate`, { method: 'POST' }),
    exportUrl: (format: 'json' | 'csv', incidentIds: number[], metricKeys: string[]) =>
      `/api/catalog/export?format=${format}&incident_ids=${incidentIds.join(',')}&metric_keys=${metricKeys.join(',')}`,
  },
}
