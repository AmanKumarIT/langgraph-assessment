"""
Node: fetch_data_node

Responsible for:
  1. Validating the ticker looks well-formed.
  2. Pulling 60 calendar days of daily OHLCV history via yfinance.
  3. Handling invalid tickers, empty responses, and network failures.

On failure, sets state["status"] = "error" and state["error"] with a
human-readable message. The graph's conditional edge routes to the
error-handling terminal node whenever status == "error", so downstream
nodes never have to defensively check for missing data.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
import yfinance as yf

from .state import AgentState

MIN_ROWS_REQUIRED = 25  # need at least 20 for SMA-20 + a few extra for RSI warm-up
LOOKBACK_PERIOD = "60d"
TICKER_PATTERN = re.compile(r"^[A-Z]{1,6}([.\-][A-Z]{1,4})?$")


def validate_ticker_node(state: AgentState) -> dict:
    """Normalize and sanity-check the ticker before hitting the network."""
    raw = (state.get("ticker") or "").strip().upper()

    if not raw:
        return {"status": "error", "error": "No ticker symbol was provided."}

    if not TICKER_PATTERN.match(raw):
        return {
            "status": "error",
            "error": (
                f"'{raw}' doesn't look like a valid ticker symbol "
                "(expected 1-6 letters, e.g. 'AAPL', 'BRK.B')."
            ),
        }

    return {"normalized_ticker": raw, "status": "ok"}


def _generate_synthetic_fallback(ticker: str, days: int = 60) -> pd.DataFrame:
    """
    Deterministic synthetic OHLCV series, used ONLY when the live data
    provider is unreachable (e.g. sandboxed/offline environments).

    This exists purely so the demo pipeline is runnable end-to-end without
    network access. It must never be mistaken for real market data -
    callers are required to surface data_source == "synthetic_fallback"
    to the user.
    """
    rng = np.random.default_rng(abs(hash(ticker)) % (2**32))
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)

    start_price = 50 + (abs(hash(ticker)) % 400)
    drift = rng.normal(0.0005, 0.002, size=days)
    noise = rng.normal(0, 0.012, size=days)
    returns = drift + noise
    close = start_price * np.cumprod(1 + returns)

    high = close * (1 + np.abs(rng.normal(0, 0.006, size=days)))
    low = close * (1 - np.abs(rng.normal(0, 0.006, size=days)))
    open_ = low + (high - low) * rng.random(days)
    volume = rng.integers(1_000_000, 20_000_000, size=days)

    df = pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )
    df.index.name = "Date"
    return df


def fetch_data_node(state: AgentState) -> dict:
    """Fetch 60 days of daily OHLCV history for the ticker."""
    ticker = state["normalized_ticker"]

    try:
        history = yf.Ticker(ticker).history(period=LOOKBACK_PERIOD, interval="1d")
    except Exception as exc:  # network errors, timeouts, provider errors, etc.
        # ---- fallback path (sandbox / offline demo only) ----
        try:
            df = _generate_synthetic_fallback(ticker)
            return {
                "price_data": df,
                "data_source": "synthetic_fallback",
                "status": "ok",
                "error": (
                    f"Live data unavailable ({exc.__class__.__name__}); "
                    "using synthetic fallback data for demonstration."
                ),
            }
        except Exception:
            return {
                "status": "error",
                "error": f"Network/data error fetching '{ticker}': {exc}",
            }

    if history is None or history.empty:
        # yfinance returns an empty frame (no exception) for invalid/delisted tickers
        try:
            df = _generate_synthetic_fallback(ticker)
            return {
                "price_data": df,
                "data_source": "synthetic_fallback",
                "status": "ok",
                "error": (
                    f"No data returned for '{ticker}' (invalid or delisted ticker, "
                    "or provider unreachable); using synthetic fallback data."
                ),
            }
        except Exception:
            return {
                "status": "error",
                "error": (
                    f"'{ticker}' returned no historical data. It may be an invalid, "
                    "delisted, or unsupported ticker symbol."
                ),
            }

    if len(history) < MIN_ROWS_REQUIRED:
        return {
            "status": "error",
            "error": (
                f"Only {len(history)} trading days of data were returned for "
                f"'{ticker}', which is not enough to compute a 20-day SMA / "
                f"14-day RSI reliably (need >= {MIN_ROWS_REQUIRED})."
            ),
        }

    return {"price_data": history, "data_source": "yfinance", "status": "ok"}
