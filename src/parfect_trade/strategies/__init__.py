"""Strategy base class and registry."""

from abc import ABC, abstractmethod

import pandas as pd


class BaseStrategy(ABC):
    """Base class for all trading strategies.

    Subclass this and implement `generate_signals()`.
    The method must return the input DataFrame with an added `signal` column:
        1  = buy
       -1  = sell
        0  = hold / no action
    """

    name: str = "base"
    description: str = ""

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add a `signal` column to the OHLCV DataFrame."""
        ...

    def __repr__(self) -> str:
        return f"<Strategy: {self.name}>"


# --- Built-in strategies ---

from parfect_trade.strategies.ema_crossover import EmaCrossover
from parfect_trade.strategies.rsi_mean_reversion import RsiMeanReversion
from parfect_trade.strategies.breakout import BreakoutHighVolume
from parfect_trade.strategies.vwap_reversion import VwapReversion
from parfect_trade.strategies.multi_timeframe_trend import MultiTimeframeTrend

STRATEGIES: dict[str, type[BaseStrategy]] = {
    "ema_crossover": EmaCrossover,
    "rsi": RsiMeanReversion,
    "breakout": BreakoutHighVolume,
    "vwap_reversion": VwapReversion,
    "multi_timeframe_trend": MultiTimeframeTrend,
}


def get_strategy(name: str, **kwargs) -> BaseStrategy:
    """Instantiate a strategy by name."""
    if name not in STRATEGIES:
        available = ", ".join(STRATEGIES.keys())
        raise ValueError(f"Unknown strategy '{name}'. Available: {available}")
    return STRATEGIES[name](**kwargs)
