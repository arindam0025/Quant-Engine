"""Pricing models and implied volatility utilities."""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm

OptionType = Literal["call", "put"]


def _d1_d2(S: float, K: float, T: float, r: float, q: float, sigma: float) -> tuple[float, float]:
    if T <= 0.0 or sigma <= 0.0:
        raise ValueError("T and sigma must be positive for Black-Scholes.")

    vol_t = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / vol_t
    d2 = d1 - vol_t
    return d1, d2


def black_scholes_price(
    S: float,
    K: float,
    T: float,
    q: float,
    r: float,
    sigma: float,
    option_type: OptionType = "call",
) -> float:
    """Price a European option under Black-Scholes."""
    if T <= 0.0:
        intrinsic = max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0)
        return float(intrinsic)

    d1, d2 = _d1_d2(S=S, K=K, T=T, r=r, q=q, sigma=sigma)
    disc_r = math.exp(-r * T)
    disc_q = math.exp(-q * T)

    if option_type == "call":
        return float(S * disc_q * norm.cdf(d1) - K * disc_r * norm.cdf(d2))
    return float(K * disc_r * norm.cdf(-d2) - S * disc_q * norm.cdf(-d1))


def implied_volatility(
    market_price: float,
    S: float,
    K: float,
    T: float,
    r: float,
    q: float,
    option_type: OptionType = "call",
    lower: float = 1e-4,
    upper: float = 5.0,
) -> float:
    """Numerically invert Black-Scholes to compute implied volatility."""
    if market_price <= 0.0:
        return np.nan

    def objective(sig: float) -> float:
        return black_scholes_price(S=S, K=K, T=T, r=r, q=q, sigma=sig, option_type=option_type) - market_price

    try:
        return float(brentq(objective, lower, upper, maxiter=200))
    except ValueError:
        return np.nan


def merton_jump_diffusion_price(
    S: float,
    K: float,
    T: float,
    r: float,
    q: float,
    sigma: float,
    lam: float,
    mu_j: float,
    sigma_j: float,
    option_type: OptionType = "call",
    max_terms: int = 50,
) -> float:
    """Price European option under Merton jump-diffusion using Poisson mixture."""
    if T <= 0.0:
        return black_scholes_price(S, K, T, r, q, sigma, option_type)

    kappa = math.exp(mu_j + 0.5 * sigma_j**2) - 1.0
    lambda_t = lam * T
    price = 0.0

    for n in range(max_terms):
        pois_w = math.exp(-lambda_t) * (lambda_t**n) / math.factorial(n)
        sigma_n_sq = sigma**2 + (n * sigma_j**2) / T
        sigma_n = math.sqrt(max(sigma_n_sq, 1e-12))
        r_n = r - lam * kappa + (n * mu_j) / T
        bs_n = black_scholes_price(S=S, K=K, T=T, r=r_n, q=q, sigma=sigma_n, option_type=option_type)
        price += pois_w * bs_n

    return float(price)


def batch_black_scholes(
    S: float,
    K: np.ndarray,
    T: np.ndarray,
    r: float,
    q: float,
    sigma: np.ndarray,
    option_type: OptionType = "call",
) -> np.ndarray:
    """Vectorized Black-Scholes wrapper for aligned arrays."""
    vec_func = np.vectorize(black_scholes_price)
    return vec_func(S, K, T, r, q, sigma, option_type)
