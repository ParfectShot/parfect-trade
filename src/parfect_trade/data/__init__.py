"""Fetch and cache OHLCV data for NSE stocks via yfinance."""

import json
from pathlib import Path

import pandas as pd
import yfinance as yf

DATA_DIR = Path.home() / ".parfect-trade" / "data"
UNIVERSE_FILE = Path(__file__).parent / "universe.json"

# Default universe: liquid large/mid caps good for swing trading
DEFAULT_UNIVERSE = {
    "nifty50": [
        "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK",
        "HINDUNILVR", "ITC", "SBIN", "BHARTIARTL", "KOTAKBANK",
        "LT", "AXISBANK", "BAJFINANCE", "MARUTI", "TITAN",
        "SUNPHARMA", "TATAMOTORS", "NTPC", "POWERGRID", "M&M",
        "ASIANPAINT", "ULTRACEMCO", "WIPRO", "HCLTECH", "TATASTEEL",
    ],
    "watchlist": [],
}


def get_universe() -> dict:
    """Load stock universe from file or return defaults."""
    if UNIVERSE_FILE.exists():
        return json.loads(UNIVERSE_FILE.read_text())
    return DEFAULT_UNIVERSE


def nse_symbol(symbol: str) -> str:
    """Convert plain symbol to yfinance NSE format."""
    if not symbol.endswith(".NS"):
        return f"{symbol}.NS"
    return symbol


def fetch_ohlcv(
    symbol: str,
    period: str = "5y",
    interval: str = "1d",
    force: bool = False,
) -> pd.DataFrame:
    """Fetch OHLCV data for a single symbol. Caches to disk as parquet."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = DATA_DIR / f"{symbol}_{interval}.parquet"

    if cache_path.exists() and not force:
        df = pd.read_parquet(cache_path)
        # Refresh if stale (older than 1 day)
        if len(df) > 0:
            last_date = pd.Timestamp(df.index[-1])
            if (pd.Timestamp.now() - last_date).days <= 1:
                return df

    ticker = yf.Ticker(nse_symbol(symbol))
    df = ticker.history(period=period, interval=interval)

    if df.empty:
        raise ValueError(f"No data returned for {symbol}")

    # Clean columns
    df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.columns = ["open", "high", "low", "close", "volume"]
    df.index.name = "date"
    df.index = df.index.tz_localize(None)

    df.to_parquet(cache_path)
    return df


def fetch_universe(
    group: str = "nifty50",
    period: str = "5y",
    force: bool = False,
) -> dict[str, pd.DataFrame]:
    """Fetch data for all symbols in a universe group."""
    universe = get_universe()
    symbols = universe.get(group, [])

    if not symbols:
        raise ValueError(f"Unknown universe group: {group}")

    results = {}
    errors = []

    for symbol in symbols:
        try:
            results[symbol] = fetch_ohlcv(symbol, period=period, force=force)
        except Exception as e:
            errors.append((symbol, str(e)))

    if errors:
        for sym, err in errors:
            print(f"  ⚠ {sym}: {err}")

    return results
