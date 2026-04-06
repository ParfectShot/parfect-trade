"""GET /api/strategies — available strategies with parameter definitions."""

from fastapi import APIRouter

from api.schemas import ParamInfo, StrategyInfo
from parfect_trade.strategies import STRATEGIES

router = APIRouter()

STRATEGY_PARAMS: dict[str, list[dict]] = {
    "ema_crossover": [
        {"name": "fast", "type": "int", "default": 9, "min": 3, "max": 50, "step": 1},
        {"name": "slow", "type": "int", "default": 21, "min": 10, "max": 200, "step": 1},
    ],
    "rsi": [
        {"name": "period", "type": "int", "default": 14, "min": 5, "max": 30, "step": 1},
        {"name": "oversold", "type": "float", "default": 30, "min": 10, "max": 40, "step": 5},
        {"name": "overbought", "type": "float", "default": 60, "min": 50, "max": 80, "step": 5},
    ],
    "breakout": [
        {"name": "lookback", "type": "int", "default": 20, "min": 5, "max": 60, "step": 5},
        {
            "name": "volume_mult", "type": "float",
            "default": 1.5, "min": 1.0, "max": 3.0, "step": 0.25,
        },
        {"name": "atr_period", "type": "int", "default": 14, "min": 5, "max": 30, "step": 1},
        {
            "name": "atr_stop_mult", "type": "float",
            "default": 2.0, "min": 1.0, "max": 4.0, "step": 0.5,
        },
    ],
    "vwap_reversion": [
        {"name": "vwap_period", "type": "int", "default": 20, "min": 10, "max": 30, "step": 5},
        {"name": "rsi_period", "type": "int", "default": 14, "min": 10, "max": 14, "step": 4},
        {"name": "rsi_entry", "type": "float", "default": 40, "min": 35, "max": 45, "step": 5},
        {"name": "rsi_exit", "type": "float", "default": 65, "min": 60, "max": 70, "step": 5},
        {
            "name": "volume_threshold", "type": "float",
            "default": 0.8, "min": 0.6, "max": 1.0, "step": 0.1,
        },
        {
            "name": "ema_trend_period", "type": "int",
            "default": 50, "min": 50, "max": 100, "step": 50,
        },
        {
            "name": "target_pct", "type": "float",
            "default": 0.02, "min": 0.015, "max": 0.03, "step": 0.005,
        },
        {
            "name": "stop_loss_pct", "type": "float",
            "default": 0.05, "min": 0.03, "max": 0.07, "step": 0.01,
        },
        {"name": "max_hold_days", "type": "int", "default": 15, "min": 10, "max": 20, "step": 5},
    ],
    "multi_timeframe_trend": [
        {
            "name": "weekly_ema_period", "type": "int",
            "default": 50, "min": 30, "max": 100, "step": 10,
        },
        {
            "name": "daily_ema_period", "type": "int",
            "default": 21, "min": 15, "max": 30, "step": 3,
        },
        {
            "name": "pullback_lookback", "type": "int",
            "default": 3, "min": 2, "max": 5, "step": 1,
        },
        {
            "name": "macd_fast", "type": "int",
            "default": 12, "min": 8, "max": 12, "step": 4,
        },
        {
            "name": "macd_slow", "type": "int",
            "default": 26, "min": 21, "max": 26, "step": 5,
        },
        {
            "name": "macd_signal", "type": "int",
            "default": 9, "min": 7, "max": 9, "step": 2,
        },
        {
            "name": "macd_exit_days", "type": "int",
            "default": 3, "min": 2, "max": 5, "step": 1,
        },
        {
            "name": "atr_period", "type": "int",
            "default": 14, "min": 10, "max": 20, "step": 2,
        },
        {
            "name": "atr_stop_mult", "type": "float",
            "default": 2.0, "min": 1.5, "max": 2.5, "step": 0.25,
        },
        {
            "name": "trailing_high_period", "type": "int",
            "default": 10, "min": 5, "max": 15, "step": 5,
        },
        {
            "name": "max_hold_days", "type": "int",
            "default": 30, "min": 20, "max": 40, "step": 5,
        },
        {
            "name": "hard_stop_pct", "type": "float",
            "default": 0.07, "min": 0.05, "max": 0.10, "step": 0.01,
        },
    ],
}

# Per-strategy indicator column whitelist for extraction
STRATEGY_INDICATORS: dict[str, list[str]] = {
    "ema_crossover": ["ema_fast", "ema_slow"],
    "rsi": ["rsi"],
    "breakout": ["atr", "highest_high"],
    "vwap_reversion": ["vwap", "rsi", "ema_trend"],
    "multi_timeframe_trend": ["daily_ema", "macd_histogram", "atr"],
}


@router.get("/strategies", response_model=list[StrategyInfo])
def list_strategies() -> list[StrategyInfo]:
    results = []
    for name, cls in STRATEGIES.items():
        instance = cls()
        params_raw = STRATEGY_PARAMS.get(name, [])
        params = [ParamInfo(**p) for p in params_raw]
        results.append(
            StrategyInfo(
                name=name,
                description=instance.description,
                params=params,
            )
        )
    return results
