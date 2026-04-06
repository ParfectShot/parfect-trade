// Mirrors api/schemas.py exactly — this is the frontend/backend contract.

// --- Requests ---

export interface BacktestRequest {
  symbol: string
  strategy: string
  period: string
  initial_capital: number
  apply_tax: boolean
  params: Record<string, number>
}

export interface CompareRequest {
  symbol: string
  strategies: string[]
  period: string
  initial_capital: number
}

// --- Responses ---

export interface TradeResponse {
  entry_date: string
  exit_date: string | null
  entry_price: number
  exit_price: number | null
  pnl: number
  pnl_pct: number
  holding_days: number
}

export interface OHLCVPoint {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface SignalPoint {
  date: string
  signal: number // 1=buy, -1=sell
  price: number
}

export interface BacktestResponse {
  id: string
  strategy_name: string
  symbol: string
  // Metrics
  total_return_pct: number
  cagr_pct: number
  sharpe_ratio: number
  max_drawdown_pct: number
  win_rate: number
  profit_factor: number
  total_trades: number
  avg_holding_days: number
  benchmark_return_pct: number
  // Chart data
  ohlcv: OHLCVPoint[]
  equity_curve: { date: string; value: number }[]
  signals: SignalPoint[]
  indicator_data: Record<string, { date: string; value: number }[]>
  trades: TradeResponse[]
}

export interface ParamInfo {
  name: string
  type: 'int' | 'float'
  default: number
  min: number
  max: number
  step: number
}

// --- Strategy documentation (GET /api/strategies/docs) ---

export interface ParamDoc {
  name: string
  type: 'int' | 'float'
  default: number
  min: number
  max: number
  step: number
  label: string
  description: string
  impact: string
}

export interface StrategyCombination {
  name: string
  description: string
  params: Record<string, number>
}

export interface StrategyDoc {
  name: string
  description: string
  long_description: string
  params: ParamDoc[]
  combinations: StrategyCombination[]
}

export interface StrategyInfo {
  name: string
  description: string
  params: ParamInfo[]
}

export interface SymbolInfo {
  symbol: string
  group: string
}

// --- Search param types for TanStack Router ---

export interface BacktestSearch {
  symbol?: string
  strategy?: string
  period?: string
  capital?: number
  tax?: boolean
  [paramName: string]: string | number | boolean | undefined
}

export interface CompareSearch {
  symbol?: string
  strategies?: string
  period?: string
}
