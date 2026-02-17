"""Backtesting and performance benchmarking for hybrid Python/C++ pricing."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm

from .data import fetch_market_data
from .surface import IVSurface, arbitrage_sanity_checks, build_iv_surface, local_vol_from_iv_surface

try:
    from . import quant_pricers as qp
except ImportError:
    try:
        import quant_pricers as qp
    except ImportError:
        qp = None


@dataclass(slots=True)
class BenchmarkResult:
    metrics: pd.DataFrame
    timings_ms: pd.DataFrame
    scored_options: pd.DataFrame


def _bs_py(spot: float, strike: float, maturity: float, rate: float, dividend: float, vol: float) -> float:
    if maturity <= 0.0:
        return max(spot - strike, 0.0)
    sigma = max(vol, 1e-12)
    sqrt_t = np.sqrt(maturity)
    d1 = (np.log(spot / strike) + (rate - dividend + 0.5 * sigma * sigma) * maturity) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    return float(
        spot * np.exp(-dividend * maturity) * norm.cdf(d1) -
        strike * np.exp(-rate * maturity) * norm.cdf(d2)
    )


def _merton_py(
    spot: float,
    strike: float,
    maturity: float,
    rate: float,
    dividend: float,
    sigma: float,
    lam: float,
    mu_j: float,
    sigma_j: float,
    max_terms: int = 40,
) -> float:
    if maturity <= 0.0:
        return _bs_py(spot, strike, maturity, rate, dividend, sigma)
    kappa = np.exp(mu_j + 0.5 * sigma_j * sigma_j) - 1.0
    lam_t = lam * maturity
    out = 0.0
    for n in range(max_terms):
        w = np.exp(-lam_t) * (lam_t**n) / math.factorial(n)
        sigma_n = np.sqrt(max(sigma * sigma + (n * sigma_j * sigma_j) / maturity, 1e-12))
        r_n = rate - lam * kappa + (n * mu_j) / maturity
        out += w * _bs_py(spot, strike, maturity, r_n, dividend, sigma_n)
    return float(out)


def _error_metrics(actual: np.ndarray, pred: np.ndarray) -> tuple[float, float]:
    mask = np.isfinite(actual) & np.isfinite(pred)
    if not np.any(mask):
        return float("nan"), float("nan")
    actual = actual[mask]
    pred = pred[mask]
    diff = pred - actual
    return float(np.sqrt(np.mean(diff**2))), float(np.mean(np.abs(diff)))


def run_backtest(
    symbol: str = "SPY",
    risk_free_rate: float = 0.045,
    dividend_yield: float = 0.0,
    max_maturities: int = 6,
    min_open_interest: int = 50,
    sample_size: int = 250,
    show_plots: bool = True,
) -> BenchmarkResult:
    if qp is None:
        raise ImportError("quant_pricers module not found. Build C++ extension first.")

    market = fetch_market_data(
        symbol=symbol,
        max_maturities=max_maturities,
        min_open_interest=min_open_interest,
        risk_free_rate=risk_free_rate,
        dividend_yield=dividend_yield,
    )

    options = market.options[["K", "ttm", "mid", "iv"]].copy()
    options = options.sort_values(["ttm", "K"]).reset_index(drop=True)
    if len(options) > sample_size:
        options = options.sample(sample_size, random_state=42).sort_values(["ttm", "K"]).reset_index(drop=True)

    spot = market.spot
    K = options["K"].to_numpy(float)
    T = options["ttm"].to_numpy(float)
    mid = options["mid"].to_numpy(float)
    iv = options["iv"].to_numpy(float)

    surface = build_iv_surface(options)
    sanity = arbitrage_sanity_checks(surface)
    local_vol_surface = local_vol_from_iv_surface(surface, spot=spot, rate=risk_free_rate, dividend=dividend_yield)

    # Python BS benchmark
    t0 = time.perf_counter()
    bs_py = np.array([_bs_py(spot, k, t, risk_free_rate, dividend_yield, s) for k, t, s in zip(K, T, iv)])
    t_bs_py = (time.perf_counter() - t0) * 1000.0

    # C++ BS benchmark
    t0 = time.perf_counter()
    bs_cpp = np.array(
        qp.black_scholes_price_batch(
            spot,
            K.tolist(),
            T.tolist(),
            risk_free_rate,
            dividend_yield,
            iv.tolist(),
            True,
        )
    )
    t_bs_cpp = (time.perf_counter() - t0) * 1000.0

    # C++ calibration for Merton jump parameters
    sigma_base = float(np.nanmedian(iv))
    calib_df = options.copy()
    calib_df["mny"] = calib_df["K"] / spot
    calib_df = calib_df[(calib_df["mny"] >= 0.85) & (calib_df["mny"] <= 1.15) & (calib_df["ttm"] >= 0.03)]
    if len(calib_df) < 30:
        calib_df = options.copy()

    K_cal = calib_df["K"].to_numpy(float)
    T_cal = calib_df["ttm"].to_numpy(float)
    mid_cal = calib_df["mid"].to_numpy(float)

    calib = qp.calibrate_merton_nls(
        spot,
        K_cal.tolist(),
        T_cal.tolist(),
        mid_cal.tolist(),
        risk_free_rate,
        dividend_yield,
        sigma_base,
        0.2,
        -0.03,
        0.15,
        25,
        40,
    )

    # Python Merton benchmark
    t0 = time.perf_counter()
    merton_py = np.array(
        [
            _merton_py(
                spot,
                k,
                t,
                risk_free_rate,
                dividend_yield,
                sigma_base,
                calib.lambda_,
                calib.mu_j,
                calib.sigma_j,
            )
            for k, t in zip(K, T)
        ]
    )
    t_m_py = (time.perf_counter() - t0) * 1000.0

    # C++ Merton benchmark
    t0 = time.perf_counter()
    merton_cpp = np.array(
        qp.merton_price_series_batch(
            spot,
            K.tolist(),
            T.tolist(),
            risk_free_rate,
            dividend_yield,
            sigma_base,
            calib.lambda_,
            calib.mu_j,
            calib.sigma_j,
            True,
            40,
        )
    )
    t_m_cpp = (time.perf_counter() - t0) * 1000.0

    unique_t = options["ttm"].nunique()
    if unique_t >= 3 and len(options) >= 80:
        lv_flat = local_vol_surface.ravel(order="C").tolist()
        t0 = time.perf_counter()
        lv_cpp = np.array(
            [
                qp.dupire_price_cn(
                    spot,
                    float(k),
                    float(t),
                    risk_free_rate,
                    dividend_yield,
                    float(surface.strikes.min()),
                    float(surface.strikes.max()),
                    120,
                    120,
                    surface.strikes.tolist(),
                    surface.maturities.tolist(),
                    lv_flat,
                    True,
                    2.0,
                )
                for k, t in zip(K, T)
            ]
        )
        t_lv_cpp = (time.perf_counter() - t0) * 1000.0
    else:
        lv_cpp = np.full_like(mid, np.nan)
        t_lv_cpp = float("nan")

    options["bs_python"] = bs_py
    options["bs_cpp"] = bs_cpp
    options["merton_python"] = merton_py
    options["merton_cpp"] = merton_cpp
    options["local_vol_cpp"] = lv_cpp

    metrics = pd.DataFrame(
        [
            ("Black-Scholes Python",) + _error_metrics(mid, bs_py),
            ("Black-Scholes C++",) + _error_metrics(mid, bs_cpp),
            ("Merton Python",) + _error_metrics(mid, merton_py),
            ("Merton C++",) + _error_metrics(mid, merton_cpp),
            ("Local Vol PDE C++",) + _error_metrics(mid, lv_cpp),
        ],
        columns=["model", "rmse", "mae"],
    )

    timings = pd.DataFrame(
        [
            ("Black-Scholes Python", t_bs_py),
            ("Black-Scholes C++", t_bs_cpp),
            ("Merton Python", t_m_py),
            ("Merton C++", t_m_cpp),
            ("Local Vol PDE C++", t_lv_cpp),
        ],
        columns=["engine", "time_ms"],
    )

    if show_plots:
        _plot_smile(options, symbol)
        _plot_surface(surface, symbol)
        _plot_error_heatmap(options, symbol)

    print("Surface sanity diagnostics:", sanity)
    if unique_t < 3:
        print("Local-vol pricing skipped: need >=3 distinct maturities for stable Dupire calibration.")
    print(
        "Calibrated Merton params:",
        {"lambda": calib.lambda_, "mu_j": calib.mu_j, "sigma_j": calib.sigma_j, "rmse": calib.rmse},
    )

    return BenchmarkResult(metrics=metrics, timings_ms=timings, scored_options=options)


def _plot_smile(options: pd.DataFrame, symbol: str) -> None:
    t_mid = options["ttm"].median()
    sl = options.iloc[(options["ttm"] - t_mid).abs().argsort()[:60]].sort_values("K")

    plt.figure(figsize=(9, 5))
    plt.plot(sl["K"], sl["iv"], "o-", linewidth=1.2)
    plt.title(f"{symbol} Volatility Smile")
    plt.xlabel("Strike")
    plt.ylabel("Implied Vol")
    plt.grid(alpha=0.3)
    plt.show()


def _plot_surface(surface: IVSurface, symbol: str) -> None:
    k, t = np.meshgrid(surface.strikes, surface.maturities)

    fig = plt.figure(figsize=(10, 6))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot_surface(k, t, surface.iv_grid, cmap="viridis", linewidth=0)
    ax.set_title(f"{symbol} Implied Vol Surface")
    ax.set_xlabel("Strike")
    ax.set_ylabel("Maturity (Y)")
    ax.set_zlabel("IV")
    plt.show()


def _plot_error_heatmap(options: pd.DataFrame, symbol: str) -> None:
    err = (options["merton_cpp"] - options["mid"]).abs()
    grid = options.assign(abs_error=err).pivot_table(index="ttm", columns="K", values="abs_error", aggfunc="mean")

    plt.figure(figsize=(10, 6))
    plt.imshow(grid.values, aspect="auto", origin="lower", cmap="magma")
    plt.colorbar(label="Absolute Error")
    plt.title(f"{symbol} Merton C++ Pricing Error Heatmap")
    plt.xlabel("Strike Index")
    plt.ylabel("Maturity Index")
    plt.show()
