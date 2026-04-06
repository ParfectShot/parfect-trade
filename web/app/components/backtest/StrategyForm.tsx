import { useState } from 'react'
import { useQuery, queryOptions } from '@tanstack/react-query'
import type { BacktestSearch, StrategyInfo } from '~/lib/types'
import { getStrategyDocs } from '~/lib/api'
import { ParamSlider } from '~/components/ui/ParamSlider'
import { SymbolSearch } from '~/components/ui/SymbolSearch'
import { Drawer } from '~/components/ui/Drawer'
import { StrategyDocs } from '~/components/backtest/StrategyDocs'
import clsx from 'clsx'

const strategyDocsQueryOptions = queryOptions({
  queryKey: ['strategy-docs'],
  queryFn: getStrategyDocs,
  staleTime: Infinity,
})

const PERIODS = ['1y', '2y', '3y', '5y'] as const

interface StrategyFormProps {
  search: BacktestSearch
  strategies: StrategyInfo[]
  symbols: Record<string, string[]>
  onUpdate: (updates: Partial<BacktestSearch>) => void
}

export function StrategyForm({
  search,
  strategies,
  symbols,
  onUpdate,
}: StrategyFormProps) {
  const selectedStrategy = strategies.find((s) => s.name === search.strategy)
  const [docsOpen, setDocsOpen] = useState(false)
  const docsQuery = useQuery(strategyDocsQueryOptions)
  const selectedDoc = docsQuery.data?.find((d) => d.name === search.strategy)

  return (
    <div className="space-y-3">
      {/* Top row: symbol, strategy, period, capital, tax, run */}
      <div className="flex flex-wrap items-end gap-3">
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs text-text-muted mb-1">Symbol</label>
          <SymbolSearch
            value={search.symbol ?? ''}
            symbols={symbols}
            onChange={(symbol) => onUpdate({ symbol })}
          />
        </div>

        <div className="min-w-[160px]">
          <label className="block text-xs text-text-muted mb-1">
            Strategy
          </label>
          <div className="flex items-center gap-1.5">
            <select
              value={search.strategy ?? ''}
              onChange={(e) => {
                const name = e.target.value
                const strat = strategies.find((s) => s.name === name)

                // Clear ALL strategy param keys to remove stale params from previous strategy
                const clearParams: Record<string, undefined> = {}
                for (const s of strategies) {
                  for (const p of s.params) {
                    clearParams[p.name] = undefined
                  }
                }

                // Set new strategy defaults
                const paramDefaults: Record<string, number> = {}
                if (strat) {
                  for (const p of strat.params) {
                    paramDefaults[p.name] = p.default
                  }
                }
                onUpdate({ ...clearParams, strategy: name || undefined, ...paramDefaults })
              }}
              className="w-full h-9 rounded-md border border-border bg-surface px-3 text-sm text-text focus:outline-none focus:border-accent"
            >
              <option value="">Select...</option>
              {strategies.map((s) => (
                <option key={s.name} value={s.name}>
                  {s.name.replace(/_/g, ' ')}
                </option>
              ))}
            </select>
            {search.strategy && (
              <button
                onClick={() => setDocsOpen(true)}
                title="Strategy docs"
                className="flex-shrink-0 w-9 h-9 flex items-center justify-center rounded-md border border-border bg-surface text-text-muted hover:text-accent hover:border-accent/40 transition-colors"
              >
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 16 16"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <circle cx="8" cy="8" r="6.5" />
                  <path d="M6 6.5a2 2 0 0 1 3.94.5c0 1-1.44 1.5-1.44 1.5" />
                  <circle cx="8" cy="11" r="0.5" fill="currentColor" stroke="none" />
                </svg>
              </button>
            )}
          </div>
        </div>

        <div className="min-w-[100px]">
          <label className="block text-xs text-text-muted mb-1">Period</label>
          <select
            value={search.period ?? '5y'}
            onChange={(e) => onUpdate({ period: e.target.value })}
            className="w-full h-9 rounded-md border border-border bg-surface px-3 text-sm text-text focus:outline-none focus:border-accent"
          >
            {PERIODS.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <div className="min-w-[140px]">
          <label className="block text-xs text-text-muted mb-1">
            Capital (INR)
          </label>
          <input
            type="number"
            value={search.capital ?? 100000}
            onChange={(e) => onUpdate({ capital: Number(e.target.value) })}
            step={10000}
            min={10000}
            className="w-full h-9 rounded-md border border-border bg-surface px-3 text-sm font-mono text-text focus:outline-none focus:border-accent"
          />
        </div>

        <label className="flex items-center gap-2 h-9 cursor-pointer">
          <input
            type="checkbox"
            checked={search.tax ?? false}
            onChange={(e) => onUpdate({ tax: e.target.checked || undefined })}
            className="rounded border-border bg-surface accent-accent"
          />
          <span className="text-sm text-text-muted">STCG Tax</span>
        </label>

        <button
          onClick={() => onUpdate({})}
          disabled={!search.symbol || !search.strategy}
          className={clsx(
            'h-9 px-5 rounded-md text-sm font-medium transition-colors',
            search.symbol && search.strategy
              ? 'bg-accent text-white hover:bg-accent/80'
              : 'bg-border text-text-muted cursor-not-allowed',
          )}
        >
          Run
        </button>
      </div>

      {/* Param sliders */}
      {selectedStrategy && selectedStrategy.params.length > 0 && (
        <div className="flex flex-wrap gap-6 rounded-lg border border-border bg-surface/50 px-4 py-3">
          {selectedStrategy.params.map((param) => (
            <ParamSlider
              key={param.name}
              param={param}
              value={
                (search[param.name] as number | undefined) ?? param.default
              }
              onChange={(val) => onUpdate({ [param.name]: val })}
            />
          ))}
        </div>
      )}

      {/* Strategy docs drawer */}
      <Drawer
        open={docsOpen}
        onClose={() => setDocsOpen(false)}
        title={
          selectedDoc
            ? selectedDoc.name.replace(/_/g, ' ')
            : 'Strategy Documentation'
        }
      >
        {selectedDoc ? (
          <StrategyDocs
            doc={selectedDoc}
            onApplyCombination={(params) => {
              onUpdate(params)
              setDocsOpen(false)
            }}
          />
        ) : (
          <p className="text-sm text-text-muted">
            {docsQuery.isLoading
              ? 'Loading documentation...'
              : 'No documentation available for this strategy.'}
          </p>
        )}
      </Drawer>
    </div>
  )
}
