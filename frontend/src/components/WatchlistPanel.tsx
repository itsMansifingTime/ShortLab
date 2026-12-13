import { Plus, Search, Trash2 } from 'lucide-react'
import { useMemo, useState } from 'react'
import type { WatchlistItem } from '../lib/types'
import { fmtMoney, fmtPct, pnlClass } from '../lib/format'

interface Props {
  items: WatchlistItem[]
  selected: string
  onSelect: (symbol: string) => void
  onAdd: (symbol: string) => Promise<void>
  onRemove: (symbol: string) => Promise<void>
}

export function WatchlistPanel({ items, selected, onSelect, onAdd, onRemove }: Props) {
  const [query, setQuery] = useState('')
  const [adding, setAdding] = useState('')
  const [busy, setBusy] = useState(false)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return items
    return items.filter(
      (i) =>
        i.symbol.toLowerCase().includes(q) ||
        i.name.toLowerCase().includes(q) ||
        i.notes.toLowerCase().includes(q),
    )
  }, [items, query])

  const screener = useMemo(() => {
    return [...items]
      .filter((i) => i.quote && !i.quote.error)
      .sort((a, b) => Math.abs(b.quote!.change_pct) - Math.abs(a.quote!.change_pct))
  }, [items])

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault()
    if (!adding.trim() || busy) return
    setBusy(true)
    try {
      await onAdd(adding.trim().toUpperCase())
      setAdding('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <aside className="panel-surface flex w-64 shrink-0 flex-col border-r border-terminal-border">
      <div className="border-b border-terminal-border px-3 py-2.5">
        <div className="mb-2 font-display text-[11px] font-bold uppercase tracking-[0.14em] text-terminal-fg">
          Watchlist
        </div>
        <div className="relative mb-2">
          <Search className="pointer-events-none absolute left-2 top-2 h-3.5 w-3.5 text-terminal-muted" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter…"
            className="w-full border border-terminal-border bg-terminal-elevated py-1.5 pl-7 pr-2 text-xs outline-none focus:border-terminal-accent"
          />
        </div>
        <form onSubmit={handleAdd} className="flex gap-1">
          <input
            value={adding}
            onChange={(e) => setAdding(e.target.value.toUpperCase())}
            placeholder="Add ticker"
            className="min-w-0 flex-1 border border-terminal-border bg-terminal-elevated px-2 py-1.5 font-mono text-xs outline-none focus:border-terminal-accent"
          />
          <button
            type="submit"
            disabled={busy}
            className="border border-terminal-accent/30 bg-terminal-accent/10 px-2 text-terminal-accent hover:bg-terminal-accent/20 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" />
          </button>
        </form>
      </div>

      <div className="flex-1 overflow-y-auto">
        {filtered.map((item) => {
          const q = item.quote
          const active = item.symbol === selected
          return (
            <div
              key={item.symbol}
              className={`group flex cursor-pointer items-start gap-2 border-b border-terminal-border/50 px-3 py-2.5 hover:bg-terminal-elevated ${
                active ? 'row-active bg-terminal-elevated' : ''
              }`}
              onClick={() => onSelect(item.symbol)}
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="font-mono text-sm font-semibold">{item.symbol}</span>
                  <span className="font-mono text-xs">
                    {q?.price ? fmtMoney(q.price) : '—'}
                  </span>
                </div>
                <div className="flex items-baseline justify-between gap-2">
                  <span className="truncate text-[11px] text-terminal-muted">{item.name}</span>
                  <span className={`font-mono text-[11px] ${pnlClass(q?.change_pct ?? 0)}`}>
                    {q ? fmtPct(q.change_pct) : ''}
                  </span>
                </div>
                {item.notes && (
                  <p className="mt-1 line-clamp-2 text-[10px] text-terminal-muted/80">{item.notes}</p>
                )}
              </div>
              <button
                type="button"
                className="mt-0.5 hidden p-1 text-terminal-muted hover:bg-terminal-down/15 hover:text-terminal-down group-hover:block"
                onClick={(e) => {
                  e.stopPropagation()
                  void onRemove(item.symbol)
                }}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          )
        })}
      </div>

      <div className="border-t border-terminal-border">
        <div className="px-3 py-2 font-display text-[10px] font-bold uppercase tracking-[0.14em] text-terminal-muted">
          Volatility screener
        </div>
        <div className="max-h-40 overflow-y-auto px-2 pb-2">
          {screener.slice(0, 8).map((item) => (
            <button
              key={`scr-${item.symbol}`}
              type="button"
              onClick={() => onSelect(item.symbol)}
              className="mb-1 flex w-full items-center justify-between px-2 py-1 text-left text-xs hover:bg-terminal-elevated"
            >
              <span className="font-mono">{item.symbol}</span>
              <span className={`font-mono ${pnlClass(item.quote!.change_pct)}`}>
                {fmtPct(item.quote!.change_pct)}
              </span>
            </button>
          ))}
          {screener.length === 0 && (
            <p className="px-2 pb-2 text-[11px] text-terminal-muted">
              Quotes load when Alpaca keys are set.
            </p>
          )}
        </div>
      </div>
    </aside>
  )
}
