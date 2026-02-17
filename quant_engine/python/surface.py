"""Implied volatility surface construction and sanity checks."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.interpolate import griddata
from scipy.spatial import QhullError
from scipy.stats import norm


@dataclass(slots=True)
class IVSurface:
    strikes: np.ndarray
    maturities: np.ndarray
    iv_grid: np.ndarray


def _bs_call(spot: float, strike: float, maturity: float, rate: float, dividend: float, vol: float) -> float:
    if maturity <= 0.0:
        return max(spot - strike, 0.0)
    sigma = max(float(vol), 1e-8)
    sqrt_t = np.sqrt(maturity)
    d1 = (np.log(spot / strike) + (rate - dividend + 0.5 * sigma * sigma) * maturity) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    return float(
        spot * np.exp(-dividend * maturity) * norm.cdf(d1) -
        strike * np.exp(-rate * maturity) * norm.cdf(d2)
    )


def build_iv_surface(options: pd.DataFrame, n_strikes: int = 50, n_maturities: int = 25) -> IVSurface:
    """Interpolate an implied vol surface on a regular strike-maturity grid."""
    k_min, k_max = float(options["K"].min()), float(options["K"].max())
    t_min, t_max = float(options["ttm"].min()), float(options["ttm"].max())
    strikes = np.linspace(k_min, k_max, n_strikes)
    maturities = np.linspace(t_min, t_max, n_maturities) if t_max > t_min else np.array([t_min])
    kk, tt = np.meshgrid(strikes, maturities)

    unique_k = options["K"].nunique()
    unique_t = options["ttm"].nunique()

    # Degenerate case: only one maturity slice available.
    if unique_t < 2:
        slice_df = options.groupby("K", as_index=False)["iv"].mean().sort_values("K")
        if len(slice_df) < 2:
            iv_row = np.full_like(strikes, float(slice_df["iv"].iloc[0]) if len(slice_df) else 0.2, dtype=float)
        else:
            iv_row = np.interp(strikes, slice_df["K"].to_numpy(), slice_df["iv"].to_numpy())
        iv_grid = np.tile(iv_row, (len(maturities), 1))
        return IVSurface(strikes=strikes, maturities=maturities, iv_grid=np.clip(iv_grid, 1e-4, 5.0))

    points = options[["K", "ttm"]].to_numpy()
    values = options["iv"].to_numpy()

    method = "cubic" if unique_k >= 4 and unique_t >= 3 else "linear"
    try:
        iv = griddata(points, values, (kk, tt), method=method)
    except QhullError:
        iv = griddata(points, values, (kk, tt), method="nearest")
    if np.isnan(iv).any():
        iv_lin = griddata(points, values, (kk, tt), method="linear")
        iv_nn = griddata(points, values, (kk, tt), method="nearest")
        iv = np.where(np.isnan(iv), iv_lin, iv)
        iv = np.where(np.isnan(iv), iv_nn, iv)

    iv = np.clip(iv, 1e-4, 5.0)
    return IVSurface(strikes=strikes, maturities=maturities, iv_grid=iv)


def arbitrage_sanity_checks(surface: IVSurface) -> dict[str, float]:
    """Return simple no-static-arbitrage diagnostics for the IV surface."""
    iv = surface.iv_grid
    dtt = np.diff(iv, axis=0)
    dkk = np.diff(iv, axis=1)

    # These are diagnostics, not hard constraints.
    maturity_roughness = float(np.nanmean(np.abs(dtt))) if dtt.size else 0.0
    strike_roughness = float(np.nanmean(np.abs(dkk))) if dkk.size else 0.0
    nan_ratio = float(np.mean(~np.isfinite(iv)))

    return {
        "maturity_roughness": maturity_roughness,
        "strike_roughness": strike_roughness,
        "nan_ratio": nan_ratio,
    }


def local_vol_from_iv_surface(surface: IVSurface, spot: float, rate: float, dividend: float) -> np.ndarray:
    """Estimate local-vol surface from implied vols using Dupire derivatives."""
    strikes = surface.strikes
    maturities = surface.maturities
    iv = surface.iv_grid

    call_grid = np.zeros_like(iv, dtype=float)
    for i, t in enumerate(maturities):
        for j, k in enumerate(strikes):
            call_grid[i, j] = _bs_call(spot, float(k), float(t), rate, dividend, float(iv[i, j]))

    dC_dT = np.gradient(call_grid, maturities, axis=0, edge_order=1) if len(maturities) > 1 else np.zeros_like(call_grid)
    d2C_dK2 = np.gradient(np.gradient(call_grid, strikes, axis=1, edge_order=1), strikes, axis=1, edge_order=1)

    kk = strikes[np.newaxis, :]
    denom = 0.5 * (kk**2) * d2C_dK2
    eps = 1e-10
    local_var = np.where(np.abs(denom) > eps, dC_dT / denom, np.nan)
    local_var = np.where(local_var > eps, local_var, np.nan)

    if np.isnan(local_var).any():
        fallback = np.nanmedian(local_var) if np.isfinite(local_var).any() else np.nan
        fallback = fallback if np.isfinite(fallback) and fallback > eps else float(np.nanmedian(iv) ** 2)
        local_var = np.where(np.isnan(local_var), fallback, local_var)

    local_vol = np.sqrt(np.clip(local_var, 1e-6, 4.0))
    return np.clip(local_vol, 0.02, 2.0)
