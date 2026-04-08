# Phase 7 Research: Logic Audit & Simulation Baseline

## Standard Stack
- **Polars**: Principal engine for vectorized 1-min data processing.
- **hashlib**: Implementation of SHA-256 result fingerprinting.

## Architecture Patterns
- **Pre-Calculation Layer**: indicators and confluences for the entire 2-year window (700k+ rows) are calculated upfront in Polars for speed.
- **Discrete Event Engine**: The execution orchestrator iterates through a pre-calculated "Signal Mask" and only triggers the deep position-management simulation when a confluence threshold is met.
- **Handoff Artifacts**: 
  - `BASELINE_REPORT.md`: Executive summary.
  - `AUDIT_LOG.json`: Machine-readable ground truth.
  - `TRADE_CARDS.md`: Human-readable logic audit.

## Reproducibility Protocol
- **Deterministic Sort**: `df.sort(["entry_timestamp", "symbol"])`.
- **Serialization**: Convert trades to JSON strings with 8-decimal float precision.
- **Hash Generation**: `hashlib.sha256(data).hexdigest()`. This ensures that any logic change, no matter how small, results in a different "Fingerprint".

## Lookahead Invariance Test
- **Protocol**: 
  1. Detect a signal at index $T$.
  2. Modify `OHLCV` for all indices $> T$ to random values.
  3. Re-run detection at index $T$.
  4. If the signal changes, lookahead bias is present.

## Common Pitfalls
- **Memory Pressure**: Attempting to keep thousands of `Position` objects in a non-optimized list. Use `__slots__` or simple Numpy arrays for storing trade objects.
- **Sync Drift**: Mismatched indices between pre-calculated indicators and the execution loop.
- **Float Rounding**: Minute differences in ATR calculations across versions of libraries. Solved by the "Integer Tick" mapping.

## RESEARCH COMPLETE
