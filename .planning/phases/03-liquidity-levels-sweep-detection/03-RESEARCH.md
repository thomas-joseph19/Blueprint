# Phase 3 Research: Liquidity Mapping & Session Logic

## Standard Stack
- **pytz**: Mandatory for `America/New_York` DST mapping with historical precision.
- **Polars**: For vectorized session assignment and OHLCV aggregation.

## Architecture Patterns
- **Trading Day ID**: A logical grouping that starts at 18:00 ET (Asia Open) and ends at 17:00 ET (NY Close) the following day. This captures the complete 23-hour futures cycle.
- **Level Locking**: 
  - PDH/L: Locked at 18:00 ET.
  - ONH/L: Locked at 08:30 ET (NY Open).
- **Tick-Based Tolerance**: EQH/EQL should use a relative point difference (e.g., 0.50 for NQ) rather than absolute equality to account for institutional order clusters.

## Session Definitions (ET)
- **Asia**: 18:00 (T-1) to 02:00
- **London**: 02:00 to 08:00
- **NY (Morning)**: 08:30 to 12:00 (Lunch)
- **NY (Afternoon)**: 13:30 to 16:00
- **Silver Bullet**: 10:00 to 11:00 (Typical ICT window)

## EQH/EQL Algorithm
- **Cluster Detection**: When a new Swing High is confirmed, check against the last N Highs. If `abs(h1 - h2) <= tolerance`, mark the level as a high-probability liquidity pool (EQH).

## Common Pitfalls
- **Incorrect Day Breaks**: Counting 00:00 as the start of the day instead of the 18:00 CME open.
- **DST Jumps**: Fixed time offsets will fail twice a year. Use `pytz` localization.
- **Duplicate Sweeps**: If a level is swept but price stays near it, ensure only the *first* valid sweep event is triggered for signal generation.

## RESEARCH COMPLETE
