# parfect-trade

Backtesting framework for Indian equity delivery strategies (NSE). Built for learning and experimentation with swing/positional trading.

## Setup

```bash
uv sync
```

## Usage

```bash
# Fetch data
uv run ptrade fetch -s RELIANCE
uv run ptrade fetch -g nifty50

# Run a backtest
uv run ptrade run ema_crossover -s RELIANCE --trades --plot
uv run ptrade run rsi -s HDFCBANK --tax
uv run ptrade run breakout -s TATAMOTORS -p 3y

# Compare all strategies on a symbol
uv run ptrade compare -s ICICIBANK

# List strategies
uv run ptrade list
```

## Strategies

| Name | Description | Best Horizon |
|------|-------------|-------------|
| `ema_crossover` | 9/21 EMA crossover | 7-15 days |
| `rsi` | RSI mean reversion (buy <30, sell >60) | 7-30 days |
| `breakout` | N-day high breakout + volume spike | 15-30 days |

## Adding Strategies

Subclass `BaseStrategy`, implement `generate_signals(df) -> df` with a `signal` column (1=buy, -1=sell, 0=hold), register in `strategies/__init__.py`.

## Costs Model

- STT + exchange + SEBI + stamp ≈ 0.125% round-trip
- STCG: 20% on profits (optional `--tax` flag)
- Benchmark: buy-and-hold on same symbol
