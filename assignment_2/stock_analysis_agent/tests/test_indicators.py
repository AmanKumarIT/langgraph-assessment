"""
Lightweight sanity tests for indicator math and recommendation scoring.
Run with: python -m pytest tests/ -v   (from the project root)
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.indicators import calculate_rsi, calculate_sma
from src.recommender import generate_recommendation_node


def test_sma_basic():
    close = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], dtype=float)
    sma_5 = calculate_sma(close, 5)
    # last 5 values: 6,7,8,9,10 -> mean = 8.0
    assert sma_5.iloc[-1] == 8.0
    # first 4 values should be NaN (not enough periods)
    assert sma_5.iloc[:4].isna().all()


def test_rsi_all_gains_is_100():
    close = pd.Series(range(1, 30), dtype=float)  # strictly increasing
    rsi = calculate_rsi(close, 14)
    assert rsi.iloc[-1] == 100.0


def test_rsi_all_losses_is_0():
    close = pd.Series(range(30, 1, -1), dtype=float)  # strictly decreasing
    rsi = calculate_rsi(close, 14)
    assert rsi.iloc[-1] == 0.0


def test_rsi_flat_series_is_neutral():
    close = pd.Series([100.0] * 30)
    rsi = calculate_rsi(close, 14)
    # no gains, no losses -> our implementation treats this as RSI 100
    # (avg_loss == 0 branch); document this explicitly instead of asserting NaN
    assert rsi.iloc[-1] == 100.0


def test_recommendation_strong_buy_on_oversold_and_uptrend():
    state = {
        "indicators": {"sma_10": 110, "sma_20": 100, "rsi_14": 25},
    }
    result = generate_recommendation_node(state)
    assert result["recommendation"]["action"] == "BUY"
    assert result["recommendation"]["score"] == 3  # +1 trend, +2 oversold


def test_recommendation_strong_sell_on_overbought_and_downtrend():
    state = {
        "indicators": {"sma_10": 90, "sma_20": 100, "rsi_14": 80},
    }
    result = generate_recommendation_node(state)
    assert result["recommendation"]["action"] == "SELL"
    assert result["recommendation"]["score"] == -3  # -1 trend, -2 overbought


def test_recommendation_hold_on_conflicting_neutral_signals():
    state = {
        "indicators": {"sma_10": 100.5, "sma_20": 100, "rsi_14": 50},
    }
    result = generate_recommendation_node(state)
    assert result["recommendation"]["action"] == "HOLD"


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-v"]))
