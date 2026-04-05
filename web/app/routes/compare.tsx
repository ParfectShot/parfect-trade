import { createFileRoute } from '@tanstack/react-router'
import type { CompareSearch } from '~/lib/types'

export const Route = createFileRoute('/compare')({
  validateSearch: (search: Record<string, unknown>): CompareSearch => ({
    symbol: search.symbol as string | undefined,
    strategies: search.strategies as string | undefined,
    period: (search.period as string) ?? '5y',
  }),
  component: ComparePage,
})

function ComparePage() {
  return (
    <div className="flex items-center justify-center h-64 text-text-muted text-sm">
      Compare view — coming soon
    </div>
  )
}
