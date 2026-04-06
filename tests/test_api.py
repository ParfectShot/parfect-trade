"""Tests for all API endpoints."""

from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def _make_ohlcv_df(rows: int = 100) -> pd.DataFrame:
    """Create a simple OHLCV DataFrame for testing."""
    dates = pd.date_range("2023-01-01", periods=rows, freq="B")
    rng = np.random.default_rng(42)
    close = 100 + rng.standard_normal(rows).cumsum()
    return pd.DataFrame(
        {
            "open": close - rng.uniform(0, 2, rows),
            "high": close + rng.uniform(0, 3, rows),
            "low": close - rng.uniform(0, 3, rows),
            "close": close,
            "volume": rng.integers(100_000, 1_000_000, rows),
        },
        index=dates,
    )


# --- GET /api/strategies ---


class TestStrategies:
    def test_list_strategies(self):
        resp = client.get("/api/strategies")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 5
        names = {s["name"] for s in data}
        assert names == {"ema_crossover", "rsi", "breakout", "vwap_reversion", "multi_timeframe_trend"}

    def test_strategy_has_params(self):
        resp = client.get("/api/strategies")
        data = resp.json()
        ema = next(s for s in data if s["name"] == "ema_crossover")
        assert len(ema["params"]) == 2
        param_names = {p["name"] for p in ema["params"]}
        assert param_names == {"fast", "slow"}

    def test_breakout_has_atr_period(self):
        resp = client.get("/api/strategies")
        data = resp.json()
        breakout = next(s for s in data if s["name"] == "breakout")
        param_names = {p["name"] for p in breakout["params"]}
        assert "atr_period" in param_names
        assert len(breakout["params"]) == 4

    def test_param_fields(self):
        resp = client.get("/api/strategies")
        data = resp.json()
        ema = next(s for s in data if s["name"] == "ema_crossover")
        fast_param = next(p for p in ema["params"] if p["name"] == "fast")
        assert fast_param["type"] == "int"
        assert fast_param["default"] == 9
        assert fast_param["min"] == 3
        assert fast_param["max"] == 50
        assert fast_param["step"] == 1


# --- GET /api/symbols ---


class TestSymbols:
    def test_list_symbols(self):
        resp = client.get("/api/symbols")
        assert resp.status_code == 200
        data = resp.json()
        assert "nifty50" in data
        assert isinstance(data["nifty50"], list)
        assert "RELIANCE" in data["nifty50"]


# --- POST /api/fetch ---


