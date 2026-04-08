# Phase 2: Swing Detection & Zero-Bias Engine - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Implement a rolling, zero-bias Market Structure engine that identifies Swing Highs and Swing Lows with mandatory confirmation delay. This phase provides the structural foundation for the "Golden Model" by identifying the pivot points where liquidity resides.
</domain>

<decisions>
## Implementation Decisions

### Swing Detection Constants
- **D-10: Confirmation Delay (N=2).** A swing is only confirmed after 2 subsequent candles have printed lower highs (for Swing High) or higher lows (for Swing Low).
- **D-11: Zero-Bias Validation.** The confirmation point in the backtest must be the close of the Nth candle, not the swing candle itself.

### Structure & Invalidation
- **D-12: Wick vs. Body Distinction.** 
  - **Wick Violation (Liquidity Sweep):** Price wicks beyond a swing level but does not close.
  - **Body Close (MSS/BMS):** Price closes beyond a swing level, marking a market structure shift.
- **D-13: Lookback Window.** Maintain a rolling window of the last 500 bars for active swing detection. These active swings will be used for liquidity mapping in later phases.

### Data & Persistence
- **D-14: Swing Registry.** Create a `SwingRegistry` class to manage active, broken, and swept swings.
- **D-15: Persistent Logging.** Save detected swings to `output/swings_{run_id}.parquet` (or CSV) for cross-run auditing and visual verification.

### the agent's Discretion
- **Swing Strength**: the agent may implement a "strength" metric (e.g., bars since prior swing) if it helps in signal ranking later.
- **Storage Format**: Choice between Parquet or CSV for logs based on file size.

</decisions>

<canonical_refs>
## Canonical References
- `C:\Users\thoma\Trading\Strategies\The Blueprint\strategy_spec.txt` — Section 6f (MMXM Models) and 6g (SMT).
</canonical_refs>

<deferred>
## Deferred Ideas
- **ML Lookback Optimization**: The 500-bar window is a baseline; Milestone 2 will explore optimizing this via machine learning.
</deferred>
