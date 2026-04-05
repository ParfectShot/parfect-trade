import { useRef, useEffect, useMemo, useState } from 'react'
import {
  createChart,
  AreaSeries,
  type IChartApi,
  type ISeriesApi,
  type Time,
  ColorType,
} from 'lightweight-charts'
import { useChartSync } from './ChartSyncContext'

interface DrawdownChartProps {
  equityCurve: { date: string; value: number }[]
}

export function DrawdownChart({ equityCurve }: DrawdownChartProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const seriesRef = useRef<ISeriesApi<'Area'> | null>(null)
  const [chartApi, setChartApi] = useState<IChartApi | null>(null)
  const [seriesApi, setSeriesApi] = useState<ISeriesApi<'Area'> | null>(null)

  useChartSync('drawdown', chartApi, seriesApi)

  const drawdownData = useMemo(() => {
    if (equityCurve.length === 0) return []
    let peak = equityCurve[0].value
    return equityCurve.map((d) => {
      if (d.value > peak) peak = d.value
      const dd = ((d.value - peak) / peak) * 100
      return { date: d.date, value: dd }
    })
  }, [equityCurve])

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

    const series = chart.addSeries(AreaSeries, {
      lineColor: '#ef4444',
      topColor: 'rgba(239, 68, 68, 0.05)',
      bottomColor: 'rgba(239, 68, 68, 0.3)',
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerVisible: true,
    })

    chartRef.current = chart
    seriesRef.current = series
    setChartApi(chart)
    setSeriesApi(series)

    return () => {
      chart.remove()
      chartRef.current = null
      seriesRef.current = null
      setChartApi(null)
      setSeriesApi(null)
    }
  }, [])

  useEffect(() => {
    if (!seriesRef.current || !chartRef.current) return

    seriesRef.current.setData(
      drawdownData.map((d) => ({ time: d.date as Time, value: d.value })),
    )
    chartRef.current.timeScale().fitContent()
  }, [drawdownData])

  return (
    <div className="rounded-b-lg border border-t-0 border-border overflow-hidden">
      <div className="px-3 py-1.5 border-b border-border bg-surface/50">
        <span className="text-xs text-text-muted uppercase tracking-wider">
          Drawdown
        </span>
      </div>
      <div ref={containerRef} className="h-[120px]" />
    </div>
  )
}
