"""
State schema shared across all nodes in the stock analysis LangGraph agent.

LangGraph passes a single state dict between nodes. Each node reads what it
needs and returns a partial dict of updates that get merged into the state.
"""

from __future__ import annotations

from typing import Any, Optional, TypedDict

import pandas as pd


class AgentState(TypedDict, total=False):
    # ---- input ----
    ticker: str  # raw user input, e.g. "aapl"

    # ---- populated by validate_ticker_node ----
    normalized_ticker: str  # upper-cased / stripped ticker

    # ---- populated by fetch_data_node ----
    price_data: pd.DataFrame  # OHLCV history, DatetimeIndex, ascending order
    data_source: str  # "yfinance" or "synthetic_fallback"

    # ---- populated by calculate_indicators_node ----
    indicators: dict[str, Any]
    # {
    #   "sma_10": float, "sma_20": float,
    #   "rsi_14": float,
    #   "last_close": float, "last_date": str,
    #   "sma_10_series": pd.Series, "sma_20_series": pd.Series, "rsi_series": pd.Series
    # }

    # ---- populated by generate_recommendation_node ----
    recommendation: dict[str, Any]
    # {"action": "BUY"|"HOLD"|"SELL", "score": int, "reasons": list[str]}

    # ---- populated by format_report_node ----
    report: str

    # ---- error handling (any node can set these) ----
    error: Optional[str]
    status: str  # "ok" | "error" -- used for conditional routing
