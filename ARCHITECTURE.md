# parfect-trade: Full-Stack Architecture

## Overview

parfect-trade is a backtesting tool for Indian equity delivery strategies. This document describes the full-stack architecture for adding a web UI and API layer to the existing Python backtesting engine.

**Read this entire document before writing any code.**

---

## Repository Structure

Single repo, two workspaces. The existing Python backtest engine stays in `src/`. The API layer wraps it via FastAPI. The frontend is a TanStack Start app in `web/`.

```
parfect-trade/
├── src/parfect_trade/          # Existing Python backtest engine (DO NOT MODIFY)
│   ├── data/                   # Data fetching & caching (yfinance)
│   ├── strategies/             # Strategy implementations
│   ├── backtest/               # Backtesting engine
│   ├── utils/                  # Metrics, plotting
│   └── cli.py                  # CLI entry point
├── api/                        # NEW — FastAPI server
│   ├── __init__.py
│   ├── main.py                 # FastAPI app, CORS, lifespan
│   ├── routes/
│   │   ├── backtest.py         # POST /api/backtest, GET /api/backtest/:id
│   │   ├── data.py             # GET /api/symbols, POST /api/fetch
│   │   └── strategies.py       # GET /api/strategies
│   ├── schemas.py              # Pydantic request/response models
│   └── worker.py               # Background task runner for backtests
├── web/                        # NEW — TanStack Start frontend
│   ├── app/
│   │   ├── routes/
│   │   │   ├── __root.tsx      # Root layout (shell, nav)
│   │   │   ├── index.tsx       # Home → redirects to /backtest
│   │   │   ├── backtest.tsx    # Main backtest runner page
│   │   │   ├── backtest.$id.tsx # Individual backtest result
│   │   │   └── compare.tsx     # Strategy comparison view
│   │   ├── components/
│   │   │   ├── chart/
│   │   │   │   ├── CandlestickChart.tsx
│   │   │   │   ├── EquityCurve.tsx
│   │   │   │   └── DrawdownChart.tsx
│   │   │   ├── backtest/
│   │   │   │   ├── StrategyForm.tsx
│   │   │   │   ├── MetricsStrip.tsx
│   │   │   │   ├── TradeLog.tsx
│   │   │   │   └── ResultCard.tsx
│   │   │   ├── compare/
│   │   │   │   ├── CompareForm.tsx
│   │   │   │   └── CompareTable.tsx
│   │   │   └── ui/
│   │   │       ├── SymbolSearch.tsx
│   │   │       ├── ParamSlider.tsx
│   │   │       └── LoadingState.tsx
│   │   ├── lib/
│   │   │   ├── api.ts          # Typed fetch wrapper for FastAPI
│   │   │   └── types.ts        # Shared TypeScript types (mirrors schemas.py)
│   │   ├── router.tsx
│   │   └── global.css
│   ├── app.config.ts
│   ├── package.json
│   └── tsconfig.json
├── pyproject.toml              # Existing — add FastAPI deps here
├── CLAUDE.md
└── README.md
```

---

## Phase 1: FastAPI Layer (`api/`)

### Dependencies (add to pyproject.toml)

```toml
[project.optional-dependencies]
api = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.34.0",
    "pydantic>=2.10.0",
]
```

### Pydantic Schemas (`api/schemas.py`)

Define these request/response models. They are the contract between frontend and backend.

