# parfect-trade

Backtesting framework for Indian equity delivery strategies (NSE).

## Architecture

```
src/parfect_trade/
├── data/          # Data fetching & caching (yfinance, NSE)
├── strategies/    # Strategy implementations (BaseStrategy subclasses)
├── backtest/      # Engine: runs strategies against historical data
├── utils/         # Metrics, plotting, helpers
└── cli.py         # Click CLI entry point
```

## Commands

- `uv run ptrade fetch` — Download/update OHLCV data
- `uv run ptrade run <strategy>` — Run a backtest
- `uv run ptrade compare` — Compare multiple strategies
- `uv run ruff check .` — Lint
- `uv run pytest` — Tests

## Key Decisions

- **Equity delivery only** — no F&O, no intraday
- **Daily candles** — no intraday data
- **Transaction costs**: STT (0.1% buy), SEBI charges, stamp duty ≈ 0.1% round-trip
- **STCG tax**: 20% on profits (holds < 12 months)
- **Benchmark**: Buy-and-hold Nifty 50

## Adding a Strategy

1. Create a file in `src/parfect_trade/strategies/`
2. Subclass `BaseStrategy`
3. Implement `generate_signals(df) -> df` — must add a `signal` column (1=buy, -1=sell, 0=hold)
4. Register in `strategies/__init__.py`
