# Phase 3: Liquidity Levels & Sweep Detection - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Implement the institutional liquidity tracking engine. This phase identifies "Draw on Liquidity" (DOL) zones (ONH/L, PDH/L, Sessions) and detects manipulation sweeps using "Wick-Through-Body-Reject" logic. This provides the primary "Setup Context" for the Golden Model signals.
</domain>

<decisions>
## Implementation Decisions

### Liquidity Level Mapping
- **D-16: EQH/EQL Detection.** Use a fixed-tick threshold (1-2 ticks for ES, 4-8 ticks for NQ) to identify equal highs/lows. 
- **D-17: Baseline Registry.** Track ONH, ONL, PDH, PDL, Asia H/L, and London H/L levels as the primary institutional reference points.
- **D-18: DST-Aware Sessions.** Map UTC timestamps to `America/New_York` to handle Daylight Savings Time (ET/EDT) for session boundary logic (e.g. Asia High end at 2:00 AM ET).

### Sweep Detection & Validation
- **D-19: Sweep Confirmation.** A valid sweep requires:
  1. Price wicking beyond the level by ≥ 1 tick.
  2. Price "recovering" (closing back on the original side) within the same candle OR a 1-3 candle window.
- **D-20: Level Consumption.** A level is considered "Broken" and removed from the active registry immediately after a valid sweep or a full body close through it.

### Data & Memory
- **D-21: Level History.** Store "SweepEvents" separately for backtest auditing, but remove the level from the "Active Scanner" once violated to prevent redundant signals.

### the agent's Discretion
- **Multi-Level Sweeps**: if multiple levels (e.g. ONH and PDH) are swept by the same wick, the agent decides how to group them into a single `SweepEvent`.

</decisions>

<canonical_refs>
## Canonical References
- `C:\Users\thoma\Trading\Strategies\The Blueprint\strategy_spec.txt` — Section 3 (Pre-Market Routine) and Section 3c (Draws on Liquidity).
</canonical_refs>

<deferred>
## Deferred Ideas
- **ML Threshold Optimization**: The fixed-tick EQH/EQL threshold is a baseline; Milestone 2 will explore dynamic, ML-optimized thresholds.
</deferred>
