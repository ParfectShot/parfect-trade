"""Utilities for displaying results and plotting."""

from tabulate import tabulate

from parfect_trade.backtest import BacktestResult


def format_result(result: BacktestResult) -> str:
    """Format a backtest result as a readable table."""
    metrics = [
        ["Strategy", result.strategy_name],
        ["Symbol", result.symbol],
        ["Total Trades", result.total_trades],
        ["Total Return", f"{result.total_return_pct:+.2f}%"],
        ["CAGR", f"{result.cagr_pct:+.2f}%"],
        ["Sharpe Ratio", f"{result.sharpe_ratio:.2f}"],
        ["Max Drawdown", f"{result.max_drawdown_pct:.2f}%"],
        ["Win Rate", f"{result.win_rate:.1f}%"],
        ["Profit Factor", f"{result.profit_factor:.2f}"],
        ["Avg Holding Days", f"{result.avg_holding_days:.1f}"],
        ["Benchmark (B&H)", f"{result.benchmark_return_pct:+.2f}%"],
    ]
    return tabulate(metrics, tablefmt="simple")


def format_trades(result: BacktestResult, last_n: int = 10) -> str:
    """Format recent trades as a table."""
    if not result.trades:
        return "No trades."

    trades = result.trades[-last_n:]
    rows = []
    for t in trades:
        rows.append([
            t.entry_date.strftime("%Y-%m-%d"),
            t.exit_date.strftime("%Y-%m-%d") if t.exit_date else "OPEN",
            f"₹{t.entry_price:.2f}",
            f"₹{t.exit_price:.2f}" if t.exit_price else "-",
            f"{t.pnl_pct:+.2f}%",
            f"{t.holding_days}d",
        ])

    headers = ["Entry", "Exit", "Buy @", "Sell @", "P&L%", "Days"]
    return tabulate(rows, headers=headers, tablefmt="simple")


def compare_results(results: list[BacktestResult]) -> str:
    """Compare multiple backtest results side by side."""
    rows = []
    for r in results:
        rows.append([
            r.strategy_name,
            r.symbol,
            r.total_trades,
            f"{r.total_return_pct:+.2f}%",
            f"{r.cagr_pct:+.2f}%",
            f"{r.sharpe_ratio:.2f}",
            f"{r.max_drawdown_pct:.2f}%",
            f"{r.win_rate:.1f}%",
            f"{r.profit_factor:.2f}",
        ])

    headers = ["Strategy", "Symbol", "Trades", "Return", "CAGR", "Sharpe", "MaxDD", "Win%", "PF"]
    return tabulate(rows, headers=headers, tablefmt="simple")


def plot_equity(result: BacktestResult, save_path: str | None = None):
    """Plot equity curve vs benchmark."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 5))

    # Equity curve
    ax.plot(result.equity_curve.index, result.equity_curve.values, label=result.strategy_name)

    # Benchmark (buy and hold)
    if result.equity_curve is not None:
        initial = result.equity_curve.iloc[0]
        ax.axhline(y=initial, color="gray", linestyle="--", alpha=0.5, label="Initial Capital")

    ax.set_title(f"{result.strategy_name} — {result.symbol}")
    ax.set_xlabel("Date")
    ax.set_ylabel("Portfolio Value (₹)")
    ax.legend()
    ax.grid(True, alpha=0.3)

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"  Saved: {save_path}")
    else:
        plt.show()

    plt.close(fig)
