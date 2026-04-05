import { useRef, useEffect, useState } from 'react'
import {
  createChart,
  LineSeries,
  type IChartApi,
  type ISeriesApi,
  type Time,
  ColorType,
} from 'lightweight-charts'
import { useChartSync } from './ChartSyncContext'

interface EquityCurveProps {
  data: { date: string; value: number }[]
}

export function EquityCurve({ data }: EquityCurveProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const seriesRef = useRef<ISeriesApi<'Line'> | null>(null)
  const [chartApi, setChartApi] = useState<IChartApi | null>(null)
  const [seriesApi, setSeriesApi] = useState<ISeriesApi<'Line'> | null>(null)

  useChartSync('equity', chartApi, seriesApi)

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

    const series = chart.addSeries(LineSeries, {
      color: '#3b82f6',
      lineWidth: 2,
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
      data.map((d) => ({ time: d.date as Time, value: d.value })),
    )
    chartRef.current.timeScale().fitContent()
  }, [data])

  return (
    <div className="rounded-t-lg border border-border overflow-hidden">
      <div className="px-3 py-1.5 border-b border-border bg-surface/50">
        <span className="text-xs text-text-muted uppercase tracking-wider">
          Equity Curve
        </span>
      </div>
      <div ref={containerRef} className="h-[180px]" />
    </div>
  )
}
