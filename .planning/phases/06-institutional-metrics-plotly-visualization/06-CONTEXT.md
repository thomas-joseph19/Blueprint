# Phase 6: Institutional Metrics & Plotly Visualization - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Deliver an institutional-grade performance analytics suite and interactive visualization engine. This phase transforms raw backtest data into professional reports (Sharpe, Sortino, Max DD) and high-fidelity, per-trade Plotly charts for visual auditing.
</domain>

<decisions>
## Implementation Decisions

### Performance Analytics
- **D-36: Full Metric Suite.** Calculate:
  - **Core**: Net P&L, Win Rate (%), Loss Rate (%), Num Trades, Num Wins/Losses.
  - **Risk/Reward**: Avg Win ($), Avg Loss ($), Average Risk-to-Reward (RR), Expected Value (EV).
  - **Institutional**: Sharpe Ratio (Annualized/Un-annualized), Sortino Ratio, Max Drawdown (%).
- **D-37: Computation Basis.** Calculate all metrics on a **per-trade basis** using realized results.
- **D-38: Annualization.** Use 252 trading days for annualizing Sharpe and Sortino ratios but provide a toggle/option in the report to see un-annualized values.

### Visual Auditing
- **D-39: Per-Trade Interactive Charts.** Generate a standalone HTML file via Plotly for **every trade** taken in the backtest (saved to `output/plots/trade_{id}.html`).
- **D-40: Plotly Layers.** Every trade chart MUST include:
  - **1m Candlesticks** for NQ (Main).
  - **Overlay Mini-Chart**: High-resolution divergence of ES vs NQ (for SMT audit).
  - **Execution Markers**: Precise Entry, SL, TP1, and TP2 points with price labels.
  - **Structural Annotations**: Highlights for the swept Liquidity Level and identified Structural Swings.
  - **Zone Overlays**: Rectangular fills for the **FVG** and **BPR** zones that triggered the signal.

### Reporting Engine
- **D-41: Summary Report.** Generate a comprehensive `SUMMARY_{run_id}.json` and a human-readable `REPORT_{run_id}.md` after every backtest pass.
- **D-42: Equity Curve.** Export the realized equity curve as a separate Plotly CSV/Chart for the overall run.

### the agent's Discretion
- **Styling**: the agent has discretion over the "Modern Dark" aesthetic for Plotly charts (e.g. matching institutional trading platforms).
- **Chart Window**: the agent decides the padding around the trade (e.g. 1 hour before entry, 30 mins after exit) to provide sufficient context.

</decisions>

<canonical_refs>
## Canonical References
- `C:\Users\thoma\Trading\Strategies\The Blueprint\.planning\PROJECT.md` — Section REQ-M1-07 and REQ-M1-08.
</canonical_refs>

<deferred>
## Deferred Ideas
- **Streaming Dashboard**: Milestone 2 will explore a real-time web dashboard for large-scale Monte Carlo analysis.
</deferred>
