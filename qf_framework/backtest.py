"""End-to-end workflow: fetch data, calibrate models, compare prices, and visualize."""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .calibration import calibrate_local_vol_surface, calibrate_merton_parameters, price_with_local_vol_proxy
from .data import ewma_vol, get_market_snapshot, rolling_historical_vol
from .models import black_scholes_price
from .surface import build_implied_vol_surface, compute_implied_vols_from_mid


@dataclass(slots=True)
class BacktestResult:
    """Summary outputs from a full model comparison run."""

    metrics: pd.DataFrame
    options_scored: pd.DataFrame


def _error_metrics(actual: np.ndarray, pred: np.ndarray) -> tuple[float, float]:
    err = pred - actual
    rmse = float(np.sqrt(np.mean(err**2)))
    mae = float(np.mean(np.abs(err)))
    return rmse, mae


def run_backtest(
    symbol: str = "SPY",
    period: str = "2y",
    max_maturities: int = 10,
    min_open_interest: int = 10,
    save_plots: bool = False,
) -> BacktestResult:
    """Execute the quantitative framework and return model diagnostics."""
    snap = get_market_snapshot(symbol=symbol, period=period, max_maturities=max_maturities)

    snap.prices["rolling_hv_20"] = rolling_historical_vol(snap.prices["log_return"], window=20)
    snap.prices["ewma_hv"] = ewma_vol(snap.prices["log_return"], lam=0.94)

    options = snap.options.copy()
    options = options[(options["open_interest"] >= min_open_interest) & (options["mid"] > 0)].copy()
    options = compute_implied_vols_from_mid(options, snap.spot, snap.risk_free_rate, snap.dividend_yield)

    iv_surface = build_implied_vol_surface(options)
    local_vol = calibrate_local_vol_surface(iv_surface, spot=snap.spot, r=snap.risk_free_rate, q=snap.dividend_yield)
    merton = calibrate_merton_parameters(options, spot=snap.spot, r=snap.risk_free_rate, q=snap.dividend_yield)

    options["bs_price"] = [
        black_scholes_price(
            S=snap.spot,
            K=float(row.K),
            T=float(row.ttm),
            r=snap.risk_free_rate,
            q=snap.dividend_yield,
            sigma=float(row.iv),
            option_type="call",
        )
        for row in options.itertuples(index=False)
    ]

    from .models import merton_jump_diffusion_price

    options["merton_price"] = [
        merton_jump_diffusion_price(
            S=snap.spot,
            K=float(row.K),
            T=float(row.ttm),
            r=snap.risk_free_rate,
            q=snap.dividend_yield,
            sigma=merton.sigma,
            lam=merton.lam,
            mu_j=merton.mu_j,
            sigma_j=merton.sigma_j,
            option_type="call",
        )
        for row in options.itertuples(index=False)
    ]

    options["local_vol_price"] = price_with_local_vol_proxy(
        options=options,
        local_vol=local_vol,
        surface=iv_surface,
        spot=snap.spot,
        r=snap.risk_free_rate,
        q=snap.dividend_yield,
    )

    rmse_bs, mae_bs = _error_metrics(options["mid"].to_numpy(), options["bs_price"].to_numpy())
    rmse_m, mae_m = _error_metrics(options["mid"].to_numpy(), options["merton_price"].to_numpy())
    rmse_l, mae_l = _error_metrics(options["mid"].to_numpy(), options["local_vol_price"].to_numpy())

    metrics = pd.DataFrame(
        {
            "model": ["Black-Scholes", "Merton Jump-Diffusion", "Dupire Local Vol (proxy)"],
            "rmse": [rmse_bs, rmse_m, rmse_l],
            "mae": [mae_bs, mae_m, mae_l],
        }
    )

    _plot_smile(options, symbol=symbol, save=save_plots)
    _plot_iv_surface(iv_surface, symbol=symbol, save=save_plots)
    _plot_error_heatmap(options, symbol=symbol, save=save_plots)

    return BacktestResult(metrics=metrics, options_scored=options)


def _plot_smile(options: pd.DataFrame, symbol: str, save: bool) -> None:
    sample_t = options["ttm"].quantile(0.5)
    slice_df = options.iloc[(options["ttm"] - sample_t).abs().argsort()[:60]].sort_values("K")

    plt.figure(figsize=(9, 5))
    plt.plot(slice_df["K"], slice_df["iv"], marker="o", linestyle="-", alpha=0.8)
    plt.title(f"{symbol} Volatility Smile (Near Median Maturity)")
    plt.xlabel("Strike")
    plt.ylabel("Implied Volatility")
    plt.grid(alpha=0.25)
    if save:
        plt.savefig(f"{symbol.lower()}_vol_smile.png", dpi=160, bbox_inches="tight")
    plt.show()


def _plot_iv_surface(surface, symbol: str, save: bool) -> None:
    k, t = np.meshgrid(surface.strikes, surface.maturities)

    fig = plt.figure(figsize=(10, 6))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot_surface(k, t, surface.iv_grid, cmap="viridis", linewidth=0, antialiased=True, alpha=0.95)
    ax.set_title(f"{symbol} Implied Volatility Surface")
    ax.set_xlabel("Strike")
    ax.set_ylabel("Maturity (Years)")
    ax.set_zlabel("Implied Vol")
    if save:
        plt.savefig(f"{symbol.lower()}_iv_surface.png", dpi=160, bbox_inches="tight")
    plt.show()


def _plot_error_heatmap(options: pd.DataFrame, symbol: str, save: bool) -> None:
    err = (options["merton_price"] - options["mid"]).abs()
    grid = options.assign(abs_error=err).pivot_table(index="ttm", columns="K", values="abs_error", aggfunc="mean")

    plt.figure(figsize=(11, 6))
    plt.imshow(grid.values, aspect="auto", origin="lower", cmap="magma")
    plt.colorbar(label="Absolute Pricing Error")
    plt.title(f"{symbol} Merton Pricing Error Heatmap")
    plt.xlabel("Strike Index")
    plt.ylabel("Maturity Index")
    if save:
        plt.savefig(f"{symbol.lower()}_pricing_error_heatmap.png", dpi=160, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    out = run_backtest(symbol="SPY", save_plots=False)
    print("Calibration & Pricing Metrics")
    print(out.metrics.to_string(index=False))
