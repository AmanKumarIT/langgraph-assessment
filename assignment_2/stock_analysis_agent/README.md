# Stock Analysis Agent (LangGraph)

A small LangGraph agent that takes a stock ticker, pulls 60 days of daily
price history via `yfinance`, computes SMA-10, SMA-20, and RSI-14, and
returns a BUY / HOLD / SELL recommendation with a formatted report.

## Folder structure

```
stock_analysis_agent/
├── README.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── state.py          # AgentState TypedDict (shared graph state)
│   ├── data_fetcher.py    # validate_ticker_node, fetch_data_node
│   ├── indicators.py      # calculate_indicators_node + SMA/RSI math
│   ├── recommender.py     # generate_recommendation_node + scoring logic
│   ├── report.py          # format_report_node, error_report_node
│   └── graph.py           # builds & compiles the StateGraph
├── notebooks/
│   └── stock_analysis_demo.ipynb
└── tests/
    └── test_indicators.py # unit tests for the math + scoring
```

## Architecture

```
START
  │
  ▼
validate_ticker ──(error)──► error_report ──► END
  │ (ok)
  ▼
fetch_data ────────(error)──► error_report ──► END
  │ (ok)
  ▼
calculate_indicators
  │
  ▼
generate_recommendation
  │
  ▼
format_report ──► END
```

Every node returns a partial state update including `status: "ok"|"error"`.
Two conditional edges (after ticker validation and after data fetch) check
that flag and short-circuit to a single `error_report` terminal node, so the
indicator/recommendation/report nodes never need defensive null-checking.

## Nodes

| Node | Responsibility |
|---|---|
| `validate_ticker_node` | Strips/upper-cases input, regex-validates ticker shape |
| `fetch_data_node` | Calls `yfinance.Ticker(ticker).history(period="60d")`; handles empty responses, network exceptions, and insufficient history |
| `calculate_indicators_node` | Computes SMA-10, SMA-20, RSI-14 (Wilder's smoothing) from `Close` |
| `generate_recommendation_node` | Point-based scoring combining trend (SMA crossover) + momentum (RSI) into BUY/HOLD/SELL |
| `format_report_node` | Renders a clean text report |
| `error_report_node` | Terminal node for any failure path |

## Recommendation logic

Two signals are scored and summed:

**Trend (SMA-10 vs SMA-20):** +1 if SMA-10 > SMA-20 (bullish), -1 if below (bearish), 0 if equal.

**Momentum (RSI-14):**
- RSI < 30 (oversold) → **+2**
- RSI > 70 (overbought) → **-2**
- 30 ≤ RSI < 45 → +1
- 55 < RSI ≤ 70 → -1
- 45 ≤ RSI ≤ 55 → 0 (neutral)

**Final mapping:** score ≥ 2 → **BUY**, score ≤ -2 → **SELL**, otherwise **HOLD**.

RSI extremes are weighted more heavily than the trend signal since they're
the more common short-term timing indicator, but a strong call still
generally requires the two signals to agree.

## Error handling

- Empty/whitespace ticker, or a ticker that doesn't match the expected
  shape (1-6 letters, optional `.`/`-` suffix like `BRK.B`) → validation
  error before any network call.
- Network/provider exceptions from `yfinance`, or a ticker that returns an
  empty history (invalid/delisted symbol) → caught and reported; see
  **Offline/sandboxed environments** below.
- Fewer than 25 trading days returned → reported as insufficient data
  (SMA-20/RSI-14 wouldn't be reliable).

## Offline / sandboxed environments

If `yfinance` cannot reach Yahoo Finance (no network, or a locked-down
sandbox), `fetch_data_node` falls back to a **clearly-labeled synthetic
data generator** so the rest of the pipeline can still be demonstrated.
The final report always states `Data source: yfinance` or
`Data source: synthetic_fallback`, and prints a visible warning banner in
the synthetic case. On a machine with normal internet access, real data
is used automatically — nothing needs to change.

## Usage

```python
from src.graph import analyze_stock

result = analyze_stock("AAPL")
print(result["report"])
```

## Running tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v
```
