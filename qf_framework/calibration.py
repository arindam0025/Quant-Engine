"""Model calibration routines for Merton and local-vol structures."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from .models import black_scholes_price, merton_jump_diffusion_price
from .surface import SurfaceGrid, build_call_price_surface, dupire_local_vol_surface


@dataclass(slots=True)
class MertonCalibrationResult:
    """Calibrated Merton parameters and diagnostics."""

    sigma: float
    lam: float
    mu_j: float
    sigma_j: float
    residual_rmse: float


def calibrate_merton_parameters(
    options: pd.DataFrame,
    spot: float,
    r: float,
    q: float,
    initial: tuple[float, float, float, float] = (0.2, 0.5, -0.05, 0.2),
) -> MertonCalibrationResult:
    """Calibrate (sigma, lambda, mu_j, sigma_j) by minimizing call price errors."""
    sample = options.copy()
    sample = sample[(sample["mid"] > 0) & (sample["ttm"] > 0)].copy()
    if len(sample) < 20:
        raise ValueError("Insufficient option rows for robust Merton calibration.")

    K = sample["K"].to_numpy(float)
    T = sample["ttm"].to_numpy(float)
    market = sample["mid"].to_numpy(float)

    def residuals(params: np.ndarray) -> np.ndarray:
        sigma, lam, mu_j, sigma_j = params
        model = np.array(
            [
                merton_jump_diffusion_price(
                    S=spot,
                    K=float(k),
                    T=float(t),
                    r=r,
                    q=q,
                    sigma=float(sigma),
                    lam=float(lam),
                    mu_j=float(mu_j),
                    sigma_j=float(sigma_j),
                    option_type="call",
                )
                for k, t in zip(K, T)
            ]
        )
        return model - market

    result = least_squares(
        residuals,
        x0=np.asarray(initial, dtype=float),
        bounds=([0.01, 0.0, -1.0, 0.01], [2.0, 5.0, 1.0, 2.0]),
        max_nfev=500,
    )

    sigma, lam, mu_j, sigma_j = result.x
    rmse = float(np.sqrt(np.mean(result.fun**2)))

    return MertonCalibrationResult(
        sigma=float(sigma),
        lam=float(lam),
        mu_j=float(mu_j),
        sigma_j=float(sigma_j),
        residual_rmse=rmse,
    )


def calibrate_local_vol_surface(
    iv_surface: SurfaceGrid,
    spot: float,
    r: float,
    q: float,
) -> np.ndarray:
    """Produce a local-vol surface using Dupire equation from fitted call prices."""
    call_grid = build_call_price_surface(iv_surface, spot=spot, r=r, q=q)
    return dupire_local_vol_surface(surface=iv_surface, call_grid=call_grid)


def price_with_local_vol_proxy(
    options: pd.DataFrame,
    local_vol: np.ndarray,
    surface: SurfaceGrid,
    spot: float,
    r: float,
    q: float,
) -> np.ndarray:
    """Proxy local-vol pricing by mapping each (K,T) to nearest local vol and using BS."""
    strikes = surface.strikes
    maturities = surface.maturities

    prices = []
    for row in options.itertuples(index=False):
        k_idx = int(np.argmin(np.abs(strikes - float(row.K))))
        t_idx = int(np.argmin(np.abs(maturities - float(row.ttm))))
        sigma_loc = float(local_vol[t_idx, k_idx])
        prices.append(
            black_scholes_price(
                S=spot,
                K=float(row.K),
                T=float(row.ttm),
                r=r,
                q=q,
                sigma=sigma_loc,
                option_type="call",
            )
        )

    return np.asarray(prices, dtype=float)
