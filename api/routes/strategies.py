"""GET /api/strategies — available strategies with parameter definitions."""

from fastapi import APIRouter

from api.schemas import ParamDoc, ParamInfo, StrategyCombination, StrategyDoc, StrategyInfo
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


STRATEGY_DOCS_DATA: dict[str, dict] = {
    "ema_crossover": {
        "long_description": (
            "Buy when fast EMA crosses above slow EMA, sell on cross below. "
            "Default: 9/21 EMA — good for 7-15 day swing trades."
        ),
        "combinations": [
            {
                "name": "Default",
                "description": "Standard 9/21 EMA crossover for swing trades.",
                "params": {"fast": 9, "slow": 21},
            },
        ],
    },
    "rsi": {
        "long_description": (
            "Buy when RSI drops below oversold threshold, sell above overbought. "
            "Works well on quality large-caps that tend to revert."
        ),
        "combinations": [
            {
                "name": "Default",
                "description": "Standard RSI mean-reversion settings.",
                "params": {"period": 14, "oversold": 30, "overbought": 60},
            },
        ],
    },
    "breakout": {
        "long_description": (
            "Buy when price breaks N-day high with above-average volume. "
            "Sell when price drops below trailing stop (ATR-based). "
            "Good for 15-30 day positional trades."
        ),
        "combinations": [
            {
                "name": "Default",
                "description": "Standard 20-day breakout with volume confirmation.",
                "params": {
                    "lookback": 20,
                    "volume_mult": 1.5,
                    "atr_period": 14,
                    "atr_stop_mult": 2.0,
                },
            },
        ],
    },
    "vwap_reversion": {
        "long_description": (
            "Buy when price is below VWAP with low RSI and uptrend confirmation. "
            "Uses rolling VWAP, RSI, and EMA trend filter for entries. "
            "Exits on target, RSI recovery, stop-loss, or time expiry."
        ),
        "combinations": [
            {
                "name": "Default",
                "description": "Standard VWAP reversion with trend filter.",
                "params": {
                    "vwap_period": 20,
                    "rsi_period": 14,
                    "rsi_entry": 40,
                    "rsi_exit": 65,
                    "volume_threshold": 0.8,
                    "ema_trend_period": 50,
                    "target_pct": 0.02,
                    "stop_loss_pct": 0.05,
                    "max_hold_days": 15,
                },
            },
        ],
    },
    "multi_timeframe_trend": {
        "long_description": (
            "Buy on daily pullback recoveries when the weekly trend is up. "
            "Uses weekly EMA for trend direction, daily EMA for pullback detection, "
            "MACD histogram for momentum confirmation, and ATR-based trailing stop."
        ),
        "combinations": [
            {
                "name": "Default",
                "description": "Standard multi-timeframe trend settings.",
                "params": {
                    "weekly_ema_period": 50,
                    "daily_ema_period": 21,
                    "pullback_lookback": 3,
                    "macd_fast": 12,
                    "macd_slow": 26,
                    "macd_signal": 9,
                    "macd_exit_days": 3,
                    "atr_period": 14,
                    "atr_stop_mult": 2.0,
                    "trailing_high_period": 10,
                    "max_hold_days": 30,
                    "hard_stop_pct": 0.07,
                },
            },
        ],
    },
}


def _param_label(name: str) -> str:
    """Convert snake_case param name to a human-readable label."""
    return name.replace("_", " ").title()


def _build_strategy_doc(name: str, cls: type) -> StrategyDoc:
    instance = cls()
    params_raw = STRATEGY_PARAMS.get(name, [])
    docs_data = STRATEGY_DOCS_DATA.get(name, {})

    param_docs = [
        ParamDoc(
            **p,
            label=_param_label(p["name"]),
            description="Controls the " + p["name"].replace("_", " ") + " parameter.",
            impact="",
        )
        for p in params_raw
    ]

    combinations = [
        StrategyCombination(**c)
        for c in docs_data.get("combinations", [])
    ]

    return StrategyDoc(
        name=name,
        description=instance.description,
        long_description=docs_data.get("long_description", instance.description),
        params=param_docs,
        combinations=combinations,
    )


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


@router.get("/strategies/docs", response_model=list[StrategyDoc])
def list_strategy_docs() -> list[StrategyDoc]:
    return [_build_strategy_doc(name, cls) for name, cls in STRATEGIES.items()]
