"""Data access and preprocessing utilities for option pricing workflows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

try:
    import yfinance as yf
except ImportError as exc:  # pragma: no cover
    raise ImportError("Install yfinance to fetch market data: pip install yfinance") from exc


TRADING_DAYS = 252


@dataclass(slots=True)
class MarketSnapshot:
    """Container for spot, historical prices, and an options chain."""

    symbol: str
    spot: float
    risk_free_rate: float
    dividend_yield: float
    prices: pd.DataFrame
    options: pd.DataFrame


def fetch_price_history(symbol: str, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
    """Fetch OHLCV history from Yahoo Finance.

    Returns a DataFrame indexed by timestamp with at least `Close` and `log_return`.
    """
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period=period, interval=interval, auto_adjust=True)
    if hist.empty:
        raise ValueError(f"No historical prices returned for {symbol}.")

    hist = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
    hist["log_return"] = np.log(hist["Close"]).diff()
    hist = hist.dropna(subset=["log_return"])
    return hist


def fetch_options_chain(symbol: str, max_maturities: int | None = None) -> pd.DataFrame:
    """Fetch full call options chain across listed expiries from Yahoo Finance."""
    ticker = yf.Ticker(symbol)
    expiries: Iterable[str] = ticker.options
    if not expiries:
        raise ValueError(f"No options expiries available for {symbol}.")

    if max_maturities is not None:
        expiries = list(expiries)[:max_maturities]

    frames: list[pd.DataFrame] = []
    # Use a tz-naive date to avoid naive/aware subtraction issues in pandas.
    now = pd.Timestamp.now().normalize().tz_localize(None)

    for expiry in expiries:
        chain = ticker.option_chain(expiry)
        calls = chain.calls.copy()
        if calls.empty:
            continue

        expiry_dt = pd.to_datetime(expiry).tz_localize(None)
        ttm = max((expiry_dt - now).days / 365.0, 1.0 / 365.0)
        calls["expiry"] = expiry_dt
        calls["ttm"] = ttm
        frames.append(calls)

    if not frames:
        raise ValueError(f"No call option rows returned for {symbol}.")

    options = pd.concat(frames, ignore_index=True)
    options = options.rename(
        columns={
            "strike": "K",
            "lastPrice": "last",
            "bid": "bid",
            "ask": "ask",
            "impliedVolatility": "iv",
            "openInterest": "open_interest",
            "volume": "volume",
        }
    )

    options["mid"] = np.where(
        (options["bid"] > 0) & (options["ask"] > 0),
        0.5 * (options["bid"] + options["ask"]),
        options["last"],
    )
    options = options.dropna(subset=["K", "ttm", "mid"]).copy()
    return options


def rolling_historical_vol(log_returns: pd.Series, window: int = 20) -> pd.Series:
    """Compute annualized rolling historical volatility."""
    return log_returns.rolling(window=window).std() * np.sqrt(TRADING_DAYS)


def ewma_vol(log_returns: pd.Series, lam: float = 0.94) -> pd.Series:
    """Compute annualized EWMA volatility sequence."""
    if log_returns.empty:
        return log_returns

    var = np.zeros(len(log_returns), dtype=float)
    var[0] = float(log_returns.iloc[0] ** 2)

    for i in range(1, len(log_returns)):
        var[i] = lam * var[i - 1] + (1.0 - lam) * float(log_returns.iloc[i] ** 2)

    return pd.Series(np.sqrt(var) * np.sqrt(TRADING_DAYS), index=log_returns.index, name="ewma_vol")


def get_market_snapshot(
    symbol: str = "SPY",
    period: str = "2y",
    interval: str = "1d",
    risk_free_rate: float = 0.045,
    dividend_yield: float = 0.0,
    max_maturities: int | None = 12,
) -> MarketSnapshot:
    """Collect history and options chain into a single object."""
    prices = fetch_price_history(symbol=symbol, period=period, interval=interval)
    options = fetch_options_chain(symbol=symbol, max_maturities=max_maturities)
    spot = float(prices["Close"].iloc[-1])

    return MarketSnapshot(
        symbol=symbol,
        spot=spot,
        risk_free_rate=risk_free_rate,
        dividend_yield=dividend_yield,
        prices=prices,
        options=options,
    )
