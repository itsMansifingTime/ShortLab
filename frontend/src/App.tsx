import { RefreshCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { BottomPanel } from './components/BottomPanel'
import { CatalogWorkspace } from './components/CatalogWorkspace'
import { OrderPanel } from './components/OrderPanel'
import { PriceChart } from './components/PriceChart'
import { TopBar, type AppView } from './components/TopBar'
import { WatchlistPanel } from './components/WatchlistPanel'
import { api } from './lib/api'
import type {
  Account,
  Bar,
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
} from './lib/types'

const TIMEFRAMES: { id: Timeframe; label: string }[] = [
  { id: '1m', label: '1m' },
  { id: '5m', label: '5m' },
  { id: '15m', label: '15m' },
  { id: '1h', label: '1H' },
  { id: '1d', label: '1D' },
]

const FEEDS: { id: MarketFeed; label: string }[] = [
  { id: 'unified', label: 'Unified' },
  { id: 'sip', label: 'SIP' },
  { id: 'boats', label: 'BOATS' },
]

const FAMI_REPLAY = {
  start: '2026-12-07T00:00:00Z',
  end: '2026-12-10T00:00:00Z',
  label: 'FAMI Dec 7–9',
}

export default function App() {
  const [view, setView] = useState<AppView>('terminal')
  const [symbol, setSymbol] = useState('FAMI')
  const [timeframe, setTimeframe] = useState<Timeframe>('1m')
  const [feed, setFeed] = useState<MarketFeed>('unified')
  const [mode, setMode] = useState<MarketMode>('delayed')
  const [replayStart, setReplayStart] = useState(FAMI_REPLAY.start)
  const [replayEnd, setReplayEnd] = useState(FAMI_REPLAY.end)
  const [bars, setBars] = useState<Bar[]>([])
  const [barStats, setBarStats] = useState<string | null>(null)
  const [quote, setQuote] = useState<Quote | null>(null)
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([])
  const [account, setAccount] = useState<Account | null>(null)
  const [positions, setPositions] = useState<Position[]>([])
  const [orders, setOrders] = useState<Order[]>([])
  const [trades, setTrades] = useState<Trade[]>([])
  const [journal, setJournal] = useState<JournalEntry[]>([])
  const [equity, setEquity] = useState<EquityPoint[]>([])
  const [loadingChart, setLoadingChart] = useState(false)
  const [chartError, setChartError] = useState<string | null>(null)
  const [banner, setBanner] = useState<string | null>(null)

  const refreshPortfolio = useCallback(async () => {
    const [acct, pos, ords, trs, eq] = await Promise.all([
      api.account(),
      api.positions().catch(() => [] as Position[]),
      api.orders(),
      api.trades(),
      api.equityHistory(),
    ])
    setAccount(acct)
    setPositions(pos)
    setOrders(ords)
    setTrades(trs)
    setEquity(eq)
    if (acct.data_warning) setBanner(acct.data_warning)
  }, [])

  const refreshWatchlist = useCallback(async () => {
    setWatchlist(await api.watchlist())
  }, [])

  const refreshJournal = useCallback(async () => {
    setJournal(await api.journal())
  }, [])

  const loadChart = useCallback(
    async (refresh = false) => {
      setLoadingChart(true)
      setChartError(null)
      try {
        const barsPromise =
          mode === 'replay'
            ? api.bars({
                symbol,
                timeframe,
                feed,
                mode: 'replay',
                start: replayStart,
                end: replayEnd,
                refresh: true,
              })
            : api.bars({
                symbol,
                timeframe,
                feed,
                mode: 'delayed',
                refresh,
              })

        const [barRes, q] = await Promise.all([
          barsPromise,
          api.quote(symbol).catch(() => null),
        ])

        setBars(barRes.bars)
        if (q) setQuote(q)

        const stats = barRes.stats as
          | {
              bar_count?: number
              sip_count?: number
              boats_count?: number
              overlap_prefer_sip?: number
              boats_only?: number
              sessions?: Record<string, number>
            }
          | undefined
        if (stats) {
          const sess = stats.sessions
          setBarStats(
            `${stats.bar_count ?? barRes.bars.length} bars · SIP ${stats.sip_count ?? '—'} · BOATS ${stats.boats_count ?? '—'} · overlap→SIP ${stats.overlap_prefer_sip ?? 0} · overnight ${sess?.overnight ?? 0}`,
          )
        } else {
          setBarStats(`${barRes.bars.length} bars · ${barRes.mode} · ${barRes.feed}`)
        }

        if (!barRes.bars.length) {
          setChartError('No bars returned for this symbol/feed/window.')
        }
      } catch (err) {
        setBars([])
        setBarStats(null)
        setChartError(err instanceof Error ? err.message : 'Failed to load chart')
      } finally {
        setLoadingChart(false)
      }
    },
    [symbol, timeframe, feed, mode, replayStart, replayEnd],
  )

  useEffect(() => {
    void (async () => {
      try {
        await Promise.all([refreshPortfolio(), refreshWatchlist(), refreshJournal()])
      } catch (err) {
        setBanner(err instanceof Error ? err.message : 'Backend unreachable')
      }
    })()
  }, [refreshPortfolio, refreshWatchlist, refreshJournal])

  useEffect(() => {
    void loadChart()
  }, [loadChart])

  useEffect(() => {
    if (mode !== 'delayed') return
    const portfolioId = window.setInterval(() => {
      void refreshPortfolio()
      void api.quote(symbol).then(setQuote).catch(() => undefined)
    }, 45_000)
    const watchId = window.setInterval(() => {
      void refreshWatchlist()
    }, 90_000)
    return () => {
      window.clearInterval(portfolioId)
      window.clearInterval(watchId)
    }
  }, [symbol, mode, refreshPortfolio, refreshWatchlist])

  return (
    <div className="app-shell flex h-full flex-col">
      <TopBar account={account} symbol={symbol} view={view} onViewChange={setView} />

      {banner && (
        <div className="shrink-0 border-b border-terminal-warn/25 bg-terminal-warn/10 px-4 py-1.5 text-xs text-terminal-warn">
          {banner}
          <button type="button" className="ml-3 underline" onClick={() => setBanner(null)}>
            dismiss
          </button>
        </div>
      )}

      {view === 'catalog' ? (
        <CatalogWorkspace />
      ) : (
        <>
          <div className="flex min-h-0 flex-1">
            <WatchlistPanel
              items={watchlist}
              selected={symbol}
              onSelect={setSymbol}
              onAdd={async (sym) => {
                await api.addWatchlist(sym)
                await refreshWatchlist()
                setSymbol(sym)
              }}
              onRemove={async (sym) => {
                await api.removeWatchlist(sym)
                await refreshWatchlist()
              }}
            />

            <main className="flex min-w-0 flex-1 flex-col">
              <div className="panel-surface flex flex-wrap items-center gap-2 border-b border-terminal-border px-3 py-2">
                <span className="font-display text-sm font-bold tracking-wide">{symbol}</span>

                <ToggleGroup
                  value={mode}
                  options={[
                    { id: 'delayed', label: '15m delayed' },
                    { id: 'replay', label: 'Replay' },
                  ]}
                  onChange={(v) => setMode(v as MarketMode)}
                />

                <ToggleGroup
                  value={feed}
                  options={FEEDS}
                  onChange={(v) => setFeed(v as MarketFeed)}
                />

                <ToggleGroup
                  value={timeframe}
                  options={TIMEFRAMES}
                  onChange={(v) => setTimeframe(v as Timeframe)}
                />

                {mode === 'replay' && (
                  <div className="flex items-center gap-1 text-[11px] text-terminal-muted">
                    <button
                      type="button"
                      className="border border-terminal-border bg-terminal-elevated px-2 py-1 hover:border-terminal-accent/40"
                      onClick={() => {
                        setReplayStart(FAMI_REPLAY.start)
                        setReplayEnd(FAMI_REPLAY.end)
                        setSymbol('FAMI')
                        setTimeframe('1m')
                        setFeed('unified')
                      }}
                    >
                      {FAMI_REPLAY.label}
                    </button>
                    <input
                      type="text"
                      value={replayStart}
                      onChange={(e) => setReplayStart(e.target.value)}
                      className="w-40 border border-terminal-border bg-terminal-elevated px-1.5 py-1 font-mono text-[10px]"
                    />
                    <span>→</span>
                    <input
                      type="text"
                      value={replayEnd}
                      onChange={(e) => setReplayEnd(e.target.value)}
                      className="w-40 border border-terminal-border bg-terminal-elevated px-1.5 py-1 font-mono text-[10px]"
                    />
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => void loadChart(true)}
                  className="ml-auto inline-flex items-center gap-1 border border-terminal-border bg-terminal-elevated px-2.5 py-1 text-[11px] text-terminal-muted hover:border-terminal-accent/50 hover:text-terminal-fg"
                >
                  <RefreshCw className={`h-3 w-3 ${loadingChart ? 'animate-spin' : ''}`} />
                  Refresh
                </button>
              </div>

              {barStats && (
                <div className="border-b border-terminal-border/70 px-3 py-1 font-mono text-[10px] text-terminal-muted">
                  {mode === 'delayed' ? 'Delayed Basic SIP/BOATS · ' : 'Historical replay · '}
                  {barStats}
                </div>
              )}

              <div className="relative min-h-0 flex-1 bg-terminal-elevated/50 p-2">
                {chartError ? (
                  <div className="flex h-full items-center justify-center p-6 text-center text-sm text-terminal-muted">
                    <div>
                      <p className="mb-2 text-terminal-down">{chartError}</p>
                      <p>
                        Free plan needs end ≥15 minutes ago for SIP/BOATS. Use Delayed mode or an
                        older replay window.
                      </p>
                    </div>
                  </div>
                ) : (
                  <PriceChart bars={bars} symbol={symbol} />
                )}
              </div>
            </main>

            <OrderPanel
              symbol={symbol}
              quote={quote}
              onSubmit={async (payload: {
                side: OrderSide
                order_type: OrderType
                qty: number
                limit_price?: number | null
                notes?: string
              }) => {
                await api.placeOrder({ symbol, ...payload })
                await refreshPortfolio()
              }}
            />
          </div>

          <BottomPanel
            positions={positions}
            orders={orders}
            trades={trades}
            journal={journal}
            equity={equity}
            symbol={symbol}
            onAddJournal={async (title, body) => {
              await api.createJournal({ title, body, symbol, tags: ['short-research'] })
              await refreshJournal()
            }}
            onDeleteJournal={async (id) => {
              await api.deleteJournal(id)
              await refreshJournal()
            }}
          />
        </>
      )}
    </div>
  )
}

function ToggleGroup<T extends string>({
  value,
  options,
  onChange,
}: {
  value: T
  options: { id: T; label: string }[]
  onChange: (v: T) => void
}) {
  return (
    <div className="flex overflow-hidden border border-terminal-border bg-terminal-elevated">
      {options.map((opt) => (
        <button
          key={opt.id}
          type="button"
          onClick={() => onChange(opt.id)}
          className={`px-2.5 py-1 font-mono text-[11px] ${
            value === opt.id
              ? 'bg-terminal-accent text-terminal-elevated'
              : 'text-terminal-muted hover:bg-terminal-bg/60 hover:text-terminal-fg'
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  )
}
