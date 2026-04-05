import { SymbolSearch } from '~/components/ui/SymbolSearch'
import type { CompareSearch, StrategyInfo } from '~/lib/types'

interface CompareFormProps {
  search: CompareSearch
  strategies: StrategyInfo[]
  symbols: Record<string, string[]>
  onUpdate: (updates: Partial<CompareSearch>) => void
  onRun: () => void
  isRunning: boolean
}

const PERIODS = ['1y', '2y', '3y', '5y'] as const

export function CompareForm({
  search,
  strategies,
  symbols,
  onUpdate,
  onRun,
  isRunning,
}: CompareFormProps) {
  const selectedStrategies = search.strategies
    ? search.strategies.split(',').filter(Boolean)
    : []

  function toggleStrategy(name: string) {
    const current = new Set(selectedStrategies)
    if (current.has(name)) {
      current.delete(name)
    } else {
      current.add(name)
    }
    const next = Array.from(current).join(',')
    onUpdate({ strategies: next || undefined })
  }

  const canRun = !!search.symbol && selectedStrategies.length >= 2

  return (
    <div className="space-y-3">
      <div className="flex items-end gap-3 flex-wrap">
        <div className="w-48">
          <label className="block text-[10px] uppercase tracking-wider text-text-muted mb-1">
            Symbol
          </label>
          <SymbolSearch
            value={search.symbol ?? ''}
            symbols={symbols}
            onChange={(symbol) => onUpdate({ symbol })}
          />
        </div>

        <div>
          <label className="block text-[10px] uppercase tracking-wider text-text-muted mb-1">
            Period
          </label>
          <select
            value={search.period ?? '5y'}
            onChange={(e) => onUpdate({ period: e.target.value })}
            className="h-9 rounded-md border border-border bg-surface px-3 text-sm text-text focus:outline-none focus:border-accent"
          >
            {PERIODS.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={onRun}
          disabled={!canRun || isRunning}
          className="h-9 rounded-md bg-accent px-5 text-sm font-medium text-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-accent/90 transition-colors"
        >
          {isRunning ? 'Running…' : 'Compare'}
        </button>
      </div>

      <div>
        <label className="block text-[10px] uppercase tracking-wider text-text-muted mb-2">
          Strategies (select 2+)
        </label>
        <div className="flex gap-2 flex-wrap">
          {strategies.map((s) => {
            const active = selectedStrategies.includes(s.name)
            return (
              <button
                key={s.name}
                onClick={() => toggleStrategy(s.name)}
                className={
                  'rounded-md border px-3 py-1.5 text-sm transition-colors ' +
                  (active
                    ? 'border-accent bg-accent/15 text-accent'
                    : 'border-border bg-surface text-text-muted hover:border-text-muted/50')
                }
              >
                {s.name.replace(/_/g, ' ')}
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}
