import { createFileRoute } from '@tanstack/react-router'
import { useQuery, queryOptions } from '@tanstack/react-query'
import { runCompare, getStrategies, getSymbols } from '~/lib/api'
import type { CompareSearch, CompareRequest } from '~/lib/types'
import { CompareForm } from '~/components/compare/CompareForm'
import { CompareEquityChart } from '~/components/compare/CompareEquityChart'
import { CompareTable } from '~/components/compare/CompareTable'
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

function buildCompareRequest(search: CompareSearch): CompareRequest | null {
  if (!search.symbol || !search.strategies) return null
  const strategies = search.strategies.split(',').filter(Boolean)
  if (strategies.length < 2) return null
  return {
    symbol: search.symbol,
    strategies,
    period: search.period ?? '5y',
    initial_capital: 100_000,
  }
}

export const Route = createFileRoute('/compare')({
  validateSearch: (search: Record<string, unknown>): CompareSearch => ({
    symbol: search.symbol as string | undefined,
    strategies: search.strategies as string | undefined,
    period: (search.period as string) ?? '5y',
  }),
  component: ComparePage,
})

function ComparePage() {
  const search = Route.useSearch()
  const navigate = Route.useNavigate()

  const strategiesQuery = useQuery(strategiesQueryOptions)
  const symbolsQuery = useQuery(symbolsQueryOptions)

  const compareReq = buildCompareRequest(search)
  const compareQuery = useQuery({
    queryKey: ['compare', compareReq],
    queryFn: () => runCompare(compareReq!),
    enabled: compareReq !== null,
  })

  const updateSearch = (updates: Partial<CompareSearch>) => {
    navigate({ search: (prev) => ({ ...prev, ...updates }) })
  }

  const handleRun = () => {
    // Navigating with current params triggers the query via enabled check
    if (compareReq) {
      navigate({ search: (prev) => ({ ...prev }) })
    }
  }

  const results = compareQuery.data

  return (
    <div className="space-y-4 max-w-[1400px] mx-auto">
      <CompareForm
        search={search}
        strategies={strategiesQuery.data ?? []}
        symbols={symbolsQuery.data ?? {}}
        onUpdate={updateSearch}
        onRun={handleRun}
        isRunning={compareQuery.isFetching}
      />

      {compareQuery.isFetching && <LoadingState />}

      {compareQuery.error && (
        <div className="rounded-lg border border-loss/30 bg-loss/5 px-4 py-3 text-sm text-loss">
          {compareQuery.error.message}
        </div>
      )}

      {results && results.length > 0 && !compareQuery.isFetching && (
        <>
          <CompareEquityChart results={results} />
          <CompareTable results={results} />
        </>
      )}

      {!results && !compareQuery.isFetching && !compareQuery.error && (
        <div className="flex items-center justify-center h-64 text-text-muted text-sm">
          Select a symbol and at least 2 strategies to compare
        </div>
      )}
    </div>
  )
}
