"""CLI for parfect-trade."""

import click

from parfect_trade.backtest import run_backtest
from parfect_trade.data import fetch_ohlcv, fetch_universe
from parfect_trade.strategies import STRATEGIES, get_strategy
from parfect_trade.utils import compare_results, format_result, format_trades, plot_equity


@click.group()
def cli():
    """parfect-trade — Backtest Indian equity delivery strategies."""
    pass


@cli.command()
@click.option("--symbol", "-s", default=None, help="Single symbol to fetch (e.g., RELIANCE)")
@click.option("--group", "-g", default="nifty50", help="Universe group to fetch")
@click.option("--period", "-p", default="5y", help="Data period (1y, 2y, 5y, 10y, max)")
@click.option("--force", is_flag=True, help="Force re-download even if cached")
def fetch(symbol, group, period, force):
    """Download OHLCV data."""
    if symbol:
        click.echo(f"Fetching {symbol}...")
        df = fetch_ohlcv(symbol, period=period, force=force)
        click.echo(f"  ✓ {symbol}: {len(df)} candles ({df.index[0].date()} → {df.index[-1].date()})")
    else:
        click.echo(f"Fetching universe '{group}'...")
        data = fetch_universe(group=group, period=period, force=force)
        click.echo(f"  ✓ {len(data)} symbols fetched")


@cli.command()
@click.argument("strategy_name")
@click.option("--symbol", "-s", required=True, help="Symbol to backtest")
@click.option("--period", "-p", default="5y", help="Data period")
@click.option("--capital", "-c", default=100000, type=float, help="Initial capital (₹)")
@click.option("--tax", is_flag=True, help="Apply 20% STCG tax on profits")
@click.option("--trades", is_flag=True, help="Show recent trades")
@click.option("--plot", is_flag=True, help="Save equity curve plot")
def run(strategy_name, symbol, period, capital, tax, trades, plot):
    """Run a backtest. Available strategies: ema_crossover, rsi, breakout"""
    click.echo(f"Running {strategy_name} on {symbol}...")

    df = fetch_ohlcv(symbol, period=period)
    strategy = get_strategy(strategy_name)
    result = run_backtest(strategy, df, symbol, initial_capital=capital, apply_tax=tax)

    click.echo()
    click.echo(format_result(result))

    if trades:
        click.echo(f"\nLast 10 trades:")
        click.echo(format_trades(result))

    if plot:
        path = f"{strategy_name}_{symbol}.png"
        plot_equity(result, save_path=path)


@cli.command()
@click.option("--symbol", "-s", required=True, help="Symbol to compare across strategies")
@click.option("--period", "-p", default="5y", help="Data period")
@click.option("--capital", "-c", default=100000, type=float, help="Initial capital (₹)")
def compare(symbol, period, capital):
    """Compare all strategies on a single symbol."""
    click.echo(f"Comparing all strategies on {symbol}...\n")

    df = fetch_ohlcv(symbol, period=period)
    results = []

    for name in STRATEGIES:
        strategy = get_strategy(name)
        result = run_backtest(strategy, df, symbol, initial_capital=capital)
        results.append(result)

    click.echo(compare_results(results))


@cli.command(name="list")
def list_strategies():
    """List available strategies."""
    for name, cls in STRATEGIES.items():
        click.echo(f"  {name:20s} {cls.description}")


if __name__ == "__main__":
    cli()
