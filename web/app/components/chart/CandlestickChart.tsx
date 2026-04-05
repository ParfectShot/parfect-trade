import { useRef, useEffect, useState } from 'react'
import {
  createChart,
  createSeriesMarkers,
  CandlestickSeries,
  HistogramSeries,
  LineSeries,
  type IChartApi,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type SeriesMarker,
  type Time,
  ColorType,
} from 'lightweight-charts'
import type { OHLCVPoint, SignalPoint } from '~/lib/types'
import { useChartSync } from './ChartSyncContext'

interface CandlestickChartProps {
  ohlcv: OHLCVPoint[]
  signals: SignalPoint[]
  indicatorData: Record<string, { date: string; value: number }[]>
  strategy?: string
}

const INDICATOR_COLORS: Record<string, string> = {
  ema_fast: '#3b82f6',
  ema_slow: '#f59e0b',
  rsi: '#8b5cf6',
  sma: '#06b6d4',
  upper_band: '#64748b',
  lower_band: '#64748b',
}

export function CandlestickChart({
  ohlcv,
  signals,
  indicatorData,
  strategy,
}: CandlestickChartProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const [chartApi, setChartApi] = useState<IChartApi | null>(null)
  const candleSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null)
  const [candleSeriesApi, setCandleSeriesApi] = useState<ISeriesApi<'Candlestick'> | null>(null)
  const volumeSeriesRef = useRef<ISeriesApi<'Histogram'> | null>(null)
  const indicatorSeriesRefs = useRef<Map<string, ISeriesApi<'Line'>>>(new Map())
  const markersRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null)

  useChartSync('candlestick', chartApi, candleSeriesApi)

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
      crosshair: {
        vertLine: { color: '#3b82f6', width: 1, style: 2 },
        horzLine: { color: '#3b82f6', width: 1, style: 2 },
      },
      rightPriceScale: {
        borderColor: '#1e1e2e',
      },
      timeScale: {
        borderColor: '#1e1e2e',
        timeVisible: false,
      },
      autoSize: true,
    })

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: '#22c55e',
      downColor: '#ef4444',
      borderVisible: false,
      wickUpColor: '#22c55e',
      wickDownColor: '#ef4444',
    })

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: 'volume' },
      priceScaleId: 'volume',
    })
    chart.priceScale('volume').applyOptions({
      scaleMargins: { top: 0.85, bottom: 0 },
    })

    chartRef.current = chart
    candleSeriesRef.current = candleSeries
    volumeSeriesRef.current = volumeSeries
    setChartApi(chart)
    setCandleSeriesApi(candleSeries)

    return () => {
      chart.remove()
      chartRef.current = null
      candleSeriesRef.current = null
      volumeSeriesRef.current = null
      setChartApi(null)
      setCandleSeriesApi(null)
      indicatorSeriesRefs.current.clear()
    }
  }, [])

  // Update data
  useEffect(() => {
    if (!chartRef.current || !candleSeriesRef.current || !volumeSeriesRef.current) return

    const candleData = ohlcv.map((d) => ({
      time: d.date as Time,
      open: d.open,
      high: d.high,
      low: d.low,
      close: d.close,
    }))
    candleSeriesRef.current.setData(candleData)

    // Volume
    const volumeData = ohlcv.map((d) => ({
      time: d.date as Time,
      value: d.volume,
      color: d.close >= d.open ? 'rgba(34,197,94,0.3)' : 'rgba(239,68,68,0.3)',
    }))
    volumeSeriesRef.current.setData(volumeData)

    // Buy/sell markers (v5 API: createSeriesMarkers)
    if (markersRef.current) {
      markersRef.current.detach()
    }
    const markerData: SeriesMarker<Time>[] = signals.map((s) => ({
      time: s.date as Time,
      position: s.signal === 1 ? 'belowBar' as const : 'aboveBar' as const,
      color: s.signal === 1 ? '#22c55e' : '#ef4444',
      shape: s.signal === 1 ? 'arrowUp' as const : 'arrowDown' as const,
      text: s.signal === 1 ? 'B' : 'S',
    }))
    markersRef.current = createSeriesMarkers(candleSeriesRef.current, markerData)

    // Remove old indicator series
    for (const [key, series] of indicatorSeriesRefs.current) {
      chartRef.current!.removeSeries(series)
    }
    indicatorSeriesRefs.current.clear()

    // Add indicator overlays
    for (const [key, data] of Object.entries(indicatorData)) {
      if (key === 'rsi') continue // RSI rendered separately or skipped for now
      const color = INDICATOR_COLORS[key] ?? '#94a3b8'
      const lineSeries = chartRef.current!.addSeries(LineSeries, {
        color,
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: false,
      })
      lineSeries.setData(
        data.map((d) => ({ time: d.date as Time, value: d.value })),
      )
      indicatorSeriesRefs.current.set(key, lineSeries)
    }

    chartRef.current.timeScale().fitContent()
  }, [ohlcv, signals, indicatorData])

  return (
    <div className="rounded-lg border border-border overflow-hidden">
      <div ref={containerRef} className="h-[400px]" />
    </div>
  )
}
