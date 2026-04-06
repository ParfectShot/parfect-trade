import type {
  BacktestRequest,
  BacktestResponse,
  CompareRequest,
  StrategyDoc,
  StrategyInfo,
} from './types'

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `API error: ${res.status}`)
  }
  return res.json()
}

export function getStrategies(): Promise<StrategyInfo[]> {
  return apiFetch('/api/strategies')
}

export function getStrategyDocs(): Promise<StrategyDoc[]> {
  return apiFetch('/api/strategies/docs')
}

export function getSymbols(): Promise<Record<string, string[]>> {
  return apiFetch('/api/symbols')
}

export function runBacktest(req: BacktestRequest): Promise<BacktestResponse> {
  return apiFetch('/api/backtest', {
    method: 'POST',
    body: JSON.stringify(req),
  })
}

export function runCompare(req: CompareRequest): Promise<BacktestResponse[]> {
  return apiFetch('/api/compare', {
    method: 'POST',
    body: JSON.stringify(req),
  })
}

export function fetchSymbolData(
  symbol: string,
  period: string = '5y',
): Promise<{ symbol: string; rows: number; start: string; end: string }> {
  return apiFetch('/api/fetch', {
    method: 'POST',
    body: JSON.stringify({ symbol, period, force: false }),
  })
}
