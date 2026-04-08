# Phase 6 Research: Institutional Analytics & Visualization

## Standard Stack
- **Plotly**: Library of choice for interactive HTML-based trade audits.
- **NumPy/SciPy**: For probability distribution and downside risk (Sortino) calculations.

## Architecture Patterns
- **Path-Dependent EV**: Standard Mean P&L is insufficient for multi-target trades. EV must be modeled as a decision tree:
  - Branch 1: Stop hit at full risk.
  - Branch 2: TP1 hit, followed by BE on remainder.
  - Branch 3: TP1 and TP2 both hit.
- **Interactive Layers**: 
  - Trace 1: OHLC Candles.
  - Trace 2: SMT Markers (Annotations on ES/NQ divergence).
  - Trace 3: Entry/SL/TP lines.
  - Shapes: BPR (intersection) and IFVG (inversion) rectangles with 0.2 opacity.

## Institutional Metrics (Derivations)
- **Sortino Ratio**: $(Returns_{total} - MAR) / Downside\_Deviation$. 
  - *Downside Deviation* only considers the variance of negative returns (underperformance below the Minimum Acceptable Return).
- **Profit Factor**: Sum of Gross Gains / Sum of Gross Losses.
- **Recovery Factor**: Net Profit / Max Drawdown.
- **Average RR**: Actually achieved Reward-to-Risk ratio across all closed trades.

## Logic Audit (Dimension 8)
- **Trade-by-Trade Dashboard**: Each trade generates a unique `trade_id.html` file showing the exact candles, the liquidity level swept, the SMT divergence, and the execution fills. This is the ultimate "Ground Truth" for the 50-trade audit.

## Common Pitfalls
- **Annualization Errors**: Multiplicatively annualizing 1-minute returns can lead to astronomical/unrealistic numbers. Annualize daily returns instead for institutional consistency.
- **Lookback Peeking in Metrics**: Ensuring the Sharpe/Sortino is calculated on *closed* trades only.
- **Large Data Bloat**: Plotly HTML files can become massive (100MB+) if rendering thousands of candles. Use `range-slider` or limit the render to 200 candles before/after each trade.

## RESEARCH COMPLETE
