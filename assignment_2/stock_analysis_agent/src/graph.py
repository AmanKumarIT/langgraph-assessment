"""
Graph assembly for the stock analysis agent.

Architecture
------------

    START
      |
      v
  validate_ticker ----(error)----> error_report --> END
      |(ok)
      v
  fetch_data ----------(error)----> error_report --> END
      |(ok)
      v
  calculate_indicators
      |
      v
  generate_recommendation
      |
      v
  format_report
      |
      v
     END

Every node returns a partial state update, including status="ok" or
status="error". Two conditional edges check `status` after the nodes that
can fail (ticker validation, data fetch) and short-circuit straight to a
single error-report terminal node, so downstream nodes (indicators,
recommendation, formatting) can assume clean, present data.
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from .data_fetcher import fetch_data_node, validate_ticker_node
from .indicators import calculate_indicators_node
from .recommender import generate_recommendation_node
from .report import error_report_node, format_report_node
from .state import AgentState


def _route_on_status(state: AgentState) -> str:
    """Shared conditional-edge function: branch to 'error' or 'ok'."""
    return "error" if state.get("status") == "error" else "ok"


def build_graph():
    """Construct and compile the LangGraph StateGraph for stock analysis."""
    graph = StateGraph(AgentState)

    # -- register nodes --
    graph.add_node("validate_ticker", validate_ticker_node)
    graph.add_node("fetch_data", fetch_data_node)
    graph.add_node("calculate_indicators", calculate_indicators_node)
    graph.add_node("generate_recommendation", generate_recommendation_node)
    graph.add_node("format_report", format_report_node)
    graph.add_node("error_report", error_report_node)

    # -- entry point --
    graph.set_entry_point("validate_ticker")

    # -- validate_ticker branches on status --
    graph.add_conditional_edges(
        "validate_ticker",
        _route_on_status,
        {"ok": "fetch_data", "error": "error_report"},
    )

    # -- fetch_data branches on status --
    graph.add_conditional_edges(
        "fetch_data",
        _route_on_status,
        {"ok": "calculate_indicators", "error": "error_report"},
    )

    # -- happy path is linear from here --
    graph.add_edge("calculate_indicators", "generate_recommendation")
    graph.add_edge("generate_recommendation", "format_report")
    graph.add_edge("format_report", END)
    graph.add_edge("error_report", END)

    return graph.compile()


def analyze_stock(ticker: str) -> AgentState:
    """
    Convenience wrapper: run the compiled graph for a single ticker and
    return the final state dict.

    Example
    -------
    >>> result = analyze_stock("AAPL")
    >>> print(result["report"])
    """
    app = build_graph()
    initial_state: AgentState = {"ticker": ticker}
    return app.invoke(initial_state)
