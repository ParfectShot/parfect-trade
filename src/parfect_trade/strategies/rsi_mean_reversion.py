"""RSI Mean Reversion — buy oversold, sell when recovered."""

import pandas as pd

from parfect_trade.strategies import BaseStrategy


class RsiMeanReversion(BaseStrategy):
    """Buy when RSI drops below oversold threshold, sell above overbought.

    Works well on quality large-caps that tend to revert.
    """

    name = "rsi"
    description = "RSI mean reversion (buy oversold, sell overbought)"

    def __init__(self, period: int = 14, oversold: float = 30, overbought: float = 60):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought

    def _compute_rsi(self, series: pd.Series) -> pd.Series:
        delta = series.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.ewm(com=self.period - 1, min_periods=self.period).mean()
        avg_loss = loss.ewm(com=self.period - 1, min_periods=self.period).mean()
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["rsi"] = self._compute_rsi(df["close"])

        df["signal"] = 0
        # Buy: RSI crosses below oversold
        df.loc[
            (df["rsi"] < self.oversold) & (df["rsi"].shift(1) >= self.oversold),
            "signal",
        ] = 1
        # Sell: RSI crosses above overbought
        df.loc[
            (df["rsi"] > self.overbought) & (df["rsi"].shift(1) <= self.overbought),
            "signal",
        ] = -1

        return df
