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
}

# Per-strategy indicator column whitelist for extraction
STRATEGY_INDICATORS: dict[str, list[str]] = {
    "ema_crossover": ["ema_fast", "ema_slow"],
    "rsi": ["rsi"],
    "breakout": ["atr", "highest_high"],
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
