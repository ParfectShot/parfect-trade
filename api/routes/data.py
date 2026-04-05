"""GET /api/symbols, POST /api/fetch — data endpoints."""

from fastapi import APIRouter, HTTPException

from api.schemas import FetchRequest, FetchResponse
from parfect_trade.data import fetch_ohlcv, get_universe

router = APIRouter()


@router.get("/symbols")
def list_symbols() -> dict[str, list[str]]:
    return get_universe()


@router.post("/fetch", response_model=FetchResponse)
def fetch_data(req: FetchRequest) -> FetchResponse:
    try:
        df = fetch_ohlcv(req.symbol, period=req.period, force=req.force)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    return FetchResponse(
        symbol=req.symbol,
        rows=len(df),
        start=str(df.index[0].date()),
        end=str(df.index[-1].date()),
    )
