"""POST /api/backtest, POST /api/compare — core backtest endpoints."""

import inspect
import uuid

from fastapi import APIRouter, HTTPException

from api.routes.strategies import STRATEGY_INDICATORS
from api.schemas import (
    BacktestRequest,
    BacktestResponse,
    CompareRequest,
    OHLCVPoint,
    SignalPoint,
    TradeResponse,
)
from parfect_trade.backtest import run_backtest
from parfect_trade.data import fetch_ohlcv
from parfect_trade.strategies import STRATEGIES, get_strategy

router = APIRouter()


def _run_single_backtest(
    symbol: str,
    strategy_name: str,
    period: str,
    initial_capital: float,
    apply_tax: bool,
    params: dict[str, float],
) -> BacktestResponse:
    """Run a single backtest and build the response."""
    try:
        df = fetch_ohlcv(symbol, period=period)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch data for {symbol}: {e}")

    # Coerce whole-number floats to int (JSON doesn't distinguish int/float)
    coerced_params = {
        k: int(v) if isinstance(v, float) and v.is_integer() else v
        for k, v in params.items()
    }

    # Filter to only params accepted by the strategy constructor
    strategy_cls = STRATEGIES.get(strategy_name)
    if strategy_cls:
        valid_params = set(inspect.signature(strategy_cls.__init__).parameters.keys()) - {"self"}
        coerced_params = {k: v for k, v in coerced_params.items() if k in valid_params}

    try:
        strategy = get_strategy(strategy_name, **coerced_params)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Run the backtest (this calls generate_signals internally)
    result = run_backtest(
        strategy=strategy,
        df=df.copy(),
        symbol=symbol,
        initial_capital=initial_capital,
        apply_tax=apply_tax,
    )

    # Call generate_signals on original df to extract indicator columns
    signaled_df = strategy.generate_signals(df.copy())

    # Extract OHLCV
    ohlcv = [
        OHLCVPoint(
            date=str(idx.date()),
            open=round(row["open"], 2),
            high=round(row["high"], 2),
            low=round(row["low"], 2),
            close=round(row["close"], 2),
            volume=int(row["volume"]),
        )
        for idx, row in signaled_df.iterrows()
    ]

    # Extract signals (rows where signal != 0)
    signals = [
        SignalPoint(
            date=str(idx.date()),
            signal=int(row["signal"]),
            price=round(row["close"], 2),
        )
        for idx, row in signaled_df.iterrows()
        if row["signal"] != 0
    ]

    # Extract indicator data
    indicator_columns = STRATEGY_INDICATORS.get(strategy_name, [])
    indicator_data: dict[str, list[dict]] = {}
    for col in indicator_columns:
        if col in signaled_df.columns:
            indicator_data[col] = [
                {"date": str(idx.date()), "value": round(float(val), 4)}
                for idx, val in signaled_df[col].items()
                if not (val != val)  # skip NaN
            ]

    # Convert equity curve
    equity_curve = []
    if result.equity_curve is not None:
        equity_curve = [
            {"date": str(idx.date()), "value": round(float(val), 2)}
            for idx, val in result.equity_curve.items()
        ]

    # Convert trades
    trades = [
        TradeResponse(
            entry_date=str(t.entry_date.date()),
            exit_date=str(t.exit_date.date()) if t.exit_date else None,
            entry_price=round(t.entry_price, 2),
            exit_price=round(t.exit_price, 2) if t.exit_price else None,
            pnl=round(t.pnl, 2),
            pnl_pct=round(t.pnl_pct, 2),
            holding_days=t.holding_days,
        )
        for t in result.trades
    ]

    return BacktestResponse(
        id=str(uuid.uuid4()),
        strategy_name=result.strategy_name,
        symbol=result.symbol,
        total_return_pct=round(result.total_return_pct, 2),
        cagr_pct=round(result.cagr_pct, 2),
        sharpe_ratio=round(result.sharpe_ratio, 2),
        max_drawdown_pct=round(result.max_drawdown_pct, 2),
        win_rate=round(result.win_rate, 2),
        profit_factor=round(result.profit_factor, 2),
        total_trades=result.total_trades,
        avg_holding_days=round(result.avg_holding_days, 1),
        benchmark_return_pct=round(result.benchmark_return_pct, 2),
        ohlcv=ohlcv,
        equity_curve=equity_curve,
        signals=signals,
        indicator_data=indicator_data,
        trades=trades,
    )


@router.post("/backtest", response_model=BacktestResponse)
def run_backtest_endpoint(req: BacktestRequest) -> BacktestResponse:
    return _run_single_backtest(
        symbol=req.symbol,
        strategy_name=req.strategy,
        period=req.period,
        initial_capital=req.initial_capital,
        apply_tax=req.apply_tax,
        params=req.params,
    )


@router.post("/compare", response_model=list[BacktestResponse])
def compare_strategies(req: CompareRequest) -> list[BacktestResponse]:
    results = []
    for strategy_name in req.strategies:
        result = _run_single_backtest(
            symbol=req.symbol,
            strategy_name=strategy_name,
            period=req.period,
            initial_capital=req.initial_capital,
            apply_tax=False,
            params={},
        )
        results.append(result)
    return results
