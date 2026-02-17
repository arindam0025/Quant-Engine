"""Python entrypoint for the hybrid quant engine."""

from __future__ import annotations

import argparse

from .backtest import run_backtest


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrid Python/C++ options pricing backtest")
    parser.add_argument("--symbol", default="SPY", choices=["SPY", "AAPL"])
    parser.add_argument("--max-maturities", type=int, default=6)
    parser.add_argument("--min-open-interest", type=int, default=50)
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args()

    result = run_backtest(
        symbol=args.symbol,
        max_maturities=args.max_maturities,
        min_open_interest=args.min_open_interest,
        show_plots=not args.no_plots,
    )

    print("\nModel Error Metrics")
    print(result.metrics.to_string(index=False))
    print("\nExecution Times (ms)")
    print(result.timings_ms.to_string(index=False))


if __name__ == "__main__":
    main()
