import { Activity, BookOpen, FlaskConical } from 'lucide-react'
import type { Account } from '../lib/types'
import { fmtMoney, fmtPct, pnlClass } from '../lib/format'

export type AppView = 'terminal' | 'catalog'

interface Props {
  account: Account | null
  symbol: string
  view: AppView
  onViewChange: (view: AppView) => void
}

export function TopBar({ account, symbol, view, onViewChange }: Props) {
  return (
    <header className="flex h-12 shrink-0 items-center gap-4 border-b border-terminal-border bg-terminal-panel/90 px-4 backdrop-blur">
      <div className="flex items-center gap-2">
        <FlaskConical className="h-5 w-5 text-terminal-down" />
        <span className="text-sm font-semibold tracking-wide">ShortLab</span>
        <span className="rounded bg-terminal-down/15 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wider text-terminal-down">
          Paper
        </span>
      </div>

      <div className="flex rounded border border-terminal-border">
        <button
          type="button"
          onClick={() => onViewChange('terminal')}
          className={`inline-flex items-center gap-1 px-2.5 py-1 text-[11px] ${
            view === 'terminal'
              ? 'bg-terminal-accent/20 text-terminal-accent'
              : 'text-terminal-muted hover:bg-terminal-elevated'
          }`}
        >
          <Activity className="h-3 w-3" />
          Terminal
        </button>
        <button
          type="button"
          onClick={() => onViewChange('catalog')}
          className={`inline-flex items-center gap-1 px-2.5 py-1 text-[11px] ${
            view === 'catalog'
              ? 'bg-terminal-accent/20 text-terminal-accent'
              : 'text-terminal-muted hover:bg-terminal-elevated'
          }`}
        >
          <BookOpen className="h-3 w-3" />
          Incidents
        </button>
      </div>

      {view === 'terminal' && (
        <>
          <div className="h-5 w-px bg-terminal-border" />
          <div className="flex items-center gap-1.5 text-xs text-terminal-muted">
            <Activity className="h-3.5 w-3.5" />
            <span className="font-mono text-terminal-fg">{symbol}</span>
          </div>
        </>
      )}

      <div className="ml-auto flex items-center gap-6 font-mono text-xs">
        <Metric label="Equity" value={account ? fmtMoney(account.equity) : '—'} />
        <Metric label="Cash" value={account ? fmtMoney(account.cash) : '—'} />
        <Metric
          label="Buying Power"
          value={account ? fmtMoney(account.buying_power) : '—'}
        />
        <Metric
          label="Total Return"
          value={
            account
              ? `${fmtMoney(account.total_return)} (${fmtPct(account.total_return_pct)})`
              : '—'
          }
          className={account ? pnlClass(account.total_return) : undefined}
        />
        <Metric
          label="Unrealized"
          value={account ? fmtMoney(account.unrealized_pnl) : '—'}
          className={account ? pnlClass(account.unrealized_pnl) : undefined}
        />
      </div>
    </header>
  )
}

function Metric({
  label,
  value,
  className,
}: {
  label: string
  value: string
  className?: string
}) {
  return (
    <div className="flex flex-col items-end gap-0.5">
      <span className="text-[10px] uppercase tracking-wider text-terminal-muted">{label}</span>
      <span className={className ?? 'text-terminal-fg'}>{value}</span>
    </div>
  )
}
