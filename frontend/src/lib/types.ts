export type Timeframe = '1m' | '5m' | '15m' | '1h' | '1d'
export type MarketFeed = 'unified' | 'sip' | 'boats' | 'iex'
export type MarketMode = 'delayed' | 'replay'

export interface BarMeta {
  feed?: string
  sources?: string[]
  session?: string
}

export type OrderSide = 'buy' | 'sell' | 'sell_short' | 'buy_to_cover'
export type OrderType = 'market' | 'limit' | 'stop'

export interface Bar extends BarMeta {
  time: number
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface BarsResponse {
  symbol: string
  timeframe: string
  feed: MarketFeed | string
  mode: MarketMode | string
  bars: Bar[]
  stats?: Record<string, unknown>
  feeds_used?: string[]
  as_of?: string
  request_start?: string
  request_end?: string
  delay_seconds?: number
  cached?: boolean
  fetched_at?: string
}

export interface Quote {
  symbol: string
  price: number
  change: number
  change_pct: number
  bid?: number
  ask?: number
  volume?: number
  day_open?: number
  day_high?: number
  day_low?: number
  session_close?: number
  session_change?: number
  session_change_pct?: number
  prev_close?: number
  feed?: string
  exchange?: string
  latest_trade_time?: string
  error?: boolean
}

export interface WatchlistItem {
  symbol: string
  name: string
  notes: string
  sort_order: number
  quote?: Quote
}

export interface Account {
  cash: number
  equity: number
  market_value: number
  unrealized_pnl: number
  buying_power: number
  total_return: number
  total_return_pct: number
  mode: string
  open_positions: number
  data_warning?: string
}

export interface Position {
  id: number
  symbol: string
  side: 'long' | 'short'
  qty: number
  avg_entry: number
  opened_at: string
  status: string
  mark_price: number
  market_value: number
  unrealized_pnl: number
  unrealized_pnl_pct: number
}

export interface Order {
  id: number
  symbol: string
  side: OrderSide
  order_type: OrderType
  qty: number
  limit_price: number | null
  stop_price: number | null
  status: string
  fill_price: number | null
  filled_at: string | null
  created_at: string
  notes: string
}

export interface Trade {
  id: number
  order_id: number
  symbol: string
  side: string
  qty: number
  price: number
  pnl: number
  executed_at: string
}

export interface JournalEntry {
  id: number
  symbol: string | null
  title: string
  body: string
  tags: string[]
  created_at: string
  updated_at: string
}

export interface EquityPoint {
  equity: number
  cash: number
  recorded_at: string
}
