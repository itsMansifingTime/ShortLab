import { ChevronsDownUp, ChevronsUpDown, GripHorizontal } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { EquityPoint, JournalEntry, Order, Position, Trade } from '../lib/types'
import { fmtMoney, fmtNum, pnlClass } from '../lib/format'

type Tab = 'positions' | 'orders' | 'trades' | 'journal' | 'equity'

const STORAGE_KEY = 'shortlab.bottomPanelHeight'
const COLLAPSED_H = 36
const MIN_H = 120
const DEFAULT_H = 224

function readStoredHeight(): number {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return DEFAULT_H
    const n = Number(raw)
    if (!Number.isFinite(n)) return DEFAULT_H
    return Math.min(Math.max(n, COLLAPSED_H), Math.floor(window.innerHeight * 0.75))
  } catch {
    return DEFAULT_H
  }
}

interface Props {
  positions: Position[]
  orders: Order[]
  trades: Trade[]
  journal: JournalEntry[]
  equity: EquityPoint[]
  symbol: string
  onAddJournal: (title: string, body: string) => Promise<void>
  onDeleteJournal: (id: number) => Promise<void>
}

export function BottomPanel({
  positions,
  orders,
  trades,
  journal,
  equity,
  symbol,
  onAddJournal,
  onDeleteJournal,
}: Props) {
  const [tab, setTab] = useState<Tab>('positions')
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [height, setHeight] = useState(DEFAULT_H)
  const [dragging, setDragging] = useState(false)
  const dragRef = useRef<{ startY: number; startH: number } | null>(null)
  const prevExpandedRef = useRef(DEFAULT_H)

  useEffect(() => {
    setHeight(readStoredHeight())
  }, [])

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, String(height))
    } catch {
      /* ignore */
    }
    if (height > COLLAPSED_H + 8) prevExpandedRef.current = height
  }, [height])

  const maxHeight = () => Math.floor(window.innerHeight * 0.75)

  const onPointerDown = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault()
    dragRef.current = { startY: e.clientY, startH: height }
    setDragging(true)
    e.currentTarget.setPointerCapture(e.pointerId)
  }, [height])

  const onPointerMove = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current) return
    const delta = dragRef.current.startY - e.clientY
    const next = Math.min(
      maxHeight(),
      Math.max(COLLAPSED_H, dragRef.current.startH + delta),
    )
    setHeight(next)
  }, [])

  const onPointerUp = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    dragRef.current = null
    setDragging(false)
    try {
      e.currentTarget.releasePointerCapture(e.pointerId)
    } catch {
      /* ignore */
    }
    setHeight((h) => {
      // Snap near-collapsed / near-min
      if (h < (COLLAPSED_H + MIN_H) / 2) return COLLAPSED_H
      if (h < MIN_H) return MIN_H
      return h
    })
  }, [])

  const collapsed = height <= COLLAPSED_H + 4

  const toggleCollapse = () => {
    if (collapsed) {
      setHeight(Math.max(prevExpandedRef.current, MIN_H))
    } else {
      prevExpandedRef.current = height
      setHeight(COLLAPSED_H)
    }
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: 'positions', label: `Positions (${positions.length})` },
    { id: 'orders', label: 'Orders' },
    { id: 'trades', label: 'History' },
    { id: 'journal', label: 'Journal' },
    { id: 'equity', label: 'Equity' },
  ]

  const chartData = equity.map((e) => ({
    t: new Date(e.recorded_at).toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }),
    equity: e.equity,
    cash: e.cash,
  }))

  return (
    <section
      className="panel-surface relative flex shrink-0 flex-col border-t border-terminal-border"
      style={{ height }}
    >
      <div
        role="separator"
        aria-orientation="horizontal"
        aria-label="Resize bottom panel"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
        className={`absolute inset-x-0 -top-1 z-20 flex h-3 cursor-row-resize items-center justify-center ${
          dragging ? 'bg-terminal-accent/20' : 'hover:bg-terminal-accent/10'
        }`}
      >
        <GripHorizontal className="h-3.5 w-3.5 text-terminal-muted" />
      </div>

      <div className="flex items-center gap-1 border-b border-terminal-border px-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => {
              setTab(t.id)
              if (collapsed) setHeight(Math.max(prevExpandedRef.current, MIN_H))
            }}
            className={`px-3 py-2 text-xs ${
              tab === t.id
                ? 'border-b-2 border-terminal-accent text-terminal-fg'
                : 'text-terminal-muted hover:text-terminal-fg'
            }`}
          >
            {t.label}
          </button>
        ))}
        <button
          type="button"
          onClick={toggleCollapse}
          className="ml-auto rounded p-1.5 text-terminal-muted hover:bg-terminal-elevated hover:text-terminal-fg"
          title={collapsed ? 'Expand panel' : 'Collapse panel'}
        >
          {collapsed ? (
            <ChevronsUpDown className="h-3.5 w-3.5" />
          ) : (
            <ChevronsDownUp className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      <div
        className={`min-h-0 flex-1 overflow-auto p-2 ${collapsed ? 'hidden' : ''}`}
      >
        {tab === 'positions' && (
          <Table
            headers={['Symbol', 'Side', 'Qty', 'Entry', 'Mark', 'Unrealized', 'Opened']}
            rows={positions.map((p) => [
              p.symbol,
              p.side,
              fmtNum(p.qty, 0),
              fmtMoney(p.avg_entry),
              fmtMoney(p.mark_price),
              <span key="u" className={pnlClass(p.unrealized_pnl)}>
                {fmtMoney(p.unrealized_pnl)}
              </span>,
              new Date(p.opened_at).toLocaleString(),
            ])}
            empty="No open positions"
          />
        )}

        {tab === 'orders' && (
          <Table
            headers={['Time', 'Symbol', 'Side', 'Type', 'Qty', 'Fill', 'Status', 'Notes']}
            rows={orders.map((o) => [
              new Date(o.created_at).toLocaleString(),
              o.symbol,
              o.side,
              o.order_type,
              fmtNum(o.qty, 0),
              o.fill_price != null ? fmtMoney(o.fill_price) : '—',
              o.status,
              o.notes || '—',
            ])}
            empty="No orders yet"
          />
        )}

        {tab === 'trades' && (
          <Table
            headers={['Time', 'Symbol', 'Side', 'Qty', 'Price', 'Realized P&L']}
            rows={trades.map((t) => [
              new Date(t.executed_at).toLocaleString(),
              t.symbol,
              t.side,
              fmtNum(t.qty, 0),
              fmtMoney(t.price),
              <span key="p" className={pnlClass(t.pnl)}>
                {fmtMoney(t.pnl)}
              </span>,
            ])}
            empty="No fills yet"
          />
        )}

        {tab === 'journal' && (
          <div className="grid h-full grid-cols-[280px_1fr] gap-3">
            <form
              className="flex flex-col gap-2 rounded border border-terminal-border bg-terminal-elevated p-2"
              onSubmit={(e) => {
                e.preventDefault()
                if (!title.trim() || !body.trim()) return
                void onAddJournal(title.trim(), body.trim()).then(() => {
                  setTitle('')
                  setBody('')
                })
              }}
            >
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder={`Note title (${symbol})`}
                className="rounded border border-terminal-border bg-terminal-bg px-2 py-1.5 text-xs outline-none focus:border-terminal-accent"
              />
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="Short thesis, catalyst, risk…"
                className="min-h-16 flex-1 resize-none rounded border border-terminal-border bg-terminal-bg px-2 py-1.5 text-xs outline-none focus:border-terminal-accent"
              />
              <button
                type="submit"
                className="rounded bg-terminal-accent/20 px-2 py-1.5 text-xs text-terminal-accent hover:bg-terminal-accent/30"
              >
                Save note
              </button>
            </form>
            <div className="space-y-2 overflow-y-auto">
              {journal.length === 0 && (
                <p className="text-xs text-terminal-muted">No journal entries yet.</p>
              )}
              {journal.map((j) => (
                <article
                  key={j.id}
                  className="rounded border border-terminal-border bg-terminal-elevated px-3 py-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-medium">{j.title}</h3>
                      <p className="text-[10px] text-terminal-muted">
                        {j.symbol || 'General'} · {new Date(j.updated_at).toLocaleString()}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="text-[10px] text-terminal-muted hover:text-terminal-down"
                      onClick={() => void onDeleteJournal(j.id)}
                    >
                      Delete
                    </button>
                  </div>
                  <p className="mt-1 whitespace-pre-wrap text-xs text-terminal-fg/90">{j.body}</p>
                </article>
              ))}
            </div>
          </div>
        )}

        {tab === 'equity' && (
          <div className="h-full min-h-[100px] w-full">
            {chartData.length < 2 ? (
              <p className="p-2 text-xs text-terminal-muted">
                Equity curve appears after paper trades.
              </p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="eq" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#1e5a4c" stopOpacity={0.28} />
                      <stop offset="100%" stopColor="#1e5a4c" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="t" tick={{ fill: '#66726a', fontSize: 10 }} minTickGap={40} />
                  <YAxis
                    tick={{ fill: '#66726a', fontSize: 10 }}
                    domain={['auto', 'auto']}
                    width={70}
                    tickFormatter={(v) => `$${Math.round(v / 1000)}k`}
                  />
                  <Tooltip
                    contentStyle={{
                      background: '#fbfcfb',
                      border: '1px solid #c2cbc3',
                      fontSize: 12,
                      color: '#1a241d',
                    }}
                    formatter={(value) => fmtMoney(Number(value ?? 0))}
                  />
                  <Area
                    type="monotone"
                    dataKey="equity"
                    stroke="#1e5a4c"
                    fill="url(#eq)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        )}
      </div>
    </section>
  )
}

function Table({
  headers,
  rows,
  empty,
}: {
  headers: string[]
  rows: React.ReactNode[][]
  empty: string
}) {
  if (rows.length === 0) {
    return <p className="p-2 text-xs text-terminal-muted">{empty}</p>
  }
  return (
    <table className="w-full border-collapse text-left text-xs">
      <thead className="sticky top-0 bg-terminal-panel text-[10px] uppercase tracking-wider text-terminal-muted">
        <tr>
          {headers.map((h) => (
            <th key={h} className="px-2 py-1 font-medium">
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          <tr key={i} className="border-t border-terminal-border/50 hover:bg-terminal-elevated/60">
            {row.map((cell, j) => (
              <td key={j} className="px-2 py-1.5 font-mono">
                {cell}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
