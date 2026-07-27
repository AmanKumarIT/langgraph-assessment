"""
Node: calculate_indicators_node

Computes:
  - SMA(10): simple moving average of Close over the trailing 10 sessions
  - SMA(20): simple moving average of Close over the trailing 20 sessions
  - RSI(14): Relative Strength Index using Wilder's smoothing method,
             the standard convention (matches TradingView / most brokers)

All calculations use only the 'Close' column and are computed with pandas,
no external TA library, so the math is fully transparent and testable.
"""

from __future__ import annotations

import pandas as pd

from .state import AgentState


def calculate_sma(close: pd.Series, window: int) -> pd.Series:
    """Simple moving average over `window` periods."""
    return close.rolling(window=window, min_periods=window).mean()


def calculate_rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """
    Relative Strength Index using Wilder's smoothing (exponential average
    with alpha = 1/window), which is the original and most widely-used
    RSI formulation.

    RSI = 100 - (100 / (1 + RS))
    RS  = average gain / average loss over `window` periods
    """
    delta = close.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    # Wilder's smoothing == EMA with alpha = 1/window, adjust=False
    avg_gain = gain.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, pd.NA)
    rsi = 100 - (100 / (1 + rs))

    # When avg_loss is 0 (all gains), RSI is defined as 100
    rsi = rsi.where(avg_loss != 0, 100.0)
    return rsi


def calculate_indicators_node(state: AgentState) -> dict:
    """Attach SMA-10, SMA-20, and RSI-14 (plus their full series) to state."""
    df = state["price_data"]
    close = df["Close"]

    sma_10_series = calculate_sma(close, 10)
    sma_20_series = calculate_sma(close, 20)
    rsi_series = calculate_rsi(close, 14)

    latest = df.index[-1]

    indicators = {
        "last_close": round(float(close.iloc[-1]), 2),
        "last_date": latest.strftime("%Y-%m-%d"),
        "sma_10": round(float(sma_10_series.iloc[-1]), 2),
        "sma_20": round(float(sma_20_series.iloc[-1]), 2),
        "rsi_14": round(float(rsi_series.iloc[-1]), 2),
        "sma_10_series": sma_10_series,
        "sma_20_series": sma_20_series,
        "rsi_series": rsi_series,
    }

    return {"indicators": indicators, "status": "ok"}
