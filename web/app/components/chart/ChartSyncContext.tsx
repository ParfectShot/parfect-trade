import {
  createContext,
  useContext,
  useRef,
  useCallback,
  useEffect,
  type ReactNode,
} from 'react'
import type {
  IChartApi,
  ISeriesApi,
  SeriesOptionsMap,
  LogicalRange,
  Time,
} from 'lightweight-charts'

type AnySeries = ISeriesApi<keyof SeriesOptionsMap>

interface ChartRegistration {
  chart: IChartApi
  series: AnySeries
}

interface ChartSyncContextValue {
  register: (id: string, reg: ChartRegistration) => () => void
}

const ChartSyncCtx = createContext<ChartSyncContextValue | null>(null)

export function ChartSyncProvider({ children }: { children: ReactNode }) {
  const chartsRef = useRef<Map<string, ChartRegistration>>(new Map())
  const isSyncingRef = useRef(false)

  const syncRange = useCallback((sourceId: string, range: LogicalRange | null) => {
    if (isSyncingRef.current || !range) return
    isSyncingRef.current = true
    for (const [id, { chart }] of chartsRef.current) {
      if (id !== sourceId) {
        chart.timeScale().setVisibleLogicalRange(range)
      }
    }
    isSyncingRef.current = false
  }, [])

  const syncCrosshair = useCallback(
    (sourceId: string, time: Time | undefined, point: { x: number; y: number } | undefined) => {
      if (isSyncingRef.current) return
      isSyncingRef.current = true
      for (const [id, { chart, series }] of chartsRef.current) {
        if (id !== sourceId) {
          if (time && point && point.x >= 0 && point.y >= 0) {
            chart.setCrosshairPosition(NaN, time, series)
          } else {
            chart.clearCrosshairPosition()
          }
        }
      }
      isSyncingRef.current = false
    },
    [],
  )

  const register = useCallback(
    (id: string, reg: ChartRegistration): (() => void) => {
      chartsRef.current.set(id, reg)

      const rangeHandler = (range: LogicalRange | null) => {
        syncRange(id, range)
      }
      reg.chart.timeScale().subscribeVisibleLogicalRangeChange(rangeHandler)

      const crosshairHandler = (param: { time?: Time; point?: { x: number; y: number } }) => {
        syncCrosshair(id, param.time, param.point)
      }
      reg.chart.subscribeCrosshairMove(crosshairHandler)

      return () => {
        reg.chart.timeScale().unsubscribeVisibleLogicalRangeChange(rangeHandler)
        reg.chart.unsubscribeCrosshairMove(crosshairHandler)
        chartsRef.current.delete(id)
      }
    },
    [syncRange, syncCrosshair],
  )

  return (
    <ChartSyncCtx.Provider value={{ register }}>
      {children}
    </ChartSyncCtx.Provider>
  )
}

/**
 * Register a chart with the sync group. Call after chart + primary series are created.
 * Automatically unregisters on unmount.
 */
export function useChartSync(
  id: string,
  chart: IChartApi | null,
  series: AnySeries | null,
) {
  const ctx = useContext(ChartSyncCtx)

  useEffect(() => {
    if (!ctx || !chart || !series) return
    return ctx.register(id, { chart, series })
  }, [ctx, id, chart, series])
}
