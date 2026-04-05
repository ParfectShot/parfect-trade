"""Breakout from N-day high with volume confirmation."""

import pandas as pd

from parfect_trade.strategies import BaseStrategy


class BreakoutHighVolume(BaseStrategy):
    """Buy when price breaks N-day high with above-average volume.

    Sell when price drops below trailing stop (ATR-based).
    Good for 15-30 day positional trades.
    """

    name = "breakout"
    description = "N-day high breakout with volume spike"

    def __init__(
        self,
        lookback: int = 20,
        volume_mult: float = 1.5,
        atr_period: int = 14,
        atr_stop_mult: float = 2.0,
    ):
        self.lookback = lookback
        self.volume_mult = volume_mult
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult

    def _compute_atr(self, df: pd.DataFrame) -> pd.Series:
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close = (df["low"] - df["close"].shift(1)).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return true_range.rolling(window=self.atr_period).mean()

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["highest_high"] = df["high"].rolling(window=self.lookback).max()
        df["avg_volume"] = df["volume"].rolling(window=self.lookback).mean()
        df["atr"] = self._compute_atr(df)

        df["signal"] = 0

        # Buy: close breaks above N-day high AND volume > avg * multiplier
        breakout_mask = (df["close"] > df["highest_high"].shift(1)) & (
            df["volume"] > df["avg_volume"] * self.volume_mult
        )
        df.loc[breakout_mask, "signal"] = 1

        # Sell: close drops below entry - ATR * multiplier (trailing stop)
        # Simplified: sell when close drops below prev close - 2*ATR
        stop_mask = df["close"] < (df["close"].shift(1) - self.atr_stop_mult * df["atr"])
        df.loc[stop_mask, "signal"] = -1

        return df