```python
# --- Requests ---

class BacktestRequest(BaseModel):
    symbol: str                          # e.g. "RELIANCE"
    strategy: str                        # e.g. "ema_crossover"
    period: str = "5y"                   # yfinance period string
    initial_capital: float = 100_000.0
    apply_tax: bool = False
    params: dict[str, float] = {}        # Strategy-specific params
    # Example params:
    # ema_crossover: {"fast": 9, "slow": 21}
    # rsi: {"period": 14, "oversold": 30, "overbought": 60}
    # breakout: {"lookback": 20, "volume_mult": 1.5, "atr_stop_mult": 2.0}

class CompareRequest(BaseModel):
    symbol: str
    strategies: list[str]                # e.g. ["ema_crossover", "rsi", "breakout"]
    period: str = "5y"
    initial_capital: float = 100_000.0

# --- Responses ---

class TradeResponse(BaseModel):
    entry_date: str                      # ISO date
    exit_date: str | None
    entry_price: float
    exit_price: float | None
    pnl: float
    pnl_pct: float
    holding_days: int

class OHLCVPoint(BaseModel):
    date: str                            # ISO date
    open: float
    high: float
    low: float
    close: float
    volume: int

class SignalPoint(BaseModel):
    date: str
    signal: int                          # 1=buy, -1=sell
    price: float

class BacktestResponse(BaseModel):
    id: str                              # UUID for this result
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
    equity_curve: list[dict]             # [{date, value}, ...]
    signals: list[SignalPoint]           # Buy/sell markers
    indicator_data: dict[str, list[dict]] # e.g. {"ema_fast": [{date, value}], "rsi": [{date, value}]}
    trades: list[TradeResponse]

class StrategyInfo(BaseModel):
    name: str
    description: str
    params: list[ParamInfo]

class ParamInfo(BaseModel):
    name: str
    type: str                            # "int" | "float"
    default: float
    min: float
    max: float
    step: float

class SymbolInfo(BaseModel):
    symbol: str
    group: str                           # e.g. "nifty50"
```

### API Routes

#### `GET /api/strategies`
Returns list of available strategies with their parameter definitions.
- Response: `list[StrategyInfo]`
- Source: Read from `STRATEGIES` dict + introspect `__init__` params

#### `GET /api/symbols`
Returns available symbols grouped by universe.
- Response: `dict[str, list[str]]`
- Source: Read from `data/universe.json` or `DEFAULT_UNIVERSE`

#### `POST /api/fetch`
Triggers data download for a symbol. Returns row count and date range.
- Body: `{"symbol": "RELIANCE", "period": "5y", "force": false}`
- Response: `{"symbol": "RELIANCE", "rows": 1240, "start": "2021-04-05", "end": "2026-04-04"}`

#### `POST /api/backtest`
Runs a backtest. This is the core endpoint.
- Body: `BacktestRequest`
- Response: `BacktestResponse`
- Implementation:
  1. Fetch OHLCV data (uses cache if available)
  2. Instantiate strategy with `params` dict unpacked as kwargs
  3. Run `run_backtest()` from existing engine
  4. Extract OHLCV, signals, indicator columns, equity curve from result
  5. Generate a UUID `id` for this result
  6. Return full `BacktestResponse`

#### `POST /api/compare`
Runs multiple strategies on same symbol. Returns list of results.
- Body: `CompareRequest`
- Response: `list[BacktestResponse]`

### Strategy Param Definitions

Hardcode these in the API layer since the engine doesn't expose param metadata:

```python
STRATEGY_PARAMS = {
    "ema_crossover": [
        {"name": "fast", "type": "int", "default": 9, "min": 3, "max": 50, "step": 1},
        {"name": "slow", "type": "int", "default": 21, "min": 10, "max": 200, "step": 1},
    ],
    "rsi": [
        {"name": "period", "type": "int", "default": 14, "min": 5, "max": 30, "step": 1},
        {"name": "oversold", "type": "float", "default": 30, "min": 10, "max": 40, "step": 5},
        {"name": "overbought", "type": "float", "default": 60, "min": 50, "max": 80, "step": 5},
    ],
    "breakout": [
        {"name": "lookback", "type": "int", "default": 20, "min": 5, "max": 60, "step": 5},
        {"name": "volume_mult", "type": "float", "default": 1.5, "min": 1.0, "max": 3.0, "step": 0.25},
        {"name": "atr_stop_mult", "type": "float", "default": 2.0, "min": 1.0, "max": 4.0, "step": 0.5},
    ],
}
```

