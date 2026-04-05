"""Backtesting engine — runs a strategy against historical data."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from parfect_trade.strategies import BaseStrategy


# Indian equity delivery transaction costs (approximate)
# STT: 0.1% on buy side value
# Exchange txn charges: ~0.00345%
# SEBI charges: 0.0001%
# Stamp duty: ~0.015% on buy
# GST on brokerage: 18% of brokerage (₹0 on delivery for Zerodha)
# Total round-trip estimate: ~0.1% buy + ~0.025% sell ≈ 0.125%
DEFAULT_COST_PCT = 0.00125  # 0.125% round-trip
STCG_TAX_RATE = 0.20  # 20% STCG for < 12 month holds


@dataclass
class Trade:
    symbol: str
    entry_date: pd.Timestamp
    entry_price: float
    exit_date: pd.Timestamp | None = None
    exit_price: float | None = None
    pnl: float = 0.0
    pnl_pct: float = 0.0
    holding_days: int = 0


@dataclass
class BacktestResult:
    strategy_name: str
    symbol: str
    trades: list[Trade] = field(default_factory=list)
    equity_curve: pd.Series | None = None

    # Computed metrics
    total_return_pct: float = 0.0
    cagr_pct: float = 0.0
    sharpe_ratio: float = 0.0
    max_drawdown_pct: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    total_trades: int = 0
    avg_holding_days: float = 0.0
    benchmark_return_pct: float = 0.0


def run_backtest(
    strategy: BaseStrategy,
    df: pd.DataFrame,
    symbol: str,
    initial_capital: float = 100_000.0,
    cost_pct: float = DEFAULT_COST_PCT,
    apply_tax: bool = False,
) -> BacktestResult:
    """Run a backtest for a single symbol.

    Args:
        strategy: Strategy instance with generate_signals()
        df: OHLCV DataFrame (must have date index)
        symbol: Stock symbol for labeling
        initial_capital: Starting capital in INR
        cost_pct: Round-trip transaction cost as decimal
        apply_tax: Whether to deduct STCG on profitable trades
    """
    df = strategy.generate_signals(df)
    result = BacktestResult(strategy_name=strategy.name, symbol=symbol)

    capital = initial_capital
    position = None  # Current open trade
    equity = [capital]
    trades: list[Trade] = []

    for i in range(1, len(df)):
        row = df.iloc[i]
        signal = row["signal"]
        price = row["close"]
        date = df.index[i]

        if signal == 1 and position is None:
            # Enter long
            cost = capital * cost_pct / 2  # Half cost on entry
            position = Trade(
                symbol=symbol,
                entry_date=date,
                entry_price=price,
            )
            capital -= cost

        elif signal == -1 and position is not None:
            # Exit long
            cost = capital * cost_pct / 2
            pnl = (price - position.entry_price) / position.entry_price
            gross_pnl = capital * pnl

            if apply_tax and gross_pnl > 0:
                gross_pnl *= 1 - STCG_TAX_RATE

            capital += gross_pnl - cost

            position.exit_date = date
            position.exit_price = price
            position.pnl = gross_pnl
            position.pnl_pct = pnl * 100
            position.holding_days = (date - position.entry_date).days

            trades.append(position)
            position = None

        equity.append(capital)

    # Close any open position at last price
    if position is not None:
        last_price = df.iloc[-1]["close"]
        last_date = df.index[-1]
        pnl = (last_price - position.entry_price) / position.entry_price
        gross_pnl = capital * pnl

        if apply_tax and gross_pnl > 0:
            gross_pnl *= 1 - STCG_TAX_RATE

        capital += gross_pnl
        position.exit_date = last_date
        position.exit_price = last_price
        position.pnl = gross_pnl
        position.pnl_pct = pnl * 100
        position.holding_days = (last_date - position.entry_date).days
        trades.append(position)
        equity[-1] = capital

    # Build equity curve
    equity_series = pd.Series(equity, index=df.index[: len(equity)])

    # Compute metrics
    result.trades = trades
    result.equity_curve = equity_series
    result.total_trades = len(trades)

    if trades:
        result.total_return_pct = ((capital - initial_capital) / initial_capital) * 100

        # CAGR
        years = (df.index[-1] - df.index[0]).days / 365.25
        if years > 0 and capital > 0:
            result.cagr_pct = ((capital / initial_capital) ** (1 / years) - 1) * 100

        # Sharpe (annualized, using daily returns)
        daily_returns = equity_series.pct_change().dropna()
        if len(daily_returns) > 1 and daily_returns.std() > 0:
            result.sharpe_ratio = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)

        # Max drawdown
        rolling_max = equity_series.cummax()
        drawdown = (equity_series - rolling_max) / rolling_max
        result.max_drawdown_pct = drawdown.min() * 100

        # Win rate
        winning = [t for t in trades if t.pnl > 0]
        result.win_rate = (len(winning) / len(trades)) * 100

        # Profit factor
        gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
        gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
        result.profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

        # Average holding days
        result.avg_holding_days = np.mean([t.holding_days for t in trades])

    # Benchmark: buy-and-hold
    result.benchmark_return_pct = ((df.iloc[-1]["close"] / df.iloc[0]["close"]) - 1) * 100

    return result
