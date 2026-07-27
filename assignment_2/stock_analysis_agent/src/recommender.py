"""
Node: generate_recommendation_node

Recommendation logic (documented explicitly so it's auditable):

A point-based scoring system combines two signals:

1. Trend signal (SMA-10 vs SMA-20)
   - SMA-10 > SMA-20  -> short-term momentum is above the medium-term trend
     (bullish crossover regime)          => +1 point
   - SMA-10 < SMA-20  -> bearish regime  => -1 point
   - SMA-10 == SMA-20                    =>  0 points

2. Momentum/overbought-oversold signal (RSI-14)
   - RSI < 30   (oversold)        => +2 points  (strong buy signal)
   - RSI > 70   (overbought)      => -2 points  (strong sell signal)
   - 30 <= RSI < 45 (soft bullish) => +1 point
   - 55 < RSI <= 70 (soft bearish) => -1 point
   - 45 <= RSI <= 55 (neutral)     =>  0 points

Total score maps to an action:
   score >= 2   -> BUY
   score <= -2  -> SELL
   else         -> HOLD

This gives RSI extremes (which are the more reliable short-term timing
signal) more weight than the SMA trend alone, while still requiring
some agreement between the two signals before issuing a strong call.
"""

from __future__ import annotations

from .state import AgentState

BUY_THRESHOLD = 2
SELL_THRESHOLD = -2

RSI_OVERSOLD = 30
RSI_SOFT_BULLISH_MAX = 45
RSI_SOFT_BEARISH_MIN = 55
RSI_OVERBOUGHT = 70


def generate_recommendation_node(state: AgentState) -> dict:
    ind = state["indicators"]
    sma_10, sma_20, rsi = ind["sma_10"], ind["sma_20"], ind["rsi_14"]

    score = 0
    reasons: list[str] = []

    # --- trend signal ---
    if sma_10 > sma_20:
        score += 1
        reasons.append(
            f"SMA-10 (${sma_10}) is above SMA-20 (${sma_20}): short-term "
            "momentum is trending above the medium-term trend (bullish)."
        )
    elif sma_10 < sma_20:
        score -= 1
        reasons.append(
            f"SMA-10 (${sma_10}) is below SMA-20 (${sma_20}): short-term "
            "momentum is trending below the medium-term trend (bearish)."
        )
    else:
        reasons.append(f"SMA-10 equals SMA-20 (${sma_10}): no clear trend signal.")

    # --- RSI signal ---
    if rsi < RSI_OVERSOLD:
        score += 2
        reasons.append(f"RSI-14 is {rsi} (< {RSI_OVERSOLD}): oversold, potential rebound.")
    elif rsi > RSI_OVERBOUGHT:
        score -= 2
        reasons.append(f"RSI-14 is {rsi} (> {RSI_OVERBOUGHT}): overbought, pullback risk.")
    elif rsi < RSI_SOFT_BULLISH_MAX:
        score += 1
        reasons.append(f"RSI-14 is {rsi}: on the lower/bullish side of neutral.")
    elif rsi > RSI_SOFT_BEARISH_MIN:
        score -= 1
        reasons.append(f"RSI-14 is {rsi}: on the higher/bearish side of neutral.")
    else:
        reasons.append(f"RSI-14 is {rsi}: neutral zone, no strong signal.")

    if score >= BUY_THRESHOLD:
        action = "BUY"
    elif score <= SELL_THRESHOLD:
        action = "SELL"
    else:
        action = "HOLD"

    return {
        "recommendation": {"action": action, "score": score, "reasons": reasons},
        "status": "ok",
    }
