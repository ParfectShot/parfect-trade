"""Pydantic request/response models for the parfect-trade API."""

from pydantic import BaseModel

# --- Requests ---


class BacktestRequest(BaseModel):
    symbol: str
    strategy: str
    period: str = "5y"
    initial_capital: float = 100_000.0
    apply_tax: bool = False
    params: dict[str, float] = {}


class CompareRequest(BaseModel):
    symbol: str
    strategies: list[str]
    period: str = "5y"
    initial_capital: float = 100_000.0


class FetchRequest(BaseModel):
    symbol: str
    period: str = "5y"
    force: bool = False


# --- Responses ---


class TradeResponse(BaseModel):
    entry_date: str
    exit_date: str | None
    entry_price: float
    exit_price: float | None
    pnl: float
    pnl_pct: float
    holding_days: int


class OHLCVPoint(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int


class SignalPoint(BaseModel):
    date: str
    signal: int
    price: float


class BacktestResponse(BaseModel):
    id: str
    strategy_name: str
    symbol: str
    # Metrics
    total_return_pct: float
    cagr_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    win_rate: float
    profit_factor: float
    total_trades: int
    avg_holding_days: float
    benchmark_return_pct: float
    # Chart data
    ohlcv: list[OHLCVPoint]
    equity_curve: list[dict]
    signals: list[SignalPoint]
    indicator_data: dict[str, list[dict]]
    trades: list[TradeResponse]


class ParamInfo(BaseModel):
    name: str
    type: str
    default: float
    min: float
    max: float
    step: float


class StrategyInfo(BaseModel):
    name: str
    description: str
    params: list[ParamInfo]


class ParamDoc(BaseModel):
    name: str
    type: str  # "int" or "float"
    default: float
    min: float
    max: float
    step: float
    label: str  # Human-readable, e.g. "Fast EMA Period"
    description: str  # What it controls and why it matters
    impact: str  # How changing it affects behavior


class StrategyCombination(BaseModel):
    name: str  # e.g. "Conservative"
    description: str  # Tradeoff explanation
    params: dict[str, float]  # Exact param values


class StrategyDoc(BaseModel):
    name: str
    description: str  # Short description (same as existing)
    long_description: str  # Extended strategy logic explanation
    params: list[ParamDoc]
    combinations: list[StrategyCombination]


class SymbolInfo(BaseModel):
    symbol: str
    group: str


class FetchResponse(BaseModel):
    symbol: str
    rows: int
    start: str
    end: str