class TestFetch:
    @patch("api.routes.data.fetch_ohlcv")
    def test_fetch_data(self, mock_fetch):
        df = _make_ohlcv_df(50)
        mock_fetch.return_value = df

        resp = client.post("/api/fetch", json={"symbol": "RELIANCE", "period": "1y"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["symbol"] == "RELIANCE"
        assert data["rows"] == 50
        assert "start" in data
        assert "end" in data
        mock_fetch.assert_called_once_with("RELIANCE", period="1y", force=False)

    @patch("api.routes.data.fetch_ohlcv")
    def test_fetch_force(self, mock_fetch):
        df = _make_ohlcv_df(10)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/fetch", json={"symbol": "TCS", "period": "5y", "force": True}
        )
        assert resp.status_code == 200
        mock_fetch.assert_called_once_with("TCS", period="5y", force=True)

    @patch("api.routes.data.fetch_ohlcv")
    def test_fetch_error(self, mock_fetch):
        mock_fetch.side_effect = Exception("Network error")
        resp = client.post("/api/fetch", json={"symbol": "INVALID"})
        assert resp.status_code == 400


# --- POST /api/backtest ---


class TestBacktest:
    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_ema(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={
                "symbol": "RELIANCE",
                "strategy": "ema_crossover",
                "period": "5y",
                "initial_capital": 100000,
                "params": {"fast": 9, "slow": 21},
            },
        )
        assert resp.status_code == 200
        data = resp.json()

        # Check structure
        assert "id" in data
        assert data["strategy_name"] == "ema_crossover"
        assert data["symbol"] == "RELIANCE"
        assert isinstance(data["ohlcv"], list)
        assert len(data["ohlcv"]) == 200
        assert isinstance(data["equity_curve"], list)
        assert isinstance(data["signals"], list)
        assert isinstance(data["indicator_data"], dict)
        assert isinstance(data["trades"], list)

        # Check indicator data for EMA
        assert "ema_fast" in data["indicator_data"]
        assert "ema_slow" in data["indicator_data"]

        # Check OHLCV point structure
        point = data["ohlcv"][0]
        assert "date" in point
        assert "open" in point
        assert "high" in point
        assert "low" in point
        assert "close" in point
        assert "volume" in point

        # Check metrics present
        assert "total_return_pct" in data
        assert "cagr_pct" in data
        assert "sharpe_ratio" in data
        assert "max_drawdown_pct" in data
        assert "win_rate" in data
        assert "profit_factor" in data
        assert "total_trades" in data
        assert "avg_holding_days" in data
        assert "benchmark_return_pct" in data

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_rsi(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={"symbol": "TCS", "strategy": "rsi"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "rsi" in data["indicator_data"]

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_breakout(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={"symbol": "INFY", "strategy": "breakout"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "atr" in data["indicator_data"]
        assert "highest_high" in data["indicator_data"]

    def test_backtest_invalid_strategy(self):
        resp = client.post(
            "/api/backtest",
            json={"symbol": "RELIANCE", "strategy": "nonexistent"},
        )
        assert resp.status_code == 400

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_signals_structure(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={"symbol": "RELIANCE", "strategy": "ema_crossover"},
        )
        data = resp.json()
        if data["signals"]:
            sig = data["signals"][0]
            assert "date" in sig
            assert "signal" in sig
            assert sig["signal"] in (1, -1)
            assert "price" in sig

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_trades_structure(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={"symbol": "RELIANCE", "strategy": "ema_crossover"},
        )
        data = resp.json()
        if data["trades"]:
            trade = data["trades"][0]
            assert "entry_date" in trade
            assert "exit_date" in trade
            assert "entry_price" in trade
            assert "exit_price" in trade
            assert "pnl" in trade
            assert "pnl_pct" in trade
            assert "holding_days" in trade

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_float_params_coerced_to_int(self, mock_fetch):
        """Params arrive as floats from JSON — whole-number floats must be coerced to int."""
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={
                "symbol": "RELIANCE",
                "strategy": "ema_crossover",
                "params": {"fast": 9.0, "slow": 21.0},
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["strategy_name"] == "ema_crossover"

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_unknown_params_ignored(self, mock_fetch):
        """Unknown params (e.g. stale from frontend) should be silently filtered out."""
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={
                "symbol": "RELIANCE",
                "strategy": "ema_crossover",
                "params": {"fast": 9, "slow": 21, "bogus_param": 42, "rsi_period": 14},
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["strategy_name"] == "ema_crossover"

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_backtest_equity_curve_structure(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/backtest",
            json={"symbol": "RELIANCE", "strategy": "ema_crossover"},
        )
        data = resp.json()
        assert len(data["equity_curve"]) > 0
        point = data["equity_curve"][0]
        assert "date" in point
        assert "value" in point


# --- POST /api/compare ---


class TestCompare:
    @patch("api.routes.backtest.fetch_ohlcv")
    def test_compare(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/compare",
            json={
                "symbol": "RELIANCE",
                "strategies": ["ema_crossover", "rsi"],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 2
        assert data[0]["strategy_name"] == "ema_crossover"
        assert data[1]["strategy_name"] == "rsi"

    @patch("api.routes.backtest.fetch_ohlcv")
    def test_compare_all_strategies(self, mock_fetch):
        df = _make_ohlcv_df(200)
        mock_fetch.return_value = df

        resp = client.post(
            "/api/compare",
            json={
                "symbol": "RELIANCE",
                "strategies": ["ema_crossover", "rsi", "breakout"],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 3


# --- CORS ---


class TestCORS:
    def test_cors_headers(self):
        resp = client.options(
            "/api/strategies",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
