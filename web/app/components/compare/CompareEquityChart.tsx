import { useRef, useEffect } from 'react'
import {
  createChart,
  LineSeries,
  type IChartApi,
  type ISeriesApi,
  type Time,
  ColorType,
  LineStyle,
} from 'lightweight-charts'
import type { BacktestResponse } from '~/lib/types'

interface CompareEquityChartProps {
  results: BacktestResponse[]
}

const STRATEGY_COLORS = [
  '#3b82f6', // blue
  '#a855f7', // purple
  '#f97316', // orange
  '#22c55e', // green
  '#ef4444', // red
  '#06b6d4', // cyan
  '#eab308', // yellow
  '#ec4899', // pink
]

const BENCHMARK_COLOR = '#64748b'

export function CompareEquityChart({ results }: CompareEquityChartProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const seriesRefs = useRef<ISeriesApi<'Line'>[]>([])

  // Create chart once
  useEffect(() => {
    if (!containerRef.current) return

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: '#12121a' },
        textColor: '#64748b',
        fontFamily: 'JetBrains Mono, monospace',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: '#1e1e2e' },
        horzLines: { color: '#1e1e2e' },
      },
      rightPriceScale: { borderColor: '#1e1e2e' },
      timeScale: { borderColor: '#1e1e2e', timeVisible: false },
      crosshair: {
        vertLine: { color: '#3b82f6', width: 1, style: 2 },
        horzLine: { color: '#3b82f6', width: 1, style: 2 },
      },
      autoSize: true,
    })

    chartRef.current = chart

    return () => {
      chart.remove()
      chartRef.current = null
      seriesRefs.current = []
    }
  }, [])

  // Update series when results change
  useEffect(() => {
    const chart = chartRef.current
    if (!chart || results.length === 0) return

    // Remove old series
    for (const s of seriesRefs.current) {
      chart.removeSeries(s)
    }
    seriesRefs.current = []

    // Add strategy equity curves
    for (let i = 0; i < results.length; i++) {
      const r = results[i]
      const color = STRATEGY_COLORS[i % STRATEGY_COLORS.length]

      const series = chart.addSeries(LineSeries, {
        color,
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: true,
        title: r.strategy_name.replace(/_/g, ' '),
      })

      series.setData(
        r.equity_curve.map((d) => ({
          time: d.date as Time,
          value: d.value,
        })),
      )

      seriesRefs.current.push(series)
    }

    // Add Buy & Hold reference line from the first result's OHLCV data
    const first = results[0]
    if (first.ohlcv.length > 0) {
      const startPrice = first.ohlcv[0].close
      // Normalize B&H to same starting capital as equity curves
      const startingEquity = first.equity_curve[0]?.value ?? 100_000

      const bhSeries = chart.addSeries(LineSeries, {
        color: BENCHMARK_COLOR,
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: false,
        title: 'Buy & Hold',
      })

      bhSeries.setData(
        first.ohlcv.map((d) => ({
          time: d.date as Time,
          value: (d.close / startPrice) * startingEquity,
        })),
      )

      seriesRefs.current.push(bhSeries)
    }

    chart.timeScale().fitContent()
  }, [results])

  return (
    <div className="rounded-lg border border-border overflow-hidden">
      <div className="px-3 py-1.5 border-b border-border bg-surface/50 flex items-center justify-between">
        <span className="text-xs text-text-muted uppercase tracking-wider">
          Equity Curves
        </span>
        <div className="flex gap-3">
          {results.map((r, i) => (
            <span key={r.id} className="flex items-center gap-1.5 text-xs">
              <span
                className="inline-block w-3 h-0.5 rounded"
                style={{
                  backgroundColor:
                    STRATEGY_COLORS[i % STRATEGY_COLORS.length],
                }}
              />
              <span className="text-text-muted">
                {r.strategy_name.replace(/_/g, ' ')}
              </span>
            </span>
          ))}
          <span className="flex items-center gap-1.5 text-xs">
            <span
              className="inline-block w-3 h-0.5 rounded"
              style={{
                backgroundColor: BENCHMARK_COLOR,
                opacity: 0.7,
              }}
            />
            <span className="text-text-muted">Buy & Hold</span>
          </span>
        </div>
      </div>
      <div ref={containerRef} className="h-[360px]" />
    </div>
  )
}
