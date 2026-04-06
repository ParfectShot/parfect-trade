"""VWAP Reversion — buy below VWAP with RSI and trend filter."""

import pandas as pd

from parfect_trade.strategies import BaseStrategy


class VwapReversion(BaseStrategy):
    """Buy when price is below VWAP with low RSI and uptrend confirmation.

    Uses rolling VWAP, RSI, and EMA trend filter for entries.
    Exits on target, RSI recovery, stop-loss, or time expiry.
    """

    name = "vwap_reversion"
    description = "VWAP reversion with RSI and trend filter"

    def __init__(
        self,
        vwap_period: int = 20,
        rsi_period: int = 14,
        rsi_entry: float = 40.0,
        rsi_exit: float = 65.0,
        volume_threshold: float = 0.8,
        ema_trend_period: int = 50,
        target_pct: float = 0.02,
        stop_loss_pct: float = 0.05,
        max_hold_days: int = 15,
    ):
        self.vwap_period = vwap_period
        self.rsi_period = rsi_period
        self.rsi_entry = rsi_entry
        self.rsi_exit = rsi_exit
        self.volume_threshold = volume_threshold
        self.ema_trend_period = ema_trend_period
        self.target_pct = target_pct
        self.stop_loss_pct = stop_loss_pct
        self.max_hold_days = max_hold_days

    def _compute_rsi(self, series: pd.Series) -> pd.Series:
        delta = series.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.ewm(com=self.rsi_period - 1, min_periods=self.rsi_period).mean()
        avg_loss = loss.ewm(com=self.rsi_period - 1, min_periods=self.rsi_period).mean()
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        # Compute indicators (vectorized)
        typical_price = (df["high"] + df["low"] + df["close"]) / 3
        df["vwap"] = (
            (typical_price * df["volume"]).rolling(self.vwap_period).sum()
            / df["volume"].rolling(self.vwap_period).sum()
        )
        df["rsi"] = self._compute_rsi(df["close"])
        df["ema_trend"] = df["close"].ewm(span=self.ema_trend_period, adjust=False).mean()
        avg_volume = df["volume"].rolling(self.vwap_period).mean()

        # Stateful signal generation (row-by-row)
        signals = [0] * len(df)
        in_position = False
        entry_price = 0.0
        entry_bar = 0

        close = df["close"].values
        vwap = df["vwap"].values
        rsi = df["rsi"].values
        ema_trend = df["ema_trend"].values
        volume = df["volume"].values
        avg_vol = avg_volume.values

        for i in range(len(df)):
            if not in_position:
                # ENTRY: all conditions must be true
                if (
                    not pd.isna(vwap[i])
                    and not pd.isna(rsi[i])
                    and not pd.isna(ema_trend[i])
                    and not pd.isna(avg_vol[i])
                    and close[i] < vwap[i]
                    and rsi[i] < self.rsi_entry
                    and volume[i] > self.volume_threshold * avg_vol[i]
                    and close[i] > ema_trend[i]
                ):
                    signals[i] = 1
                    in_position = True
                    entry_price = close[i]
                    entry_bar = i
            else:
                # EXIT: first condition wins
                days_held = i - entry_bar
                if (
                    close[i] > vwap[i] * (1 + self.target_pct)
                    or rsi[i] > self.rsi_exit
                    or close[i] < entry_price * (1 - self.stop_loss_pct)
                    or days_held >= self.max_hold_days
                ):
                    signals[i] = -1
                    in_position = False

        df["signal"] = signals
        return df
