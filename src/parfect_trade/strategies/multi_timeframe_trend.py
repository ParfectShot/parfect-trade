"""Multi-Timeframe Trend — weekly trend filter with daily pullback entry."""

import numpy as np
import pandas as pd

from parfect_trade.strategies import BaseStrategy


class MultiTimeframeTrend(BaseStrategy):
    """Buy on daily pullback recoveries when the weekly trend is up.

    Uses weekly EMA for trend direction, daily EMA for pullback detection,
    MACD histogram for momentum confirmation, and ATR-based trailing stop.
    """

    name = "multi_timeframe_trend"
    description = "Multi-timeframe trend with weekly filter and daily pullback entry"

    def __init__(
        self,
        weekly_ema_period: int = 50,
        daily_ema_period: int = 21,
        pullback_lookback: int = 3,
        macd_fast: int = 12,
        macd_slow: int = 26,
        macd_signal: int = 9,
        macd_exit_days: int = 3,
        atr_period: int = 14,
        atr_stop_mult: float = 2.0,
        trailing_high_period: int = 10,
        max_hold_days: int = 30,
        hard_stop_pct: float = 0.07,
    ):
        self.weekly_ema_period = weekly_ema_period
        self.daily_ema_period = daily_ema_period
        self.pullback_lookback = pullback_lookback
        self.macd_fast = macd_fast
        self.macd_slow = macd_slow
        self.macd_signal = macd_signal
        self.macd_exit_days = macd_exit_days
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult
        self.trailing_high_period = trailing_high_period
        self.max_hold_days = max_hold_days
        self.hard_stop_pct = hard_stop_pct

    def _compute_atr(self, df: pd.DataFrame) -> pd.Series:
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close = (df["low"] - df["close"].shift(1)).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return true_range.rolling(window=self.atr_period).mean()

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        # Weekly resampling for trend filter
        weekly = df.resample("W").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
        ).dropna()
        weekly["weekly_ema"] = weekly["close"].ewm(
            span=self.weekly_ema_period, adjust=False
        ).mean()
        weekly["weekly_uptrend"] = weekly["close"] > weekly["weekly_ema"]
        df["weekly_uptrend"] = (
            weekly["weekly_uptrend"]
            .reindex(df.index, method="ffill")
            .fillna(False)
            .astype(bool)
        )

        # Daily indicators (vectorized)
        df["daily_ema"] = df["close"].ewm(span=self.daily_ema_period, adjust=False).mean()
        macd_line = (
            df["close"].ewm(span=self.macd_fast, adjust=False).mean()
            - df["close"].ewm(span=self.macd_slow, adjust=False).mean()
        )
        macd_signal_line = macd_line.ewm(span=self.macd_signal, adjust=False).mean()
        df["macd_histogram"] = macd_line - macd_signal_line
        df["atr"] = self._compute_atr(df)
        highest_high = df["high"].rolling(self.trailing_high_period).max()
        avg_volume_10 = df["volume"].rolling(10).mean()

        # Extract numpy arrays for the row-by-row loop
        close = df["close"].values
        daily_ema = df["daily_ema"].values
        weekly_uptrend = df["weekly_uptrend"].values
        macd_histogram = df["macd_histogram"].values
        atr = df["atr"].values
        hh = highest_high.values
        volume = df["volume"].values
        avg_vol = avg_volume_10.values

        # Stateful signal generation (row-by-row)
        signals = np.zeros(len(df), dtype=int)
        in_position = False
        entry_price = 0.0
        entry_bar = 0

        for i in range(len(df)):
            if not in_position:
                if i < 1:
                    continue
                # Check for pullback in recent bars
                start = max(0, i - self.pullback_lookback)
                pullback = any(
                    close[j] <= daily_ema[j]
                    for j in range(start, i)
                    if not np.isnan(daily_ema[j])
                )
                if (
                    weekly_uptrend[i]
                    and not np.isnan(daily_ema[i])
                    and close[i] > daily_ema[i]
                    and pullback
                    and not np.isnan(macd_histogram[i])
                    and not np.isnan(macd_histogram[i - 1])
                    and macd_histogram[i] > 0
                    and macd_histogram[i] > macd_histogram[i - 1]
                    and not np.isnan(avg_vol[i])
                    and volume[i] > avg_vol[i]
                ):
                    signals[i] = 1
                    in_position = True
                    entry_price = close[i]
                    entry_bar = i
            else:
                days_held = i - entry_bar
                macd_neg_start = max(entry_bar, i - self.macd_exit_days + 1)
                macd_neg_count = sum(
                    1
                    for j in range(macd_neg_start, i + 1)
                    if not np.isnan(macd_histogram[j]) and macd_histogram[j] < 0
                )
                if not np.isnan(hh[i]) and not np.isnan(atr[i]):
                    trailing_stop = hh[i] - self.atr_stop_mult * atr[i]
                else:
                    trailing_stop = -np.inf
                if (
                    not weekly_uptrend[i]
                    or close[i] < trailing_stop
                    or macd_neg_count >= self.macd_exit_days
                    or days_held >= self.max_hold_days
                    or close[i] < entry_price * (1 - self.hard_stop_pct)
                ):
                    signals[i] = -1
                    in_position = False

        df["signal"] = signals
        return df