### CORS

Allow `http://localhost:3000` in development. Configurable via env var `FRONTEND_URL`.

### Running

```bash
uv run uvicorn api.main:app --reload --port 8000
```

---

## Phase 2: TanStack Start Frontend (`web/`)

### Setup

```bash
cd web
npx @tanstack/cli@latest create   # or manual setup
```

### Dependencies

```json
{
  "dependencies": {
    "@tanstack/react-router": "latest",
    "@tanstack/react-query": "latest",
    "@tanstack/react-table": "latest",
    "@tanstack/react-start": "latest",
    "lightweight-charts": "^5",
    "tailwindcss": "^4",
    "clsx": "^2"
  },
  "devDependencies": {
    "typescript": "^5.7"
  }
}
```

### Design System

- **Theme:** Dark only. Background `#0a0a0f`, surface `#12121a`, border `#1e1e2e`.
- **Accent:** Green `#22c55e` for profit/buy, Red `#ef4444` for loss/sell, Blue `#3b82f6` for neutral/active.
- **Font:** `JetBrains Mono` for numbers/metrics, system sans for UI text.
- **Charts:** Dark background matching app theme. Use Lightweight Charts dark theme preset.
- **No light mode.** This is a trading tool.

### TypeScript Types (`web/app/lib/types.ts`)

Mirror the Pydantic schemas from `api/schemas.py` exactly. These are the shared contract.

```typescript
export interface BacktestRequest {
  symbol: string
  strategy: string
  period: string
  initial_capital: number
  apply_tax: boolean
  params: Record<string, number>
}

export interface BacktestResponse {
  id: string
  strategy_name: string
  symbol: string
  total_return_pct: number
  cagr_pct: number
  sharpe_ratio: number
  max_drawdown_pct: number
  win_rate: number
  profit_factor: number
  total_trades: number
  avg_holding_days: number
  benchmark_return_pct: number
  ohlcv: OHLCVPoint[]
  equity_curve: { date: string; value: number }[]
  signals: SignalPoint[]
  indicator_data: Record<string, { date: string; value: number }[]>
  trades: TradeResponse[]
}

export interface StrategyInfo {
  name: string
  description: string
  params: ParamInfo[]
}

export interface ParamInfo {
  name: string
  type: 'int' | 'float'
  default: number
  min: number
  max: number
  step: number
}

// ... rest mirror the Pydantic schemas
```

### API Client (`web/app/lib/api.ts`)

Typed fetch wrapper. Base URL from env: `VITE_API_URL` (default `http://localhost:8000`).

```typescript
const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export async function runBacktest(req: BacktestRequest): Promise<BacktestResponse> {
  const res = await fetch(`${API_BASE}/api/backtest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

