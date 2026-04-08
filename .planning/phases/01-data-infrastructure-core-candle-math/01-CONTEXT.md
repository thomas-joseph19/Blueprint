# Phase 1: Data Infrastructure & Core Candle Math - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Deliver a robust data loading pipeline for 1-minute ES/NQ OHLCV and implement a pure-math indicator engine. This phase sets the foundation for the entire backtest by ensuring clean, synchronized, and non-biased data.
</domain>

<decisions>
## Implementation Decisions

### Data Sources
- **D-01: Multi-Instrument Syncing.** Load both ES and NQ but align them to their shared date range (starting 2014-01-02 based on `1Min_ES.parquet`).
- **D-02: Normalization.** Map ES columns (`Date`, `Open`, `High`, `Low`, `Close`, `Volume`) to the unified system format (`timestamp`, `open`, `high`, `low`, `close`, `volume`). Drop the `Symbol` column in ES.
- **D-03: Sampling.** Both datasets are 1-min OHLCV. Use them as the base "tape" for the backtest engine.

### Memory & Processing Strategy
- **D-04: Chunked Iterator.** Use a 500-day (trading day) sliding window or similar chunked iterator to load data in manageable blocks. This handles the 8-10M total rows without saturating RAM.
- **D-05: Zero Lookahead.** The iterator must only return the current candle and its history. No peek-ahead for math calculations (e.g. SMA/ATR must be computed iteratively or from the history buffer).

### Timezone & Computation
- **D-06: Internal UTC.** Conduct all timestamp math and storage in UTC for computational simplicity.
- **D-07: Localized Mapping.** The strategy logic (Sessions, Power Hour) will map UTC timestamps to US/Eastern (ET) to ensure correct trading window alignment.

### Indicator Engine
- **D-08: Pure Math Implementation.** Build math functions (ATR, RSI, etc.) using native Python/Numpy to ensure absolute control over calculation logic and avoid dependency on complex, vectorized black boxes that could hide lookahead bias.
- **D-09: Documentation.** Create `MANIFESTO.md` in `src/docs/` or similar to explicitly document the mathematical derivations for each hand-made indicator.

### the agent's Discretion
- **Precision**: the agent has discretion over floating point precision (64-bit float default).
- **Chunk Size**: the agent decides the precise candle-count for the iterator chunks based on system efficiency.

</decisions>

<canonical_refs>
## Canonical References

### Strategy Specification
- `C:\Users\thoma\Trading\Strategies\The Blueprint\strategy_spec.txt` — The "Golden Model" rulebook.

### Build Blueprint
- Provided in original prompt: "ML-Enhanced Trading Strategy Backtest Engine: Build Blueprint".
</canonical_refs>

<deferred>
## Deferred Ideas
- **Historical Gap Filling**: For now, skip pre-2014 NQ data if matching ES data is not found. Keep as a backlog item for future expansion.
</deferred>

<status>
Ready for planning Phase 1.
</status>
