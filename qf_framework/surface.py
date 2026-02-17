"""Volatility surface construction and Dupire local volatility utilities."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.interpolate import griddata

from .models import black_scholes_price, implied_volatility


@dataclass(slots=True)
class SurfaceGrid:
    """Regular grid representation of an implied-volatility surface."""

    strikes: np.ndarray
    maturities: np.ndarray
    iv_grid: np.ndarray


def compute_implied_vols_from_mid(
    options: pd.DataFrame,
    spot: float,
    r: float,
    q: float,
) -> pd.DataFrame:
    """Fill missing implied volatilities via numerical inversion on mid prices."""
    df = options.copy()
    needs_iv = df["iv"].isna() | (df["iv"] <= 0)

    if needs_iv.any():
        imp = []
        for row in df.loc[needs_iv].itertuples(index=False):
            imp.append(
                implied_volatility(
                    market_price=float(row.mid),
                    S=spot,
                    K=float(row.K),
                    T=float(row.ttm),
                    r=r,
                    q=q,
                    option_type="call",
                )
            )
        df.loc[needs_iv, "iv"] = imp

    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["iv", "K", "ttm"])
    df = df[df["iv"] > 0].copy()
    return df


def build_implied_vol_surface(
    options: pd.DataFrame,
    strike_points: int = 40,
    maturity_points: int = 20,
) -> SurfaceGrid:
    """Interpolate a full implied-vol surface on a regular strike-maturity grid."""
    strikes = np.linspace(options["K"].min(), options["K"].max(), strike_points)
    maturities = np.linspace(options["ttm"].min(), options["ttm"].max(), maturity_points)
    kk, tt = np.meshgrid(strikes, maturities)

    points = options[["K", "ttm"]].to_numpy()
    values = options["iv"].to_numpy()

    iv_grid = griddata(points, values, (kk, tt), method="cubic")
    if np.isnan(iv_grid).any():
        iv_linear = griddata(points, values, (kk, tt), method="linear")
        iv_nearest = griddata(points, values, (kk, tt), method="nearest")
        iv_grid = np.where(np.isnan(iv_grid), iv_linear, iv_grid)
        iv_grid = np.where(np.isnan(iv_grid), iv_nearest, iv_grid)

    iv_grid = np.clip(iv_grid, 1e-4, 5.0)
    return SurfaceGrid(strikes=strikes, maturities=maturities, iv_grid=iv_grid)


def build_call_price_surface(
    surface: SurfaceGrid,
    spot: float,
    r: float,
    q: float,
) -> np.ndarray:
    """Convert implied-vol surface into a call-price grid."""
    call_grid = np.zeros_like(surface.iv_grid)
    for i, ttm in enumerate(surface.maturities):
        for j, strike in enumerate(surface.strikes):
            call_grid[i, j] = black_scholes_price(
                S=spot,
                K=float(strike),
                T=float(ttm),
                r=r,
                q=q,
                sigma=float(surface.iv_grid[i, j]),
                option_type="call",
            )
    return call_grid


def dupire_local_vol_surface(surface: SurfaceGrid, call_grid: np.ndarray) -> np.ndarray:
    """Estimate local volatility using Dupire's formula from call prices C(K,T)."""
    K = surface.strikes
    T = surface.maturities

    dC_dT = np.gradient(call_grid, T, axis=0, edge_order=1)
    d2C_dK2 = np.gradient(np.gradient(call_grid, K, axis=1, edge_order=1), K, axis=1, edge_order=1)

    kk = K[np.newaxis, :]
    denom = 0.5 * (kk**2) * d2C_dK2
    eps = 1e-12
    local_var = np.where(np.abs(denom) > eps, dC_dT / denom, np.nan)
    local_var = np.where(local_var > eps, local_var, np.nan)

    if np.isnan(local_var).any():
        fallback = np.nanmedian(local_var)
        fallback = fallback if np.isfinite(fallback) and fallback > eps else 0.04
        local_var = np.where(np.isnan(local_var), fallback, local_var)

    local_vol = np.sqrt(np.clip(local_var, eps, 25.0))
    return local_vol
