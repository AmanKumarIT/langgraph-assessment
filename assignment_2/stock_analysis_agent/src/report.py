"""
Nodes: format_report_node, error_report_node

Produce a clean, human-readable text report as the final artifact of the
graph run. Kept as plain text (not print statements) so callers can log,
display, or export it however they like.
"""

from __future__ import annotations

from .state import AgentState

_WIDTH = 60


def _rule(char: str = "-") -> str:
    return char * _WIDTH


def format_report_node(state: AgentState) -> dict:
    ticker = state["normalized_ticker"]
    ind = state["indicators"]
    rec = state["recommendation"]
    source = state.get("data_source", "unknown")

    action_banner = {
        "BUY": "\U0001F7E2 BUY",
        "HOLD": "\U0001F7E1 HOLD",
        "SELL": "\U0001F534 SELL",
    }[rec["action"]]

    lines = []
    lines.append(_rule("="))
    lines.append(f"STOCK ANALYSIS REPORT: {ticker}")
    lines.append(_rule("="))
    lines.append(f"As of: {ind['last_date']}")
    lines.append(f"Data source: {source}")
    if source != "yfinance":
        lines.append(
            "  \u26A0 NOTE: live data was unavailable; figures below are "
            "SYNTHETIC and for demonstration only."
        )
    lines.append("")
    lines.append("PRICE")
    lines.append(_rule())
    lines.append(f"  Last Close        : ${ind['last_close']:,.2f}")
    lines.append("")
    lines.append("TECHNICAL INDICATORS")
    lines.append(_rule())
    lines.append(f"  SMA (10-day)       : ${ind['sma_10']:,.2f}")
    lines.append(f"  SMA (20-day)       : ${ind['sma_20']:,.2f}")
    lines.append(f"  RSI (14-day)       : {ind['rsi_14']:,.2f}")
    lines.append("")
    lines.append("RECOMMENDATION")
    lines.append(_rule())
    lines.append(f"  Action             : {action_banner}")
    lines.append(f"  Signal Score       : {rec['score']:+d}")
    lines.append("")
    lines.append("  Rationale:")
    for reason in rec["reasons"]:
        lines.append(f"    - {reason}")
    lines.append(_rule("="))

    report = "\n".join(lines)
    return {"report": report, "status": "ok"}


def error_report_node(state: AgentState) -> dict:
    """Terminal node reached whenever any upstream node sets status='error'."""
    ticker = state.get("ticker", "?")
    error = state.get("error", "Unknown error.")

    lines = [
        _rule("="),
        "STOCK ANALYSIS REPORT: ERROR",
        _rule("="),
        f"Requested ticker : {ticker}",
        f"Error            : {error}",
        _rule("="),
    ]
    return {"report": "\n".join(lines)}
