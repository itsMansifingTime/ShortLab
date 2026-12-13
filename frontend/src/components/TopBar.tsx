import { BookOpen, ChartCandlestick } from 'lucide-react'
import type { ReactNode } from 'react'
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
    <header className="panel-surface flex h-14 shrink-0 items-center gap-5 border-b border-terminal-border px-5">
      <div className="brand-mark flex min-w-[9.5rem] flex-col leading-none">
        <span className="font-display text-[1.35rem] font-extrabold tracking-tight text-terminal-fg">
          ShortLab
        </span>
        <span className="mt-1 text-[10px] font-medium uppercase tracking-[0.14em] text-terminal-muted">
          Paper research desk
        </span>
      </div>

      <nav className="flex items-end gap-4 self-stretch pt-2">
        <ViewLink
          active={view === 'terminal'}
          onClick={() => onViewChange('terminal')}
          icon={<ChartCandlestick className="h-3.5 w-3.5" />}
          label="Desk"
        />
        <ViewLink
          active={view === 'catalog'}
          onClick={() => onViewChange('catalog')}
          icon={<BookOpen className="h-3.5 w-3.5" />}
          label="Incidents"
        />
      </nav>

      {view === 'terminal' && (
        <div className="hidden items-baseline gap-2 border-l border-terminal-border pl-4 sm:flex">
          <span className="text-[10px] uppercase tracking-[0.12em] text-terminal-muted">Focus</span>
          <span className="font-mono text-sm font-semibold tracking-wide">{symbol}</span>
        </div>
      )}

      <div className="ml-auto flex items-center gap-5 font-mono text-xs sm:gap-7">
        <Metric label="Equity" value={account ? fmtMoney(account.equity) : '—'} />
        <Metric label="Cash" value={account ? fmtMoney(account.cash) : '—'} />
        <Metric
          label="Buying Power"
          value={account ? fmtMoney(account.buying_power) : '—'}
          className="hidden md:flex"
        />
        <Metric
          label="Total Return"
          value={
            account
              ? `${fmtMoney(account.total_return)} (${fmtPct(account.total_return_pct)})`
              : '—'
          }
          valueClass={account ? pnlClass(account.total_return) : undefined}
        />
        <Metric
          label="Unrealized"
          value={account ? fmtMoney(account.unrealized_pnl) : '—'}
          valueClass={account ? pnlClass(account.unrealized_pnl) : undefined}
          className="hidden lg:flex"
        />
      </div>
    </header>
  )
}

function ViewLink({
  active,
  onClick,
  icon,
  label,
}: {
  active: boolean
  onClick: () => void
  icon: ReactNode
  label: string
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`relative inline-flex items-center gap-1.5 pb-3 text-[12px] font-semibold tracking-wide ${
        active ? 'text-terminal-accent' : 'text-terminal-muted hover:text-terminal-fg'
      }`}
    >
      {icon}
      {label}
      <span
        className={`absolute inset-x-0 bottom-0 h-[2px] origin-left bg-terminal-accent transition-transform duration-300 ${
          active ? 'scale-x-100' : 'scale-x-0'
        }`}
      />
    </button>
  )
}

function Metric({
  label,
  value,
  valueClass,
  className,
}: {
  label: string
  value: string
  valueClass?: string
  className?: string
}) {
  return (
    <div className={`flex flex-col items-end gap-0.5 ${className ?? ''}`}>
      <span className="text-[10px] font-medium uppercase tracking-[0.12em] text-terminal-muted">
        {label}
      </span>
      <span className={valueClass ?? 'text-terminal-fg'}>{value}</span>
    </div>
  )
}
