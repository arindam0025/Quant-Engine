"""Data ingestion and volatility preprocessing for US equity options."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

try:
    import yfinance as yf
except ImportError as exc:  # pragma: no cover
    raise ImportError("Install yfinance: pip install yfinance") from exc

TRADING_DAYS = 252


@dataclass(slots=True)
class MarketData:
    """Container for cleaned spot history and options data."""

    symbol: str
    spot: float
    prices: pd.DataFrame
    options: pd.DataFrame


def _bs_price(spot: float, strike: float, maturity: float, rate: float, dividend: float, vol: float) -> float:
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


def implied_vol(price: float, spot: float, strike: float, maturity: float, rate: float, dividend: float) -> float:
    if price <= 0.0 or maturity <= 0.0:
        return np.nan

    def f(sig: float) -> float:
        return _bs_price(spot, strike, maturity, rate, dividend, sig) - price

    try:
        return float(brentq(f, 1e-4, 5.0, maxiter=200))
    except ValueError:
        return np.nan


def fetch_market_data(
    symbol: str = "SPY",
    period: str = "2y",
    max_maturities: int = 8,
    min_open_interest: int = 50,
    min_volume: int = 1,
    risk_free_rate: float = 0.045,
    dividend_yield: float = 0.0,
) -> MarketData:
    """Fetch and clean spot/option chain data from Yahoo Finance."""
    ticker = yf.Ticker(symbol)

    prices = ticker.history(period=period, interval="1d", auto_adjust=True)
    prices = prices[["Open", "High", "Low", "Close", "Volume"]].dropna().copy()
    if prices.empty:
        raise ValueError(f"No historical data for {symbol}.")

    prices["log_return"] = np.log(prices["Close"]).diff()
    prices["rolling_hv_20"] = prices["log_return"].rolling(20).std() * np.sqrt(TRADING_DAYS)

    ewma_var = np.zeros(len(prices), dtype=float)
    lr = prices["log_return"].fillna(0.0).to_numpy()
    if len(lr) > 0:
        ewma_var[0] = lr[0] * lr[0]
    for i in range(1, len(lr)):
        ewma_var[i] = 0.94 * ewma_var[i - 1] + 0.06 * (lr[i] * lr[i])
    prices["ewma_hv"] = np.sqrt(ewma_var) * np.sqrt(TRADING_DAYS)

    spot = float(prices["Close"].iloc[-1])
    expiries = list(ticker.options)[:max_maturities]
    now = pd.Timestamp.now().normalize().tz_localize(None)

    chunks: list[pd.DataFrame] = []
    for expiry in expiries:
        calls = ticker.option_chain(expiry).calls.copy()
        if calls.empty:
            continue

        expiry_dt = pd.to_datetime(expiry).tz_localize(None)
        ttm = max((expiry_dt - now).days / 365.0, 1.0 / 365.0)

        calls = calls.rename(
            columns={
                "strike": "K",
                "lastPrice": "last",
                "openInterest": "open_interest",
            }
        )
        calls["ttm"] = ttm
        calls["mid"] = np.where(
            (calls["bid"] > 0) & (calls["ask"] > 0),
            0.5 * (calls["bid"] + calls["ask"]),
            calls["last"],
        )
        chunks.append(calls)

    if not chunks:
        raise ValueError(f"No option chain rows for {symbol}.")

    options = pd.concat(chunks, ignore_index=True)
    options = options[(options["open_interest"] >= min_open_interest) & (options["volume"] >= min_volume)]
    options = options[(options["mid"] > 0.0) & (options["ttm"] > 0.0) & (options["K"] > 0.0)]
    options = options.dropna(subset=["K", "ttm", "mid"]).copy()

    options["iv"] = options["impliedVolatility"].where(options["impliedVolatility"] > 0.0, np.nan)
    mask = options["iv"].isna()
    if mask.any():
        options.loc[mask, "iv"] = [
            implied_vol(float(r.mid), spot, float(r.K), float(r.ttm), risk_free_rate, dividend_yield)
            for r in options.loc[mask].itertuples(index=False)
        ]

    options = options.replace([np.inf, -np.inf], np.nan).dropna(subset=["iv"]).copy()
    options = options[(options["iv"] > 0.0) & (options["iv"] < 5.0)]

    return MarketData(symbol=symbol, spot=spot, prices=prices, options=options)
