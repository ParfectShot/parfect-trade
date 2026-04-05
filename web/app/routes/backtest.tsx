import { createFileRoute } from '@tanstack/react-router'
import { useQuery, queryOptions } from '@tanstack/react-query'
import { runBacktest, getStrategies, getSymbols } from '~/lib/api'
import type { BacktestSearch, BacktestRequest } from '~/lib/types'
import { StrategyForm } from '~/components/backtest/StrategyForm'
import { MetricsStrip } from '~/components/backtest/MetricsStrip'
import { CandlestickChart } from '~/components/chart/CandlestickChart'
import { EquityCurve } from '~/components/chart/EquityCurve'
import { DrawdownChart } from '~/components/chart/DrawdownChart'
import { ChartSyncProvider } from '~/components/chart/ChartSyncContext'
import { TradeLog } from '~/components/backtest/TradeLog'
import { LoadingState } from '~/components/ui/LoadingState'

const strategiesQueryOptions = queryOptions({
  queryKey: ['strategies'],
  queryFn: getStrategies,
  staleTime: Infinity,
})

const symbolsQueryOptions = queryOptions({
  queryKey: ['symbols'],
  queryFn: getSymbols,
  staleTime: Infinity,
})

function buildBacktestRequest(search: BacktestSearch): BacktestRequest | null {
  if (!search.symbol || !search.strategy) return null
  const { symbol, strategy, period, capital, tax, ...rest } = search
  const params: Record<string, number> = {}
  for (const [k, v] of Object.entries(rest)) {
    if (typeof v === 'number') params[k] = v
  }
  return {
    symbol,
    strategy,
    period: period ?? '5y',
    initial_capital: capital ?? 100_000,
    apply_tax: tax ?? false,
    params,
  }
}

export const Route = createFileRoute('/backtest')({
  validateSearch: (search: Record<string, unknown>): BacktestSearch => ({
    symbol: search.symbol as string | undefined,
    strategy: search.strategy as string | undefined,
    period: (search.period as string) ?? '5y',
    capital: search.capital ? Number(search.capital) : undefined,
    tax: search.tax === 'true' || search.tax === true ? true : undefined,
  }),
  component: BacktestPage,
})

function BacktestPage() {
  const search = Route.useSearch()
  const navigate = Route.useNavigate()

  const strategiesQuery = useQuery(strategiesQueryOptions)
  const symbolsQuery = useQuery(symbolsQueryOptions)

  const backtestReq = buildBacktestRequest(search)
  const backtestQuery = useQuery({
    queryKey: ['backtest', backtestReq],
    queryFn: () => runBacktest(backtestReq!),
    enabled: backtestReq !== null,
  })

  const updateSearch = (updates: Partial<BacktestSearch>) => {
    navigate({ search: (prev) => ({ ...prev, ...updates }) })
  }

  const result = backtestQuery.data
  const selectedStrategy = strategiesQuery.data?.find(
    (s) => s.name === search.strategy,
  )

  return (
    <div className="space-y-4 max-w-[1400px] mx-auto">
      <StrategyForm
        search={search}
        strategies={strategiesQuery.data ?? []}
        symbols={symbolsQuery.data ?? {}}
        onUpdate={updateSearch}
      />

      {backtestQuery.isFetching && <LoadingState />}

      {backtestQuery.error && (
        <div className="rounded-lg border border-loss/30 bg-loss/5 px-4 py-3 text-sm text-loss">
          {backtestQuery.error.message}
        </div>
      )}

      {result && !backtestQuery.isFetching && (
        <>
          <MetricsStrip result={result} />
          <ChartSyncProvider>
            <CandlestickChart
              ohlcv={result.ohlcv}
              signals={result.signals}
              indicatorData={result.indicator_data}
              strategy={search.strategy}
            />
            <div className="grid grid-cols-1 gap-0">
              <EquityCurve data={result.equity_curve} />
              <DrawdownChart equityCurve={result.equity_curve} />
            </div>
          </ChartSyncProvider>
          <TradeLog trades={result.trades} />
        </>
      )}

      {!result && !backtestQuery.isFetching && !backtestQuery.error && (
        <div className="flex items-center justify-center h-64 text-text-muted text-sm">
          Select a symbol and strategy to run a backtest
        </div>
      )}
    </div>
  )
}
