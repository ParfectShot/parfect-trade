"""Tests for strategy signal generation."""

import numpy as np
import pandas as pd
import pytest

from parfect_trade.strategies import get_strategy
from parfect_trade.backtest import run_backtest


def make_fake_ohlcv(n: int = 200, trend: str = "up") -> pd.DataFrame:
    """Generate synthetic OHLCV data for testing."""
    dates = pd.bdate_range(start="2023-01-01", periods=n)
    np.random.seed(42)

    if trend == "up":
        close = 100 + np.cumsum(np.random.randn(n) * 0.5 + 0.1)
    elif trend == "down":
        close = 200 + np.cumsum(np.random.randn(n) * 0.5 - 0.1)
    else:
        close = 150 + np.cumsum(np.random.randn(n) * 0.5)

    close = np.maximum(close, 10)  # Floor at 10

    return pd.DataFrame(
        {
            "open": close * (1 + np.random.randn(n) * 0.005),
            "high": close * (1 + np.abs(np.random.randn(n) * 0.01)),
            "low": close * (1 - np.abs(np.random.randn(n) * 0.01)),
            "close": close,
            "volume": np.random.randint(100_000, 10_000_000, size=n),
        },
        index=dates,
    )


class TestStrategies:
    def test_ema_crossover_generates_signals(self):
        df = make_fake_ohlcv()
        strategy = get_strategy("ema_crossover")
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns
        assert set(result_df["signal"].unique()).issubset({-1, 0, 1})
        assert (result_df["signal"] != 0).sum() > 0  # At least some signals

    def test_rsi_generates_signals(self):
        df = make_fake_ohlcv()
        strategy = get_strategy("rsi")
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns
        assert "rsi" in result_df.columns

    def test_breakout_generates_signals(self):
        df = make_fake_ohlcv(trend="up")
        strategy = get_strategy("breakout")
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns

    def test_backtest_returns_metrics(self):
        df = make_fake_ohlcv()
        strategy = get_strategy("ema_crossover")
        result = run_backtest(strategy, df, "TEST")

        assert result.total_trades >= 0
        assert result.equity_curve is not None
        assert len(result.equity_curve) > 0

    def test_vwap_reversion_generates_signals(self):
        df = make_fake_ohlcv(trend="sideways")
        strategy = get_strategy("vwap_reversion", rsi_entry=50.0, volume_threshold=0.5)
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns
        assert set(result_df["signal"].unique()).issubset({-1, 0, 1})
        assert (result_df["signal"] != 0).sum() > 0  # At least some signals

    def test_vwap_reversion_indicator_columns(self):
        df = make_fake_ohlcv()
        strategy = get_strategy("vwap_reversion")
        result_df = strategy.generate_signals(df)

        assert "vwap" in result_df.columns
        assert "rsi" in result_df.columns
        assert "ema_trend" in result_df.columns

    def test_vwap_reversion_custom_params(self):
        df = make_fake_ohlcv()
        strategy = get_strategy(
            "vwap_reversion",
            vwap_period=15,
            rsi_period=10,
            rsi_entry=35.0,
            rsi_exit=70.0,
            volume_threshold=0.6,
            ema_trend_period=40,
            target_pct=0.03,
            stop_loss_pct=0.04,
            max_hold_days=10,
        )
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns
        assert set(result_df["signal"].unique()).issubset({-1, 0, 1})

    def test_vwap_reversion_backtest(self):
        df = make_fake_ohlcv()
        strategy = get_strategy("vwap_reversion")
        result = run_backtest(strategy, df, "TEST")

        assert result.total_trades >= 0
        assert result.equity_curve is not None
        assert len(result.equity_curve) > 0

    def test_multi_timeframe_trend_generates_signals(self):
        df = make_fake_ohlcv(n=300, trend="up")
        strategy = get_strategy(
            "multi_timeframe_trend",
            pullback_lookback=5,
            macd_exit_days=2,
        )
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns
        assert set(result_df["signal"].unique()).issubset({-1, 0, 1})
        assert (result_df["signal"] != 0).sum() > 0

    def test_multi_timeframe_trend_indicator_columns(self):
        df = make_fake_ohlcv(n=300)
        strategy = get_strategy("multi_timeframe_trend")
        result_df = strategy.generate_signals(df)

        assert "daily_ema" in result_df.columns
        assert "macd_histogram" in result_df.columns
        assert "atr" in result_df.columns

    def test_multi_timeframe_trend_weekly_resampling(self):
        df = make_fake_ohlcv(n=300)
        strategy = get_strategy("multi_timeframe_trend")
        result_df = strategy.generate_signals(df)

        assert "weekly_uptrend" in result_df.columns
        assert result_df["weekly_uptrend"].dtype == bool

    def test_multi_timeframe_trend_custom_params(self):
        df = make_fake_ohlcv(n=300, trend="up")
        strategy = get_strategy(
            "multi_timeframe_trend",
            weekly_ema_period=40,
            daily_ema_period=15,
            pullback_lookback=5,
            macd_fast=8,
            macd_slow=21,
            macd_signal=7,
            macd_exit_days=2,
            atr_period=10,
            atr_stop_mult=1.5,
            trailing_high_period=5,
            max_hold_days=20,
            hard_stop_pct=0.05,
        )
        result_df = strategy.generate_signals(df)

        assert "signal" in result_df.columns
        assert set(result_df["signal"].unique()).issubset({-1, 0, 1})

    def test_multi_timeframe_trend_backtest(self):
        df = make_fake_ohlcv(n=300, trend="up")
        strategy = get_strategy("multi_timeframe_trend")
        result = run_backtest(strategy, df, "TEST")

        assert result.total_trades >= 0
        assert result.equity_curve is not None
        assert len(result.equity_curve) > 0

    def test_unknown_strategy_raises(self):
        with pytest.raises(ValueError, match="Unknown strategy"):
            get_strategy("nonexistent")
