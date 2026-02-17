"""Convenience runner for the quantitative finance framework."""

from qf_framework.backtest import run_backtest


if __name__ == "__main__":
    result = run_backtest(symbol="AAPL", save_plots=False)
    print(result.metrics.to_string(index=False))
    

