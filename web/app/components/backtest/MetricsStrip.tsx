import type { BacktestResponse } from '~/lib/types'
import { formatPct, formatNumber, pnlColor } from '~/lib/format'
import clsx from 'clsx'

interface MetricsStripProps {
  result: BacktestResponse
}

function sharpeColor(sharpe: number): string {
  if (sharpe >= 1) return 'text-profit'
  if (sharpe >= 0.5) return 'text-yellow-400'
  return 'text-loss'
}

export function MetricsStrip({ result }: MetricsStripProps) {
  const alpha = result.total_return_pct - result.benchmark_return_pct

  const metrics = [
    { label: 'CAGR', value: formatPct(result.cagr_pct), color: pnlColor(result.cagr_pct) },
    { label: 'Sharpe', value: formatNumber(result.sharpe_ratio), color: sharpeColor(result.sharpe_ratio) },
    { label: 'Max DD', value: formatPct(result.max_drawdown_pct), color: 'text-loss' },
    { label: 'Win Rate', value: formatPct(result.win_rate), color: 'text-text' },
    { label: 'Profit Factor', value: formatNumber(result.profit_factor), color: result.profit_factor >= 1 ? 'text-profit' : 'text-loss' },
    { label: 'Trades', value: String(result.total_trades), color: 'text-text' },
    { label: 'vs B&H', value: formatPct(alpha), color: pnlColor(alpha) },
  ]

  return (
    <div className="grid grid-cols-7 gap-2">
      {metrics.map((m) => (
        <div
          key={m.label}
          className="rounded-lg border border-border bg-surface px-3 py-2.5 text-center"
        >
          <div className="text-[10px] uppercase tracking-wider text-text-muted mb-1">
            {m.label}
          </div>
          <div className={clsx('font-mono text-lg font-semibold tabular-nums', m.color)}>
            {m.value}
          </div>
        </div>
      ))}
    </div>
  )
}