// Similar for getStrategies(), getSymbols(), runCompare()
```

### Routes & Views

#### Route: `/backtest` (main page)

**URL search params (type-safe via TanStack Router):**

```typescript
// Validated search params
type BacktestSearch = {
  symbol?: string
  strategy?: string
  period?: string
  capital?: number
  tax?: boolean
  // Strategy params are flattened: fast?: number, slow?: number, etc.
  [paramName: string]: string | number | boolean | undefined
}
```

When search params are present AND complete (symbol + strategy), auto-run the backtest via a TanStack Query `queryFn` keyed on the full search params. This means:
- Changing any param in the URL re-runs the backtest
- Results are cached by TanStack Query
- URLs are shareable/bookmarkable

**Layout (top to bottom):**

```
┌─────────────────────────────────────────────────────┐
│  [Symbol Search]  [Strategy ▼]  [Period ▼]  [▶ Run] │  ← StrategyForm
├─────────────────────────────────────────────────────┤
│  fast: ◄━━━●━━━► 9    slow: ◄━━━●━━━► 21           │  ← ParamSliders (dynamic per strategy)
├──────┬──────┬──────┬──────┬──────┬──────┬───────────┤
│ CAGR │Sharpe│Max DD│Win % │ PF   │Trades│ vs B&H    │  ← MetricsStrip
│+12.4%│ 1.23 │-8.2% │56.3% │ 1.84 │  47  │ +8.1%    │
├─────────────────────────────────────────────────────┤
│                                                     │
│         Candlestick Chart + Buy/Sell Markers         │  ← CandlestickChart
│         + EMA/RSI overlays (toggleable)              │
│                                                     │
├─────────────────────────────────────────────────────┤
│         Equity Curve                                │  ← EquityCurve
│         ─────────── Drawdown ───────────            │  ← DrawdownChart (below, shared x-axis)
├─────────────────────────────────────────────────────┤
│  Entry     Exit       Buy @    Sell @   P&L%   Days │  ← TradeLog (TanStack Table)
│  2024-01-15 2024-02-03 ₹2,450  ₹2,612  +6.6%  19d │
│  2024-03-08 2024-03-22 ₹2,580  ₹2,490  -3.5%  14d │
│  ...                                                │
└─────────────────────────────────────────────────────┘
```

#### Route: `/compare`

**URL search params:**

```typescript
type CompareSearch = {
  symbol: string
  strategies: string  // comma-separated: "ema_crossover,rsi,breakout"
  period?: string
}
```

**Layout:**

```
┌─────────────────────────────────────────────────────┐
│  [Symbol Search]  [☑ EMA] [☑ RSI] [☑ Breakout]     │  ← CompareForm
├─────────────────────────────────────────────────────┤
│                                                     │
│    Overlaid Equity Curves (color-coded per strategy) │
│    ── EMA (blue)  ── RSI (purple)  ── Breakout (orange)
│    ── Buy & Hold (gray dashed)                      │
│                                                     │
├─────────────────────────────────────────────────────┤
│ Strategy     │ Return │ CAGR  │ Sharpe │ MaxDD │ PF │  ← CompareTable
│ ema_crossover│ +24.5% │+12.4% │  1.23  │ -8.2% │1.84│
│ rsi          │ +18.2% │ +9.1% │  0.98  │-11.4% │1.52│
│ breakout     │ +31.0% │+15.2% │  1.45  │ -9.8% │2.10│
│ buy_and_hold │ +16.3% │ +8.1% │  0.72  │-15.6% │ -  │
└─────────────────────────────────────────────────────┘
```

### Component Specifications

#### `SymbolSearch`
- Combobox with autocomplete against `/api/symbols` response
- Debounced input (300ms)
- Shows symbol grouped by universe (Nifty 50, Watchlist)
- On select → updates URL search param `symbol`

#### `StrategyForm`
- Strategy dropdown populated from `/api/strategies`
- On strategy change → render dynamic param sliders from `StrategyInfo.params`
- Period dropdown: 1y, 2y, 3y, 5y
- Capital input: default ₹1,00,000
- Tax toggle checkbox
- Run button → navigates with updated search params (triggers query)

#### `ParamSlider`
- Renders from `ParamInfo` definition
- Shows current value next to slider
- `min`, `max`, `step` from API
- On change → updates URL search param

#### `MetricsStrip`
- Horizontal row of metric cards
- Each card: label + value
- Color coding: green if positive, red if negative (for return, CAGR)
- Sharpe: green > 1, yellow 0.5-1, red < 0.5
- "vs B&H" card shows alpha (strategy return minus benchmark)

#### `CandlestickChart`
- Uses `lightweight-charts` `createChart()` with `CandlestickSeries`
- Data from `BacktestResponse.ohlcv`
- Buy signals: green upward triangle markers
- Sell signals: red downward triangle markers
- Source: `BacktestResponse.signals`
- Indicator overlays (toggleable via checkboxes above chart):
  - EMA lines from `indicator_data.ema_fast`, `indicator_data.ema_slow`
  - RSI as a separate pane below (if rsi strategy)
- Volume as histogram at bottom of chart
- Responsive: fills container width, fixed height ~400px
- Time range synced with equity curve via `timeScale().subscribeVisibleTimeRangeChange()`

#### `EquityCurve`
- `lightweight-charts` `LineSeries`
- Data from `BacktestResponse.equity_curve`
- Single line, accent blue color
- Area fill below line with low opacity

#### `DrawdownChart`
- Computed client-side from equity curve data
- `AreaSeries` in red, inverted (shows depth of drawdowns)
- Shared time axis with equity curve (sync scroll/zoom)
- Height ~120px

#### `TradeLog`
- TanStack Table with columns: Entry Date, Exit Date, Buy Price, Sell Price, P&L%, Holding Days
- Sortable by any column
- P&L% cell: green text if positive, red if negative
- Pagination: 20 rows per page
- Sticky header

### Data Flow

```
User adjusts params in StrategyForm
  → URL search params update (TanStack Router navigate)
  → Route loader OR TanStack Query picks up new key
  → POST /api/backtest with params
  → FastAPI calls existing backtest engine
  → BacktestResponse returned
  → Components re-render with new data
  → Charts update via lightweight-charts API (.setData())
