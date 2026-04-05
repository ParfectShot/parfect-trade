"""EMA Crossover strategy — baseline trend-following."""

import pandas as pd

from parfect_trade.strategies import BaseStrategy


class EmaCrossover(BaseStrategy):
    """Buy when fast EMA crosses above slow EMA, sell on cross below.

    Default: 9/21 EMA — good for 7-15 day swing trades.
    """

    name = "ema_crossover"
    description = "EMA crossover trend-following"

    def __init__(self, fast: int = 9, slow: int = 21):
        self.fast = fast
        self.slow = slow

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["ema_fast"] = df["close"].ewm(span=self.fast, adjust=False).mean()
        df["ema_slow"] = df["close"].ewm(span=self.slow, adjust=False).mean()

        df["signal"] = 0
        # Buy: fast crosses above slow
        df.loc[
            (df["ema_fast"] > df["ema_slow"])
            & (df["ema_fast"].shift(1) <= df["ema_slow"].shift(1)),
            "signal",
        ] = 1
        # Sell: fast crosses below slow
        df.loc[
            (df["ema_fast"] < df["ema_slow"])
            & (df["ema_fast"].shift(1) >= df["ema_slow"].shift(1)),
            "signal",
        ] = -1

        return df
