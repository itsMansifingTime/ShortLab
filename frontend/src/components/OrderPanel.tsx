import { useEffect, useState } from 'react'
import type { OrderSide, OrderType, Quote } from '../lib/types'
import { fmtCompact, fmtMoney, fmtPct, pnlClass } from '../lib/format'

interface Props {
  symbol: string
  quote: Quote | null
  onSubmit: (payload: {
    side: OrderSide
    order_type: OrderType
    qty: number
    limit_price?: number | null
    notes?: string
  }) => Promise<void>
}

const SIDE_LABEL: Record<OrderSide, string> = {
  sell_short: 'SHORT',
  buy_to_cover: 'COVER',
  buy: 'BUY',
  sell: 'SELL',
}

export function OrderPanel({ symbol, quote, onSubmit }: Props) {
  const [side, setSide] = useState<OrderSide>('sell_short')
  const [orderType, setOrderType] = useState<OrderType>('market')
  const [qty, setQty] = useState('100')
  const [limitPrice, setLimitPrice] = useState('')
  const [notes, setNotes] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    setError(null)
    setSuccess(null)
  }, [symbol])

  async function placeOrder() {
    setError(null)
    setSuccess(null)
    const q = Number(qty)
    if (!Number.isFinite(q) || q <= 0) {
      setError('Enter a valid quantity')
      return
    }
    setBusy(true)
    try {
      await onSubmit({
        side,
        order_type: orderType,
        qty: q,
        limit_price: orderType === 'limit' && limitPrice ? Number(limitPrice) : null,
        notes,
      })
      setNotes('')
      setSuccess(`Filled ${SIDE_LABEL[side]} ${q} ${symbol}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Order failed')
    } finally {
      setBusy(false)
    }
  }

  const sides: { id: OrderSide; label: string; tone: string }[] = [
    { id: 'sell_short', label: 'Short', tone: 'bg-terminal-down/20 text-terminal-down border-terminal-down/40' },
    { id: 'buy_to_cover', label: 'Cover', tone: 'bg-terminal-accent/20 text-terminal-accent border-terminal-accent/40' },
    { id: 'buy', label: 'Buy', tone: 'bg-terminal-up/20 text-terminal-up border-terminal-up/40' },
    { id: 'sell', label: 'Sell', tone: 'bg-terminal-warn/20 text-terminal-warn border-terminal-warn/40' },
  ]

  const submitTone =
    side === 'sell_short'
      ? 'bg-terminal-down hover:brightness-95'
      : side === 'buy' || side === 'buy_to_cover'
        ? 'bg-terminal-up hover:brightness-95'
        : 'bg-terminal-warn hover:brightness-95'

  return (
    <aside className="panel-surface flex w-72 shrink-0 flex-col border-l border-terminal-border">
      <div className="border-b border-terminal-border px-3 py-3">
        <div className="font-display text-[10px] font-bold uppercase tracking-[0.14em] text-terminal-muted">
          Ticker
        </div>
        <div className="mt-1 flex items-center gap-2">
          <span className="font-display text-2xl font-extrabold tracking-tight">{symbol}</span>
          {quote?.feed && (
            <span className="bg-terminal-warn/12 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.12em] text-terminal-warn">
              {quote.feed} feed
            </span>
          )}
        </div>
        <div className="mt-1 flex items-baseline gap-2">
          <span className="font-mono text-lg">
            {quote?.price ? fmtMoney(quote.price) : '—'}
          </span>
          {quote && (
            <span className={`font-mono text-sm ${pnlClass(quote.change_pct)}`}>
              {fmtMoney(quote.change)} ({fmtPct(quote.change_pct)})
            </span>
          )}
        </div>
        <p className="mt-1 text-[10px] text-terminal-muted">
          Quote uses 15m-delayed unified SIP/BOATS (Basic plan). Feed: {quote?.feed || '—'}.
        </p>
        <div className="mt-3 grid grid-cols-2 gap-2 text-[11px]">
          <Stat
            label="Session close"
            value={quote?.session_close ? fmtMoney(quote.session_close) : '—'}
          />
          <Stat label="Prev close" value={quote?.prev_close ? fmtMoney(quote.prev_close) : '—'} />
          <Stat label="Open" value={quote?.day_open ? fmtMoney(quote.day_open) : '—'} />
          <Stat label="High" value={quote?.day_high ? fmtMoney(quote.day_high) : '—'} />
          <Stat label="Low" value={quote?.day_low ? fmtMoney(quote.day_low) : '—'} />
          <Stat label="Volume" value={quote?.volume ? fmtCompact(quote.volume) : '—'} />
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          void placeOrder()
        }}
        className="flex flex-1 flex-col gap-3 overflow-y-auto p-3"
      >
        <div className="font-display text-[10px] font-bold uppercase tracking-[0.14em] text-terminal-muted">
          Paper order — choose side, then place
        </div>
        <div className="grid grid-cols-2 gap-1.5">
          {sides.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => setSide(s.id)}
              className={`border px-2 py-1.5 text-xs font-semibold ${
                side === s.id
                  ? s.tone
                  : 'border-terminal-border text-terminal-muted hover:bg-terminal-elevated'
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>

        <label className="block text-[11px] text-terminal-muted">
          Quantity
          <input
            value={qty}
            onChange={(e) => setQty(e.target.value)}
            className="mt-1 w-full border border-terminal-border bg-terminal-elevated px-2 py-1.5 font-mono text-xs outline-none focus:border-terminal-accent"
          />
        </label>

        <label className="block text-[11px] text-terminal-muted">
          Order type
          <select
            value={orderType}
            onChange={(e) => setOrderType(e.target.value as OrderType)}
            className="mt-1 w-full border border-terminal-border bg-terminal-elevated px-2 py-1.5 text-xs text-terminal-fg outline-none"
          >
            <option value="market">Market</option>
            <option value="limit">Limit</option>
          </select>
        </label>

        {orderType === 'limit' && (
          <label className="block text-[11px] text-terminal-muted">
            Limit price
            <input
              value={limitPrice}
              onChange={(e) => setLimitPrice(e.target.value)}
              className="mt-1 w-full border border-terminal-border bg-terminal-elevated px-2 py-1.5 font-mono text-xs outline-none focus:border-terminal-accent"
            />
          </label>
        )}

        <button
          type="submit"
          disabled={busy}
          className={`px-3 py-3 font-display text-sm font-bold tracking-wide text-terminal-elevated disabled:opacity-50 ${submitTone}`}
        >
          {busy
            ? 'Filling…'
            : `Place ${SIDE_LABEL[side]} · ${qty || '0'} ${symbol}`}
        </button>

        {error && (
          <div className="border border-terminal-down/35 bg-terminal-down/10 px-2 py-1.5 text-[11px] text-terminal-down">
            {error}
          </div>
        )}
        {success && (
          <div className="border border-terminal-up/35 bg-terminal-up/10 px-2 py-1.5 text-[11px] text-terminal-up">
            {success}
          </div>
        )}

        <label className="block text-[11px] text-terminal-muted">
          Notes
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={2}
            placeholder="Thesis / entry rationale"
            className="mt-1 w-full resize-none border border-terminal-border bg-terminal-elevated px-2 py-1.5 text-xs outline-none focus:border-terminal-accent"
          />
        </label>

        <p className="text-[10px] leading-relaxed text-terminal-muted">
          Simulated fills only. ShortLab never routes orders to a live broker.
        </p>
      </form>
    </aside>
  )
}

function Stat({
  label,
  value,
  className = '',
}: {
  label: string
  value: string
  className?: string
}) {
  return (
    <div className={`border border-terminal-border/70 bg-terminal-elevated px-2 py-1.5 ${className}`}>
      <div className="text-[10px] uppercase tracking-[0.1em] text-terminal-muted">{label}</div>
      <div className="font-mono text-xs">{value}</div>
    </div>
  )
}
