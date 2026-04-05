export function LoadingState() {
  return (
    <div className="space-y-4">
      {/* Metrics skeleton */}
      <div className="flex gap-3">
        {Array.from({ length: 7 }).map((_, i) => (
          <div
            key={i}
            className="flex-1 h-16 rounded-lg bg-surface animate-pulse"
          />
        ))}
      </div>
      {/* Chart skeleton */}
      <div className="h-[400px] rounded-lg bg-surface animate-pulse" />
      {/* Equity/drawdown skeleton */}
      <div className="h-[200px] rounded-lg bg-surface animate-pulse" />
    </div>
  )
}