```

### Query Keys

```typescript
// Backtest result — cached by full param set
['backtest', { symbol, strategy, period, capital, tax, ...params }]

// Static data — cached indefinitely
['strategies']
['symbols']
```

### Error States

- **No data for symbol:** Show message with "Fetch Data" button that calls `POST /api/fetch`
- **Backtest running:** Skeleton loaders on metrics strip + spinner overlay on chart area
- **API unreachable:** Banner at top: "Backend not running. Start with: uv run uvicorn api.main:app --reload"
- **Invalid params:** Disable Run button + show inline validation (e.g., fast EMA must be < slow EMA)

---

## Phase 3: Development Workflow

### Running locally

Terminal 1 (API):
```bash
uv run uvicorn api.main:app --reload --port 8000
```

Terminal 2 (Frontend):
```bash
cd web && npm run dev    # Runs on port 3000
```

### Implementation Order

Build and verify each step before moving to the next:

1. **`api/schemas.py`** — All Pydantic models
2. **`api/routes/strategies.py`** — `GET /api/strategies` with param definitions
3. **`api/routes/data.py`** — `GET /api/symbols` and `POST /api/fetch`
4. **`api/routes/backtest.py`** — `POST /api/backtest` (core endpoint)
5. **`api/routes/backtest.py`** — `POST /api/compare`
6. **`api/main.py`** — FastAPI app with CORS, mount routes
7. **Verify API:** Use `curl` or httpie to test all endpoints manually
8. **`web/` scaffold** — TanStack Start init, tailwind, router setup
9. **`web/app/lib/`** — Types + API client
10. **`/backtest` route** — StrategyForm + MetricsStrip (no charts yet)
11. **CandlestickChart** — Lightweight Charts integration with OHLCV + signals
12. **EquityCurve + DrawdownChart**
13. **TradeLog** — TanStack Table
14. **`/compare` route** — Full comparison view
15. **Polish** — Loading states, error handling, responsive

### Key Implementation Notes

- **Lightweight Charts v5:** Use `createChart()` not the React wrapper. Manage chart lifecycle via `useRef` + `useEffect`. Call `chart.remove()` on cleanup. Call `series.setData()` on data change, not `chart.remove()` + recreate.
- **TanStack Router search params:** Use `validateSearch` on route definitions. This is the primary state management — no Zustand needed.
- **No `<form>` elements:** Use onChange handlers on inputs that update search params directly.
- **Numbers display:** Use `Intl.NumberFormat('en-IN')` for INR formatting (₹1,00,000 not ₹100,000).
- **Chart time sync:** Create a shared `timeScale` ref and sync visible range between candlestick, equity, and drawdown charts.
