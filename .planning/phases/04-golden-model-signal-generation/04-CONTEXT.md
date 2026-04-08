# Phase 4: Golden Model Signal Generation - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Implement the confluence scoring engine and signal generator. This phase takes the structural context (swings, sweeps, levels) and converts it into actionable trade setups (Entry, SL, TP) based on the "Golden Model" ruleset.
</domain>

<decisions>
## Implementation Decisions

### Displacement & Trigger
- **D-22: Displacement Logic.** Define displacement as a body close above/below a prior minor swing (Market Structure Shift - MSS) occurring within 10 candles after a valid sweep.
- **D-23: FVG & BPR Detection.** 
  - **FVG:** A 3-candle gap where Candle 1 and 3 bodies/wicks do not overlap.
  - **BPR:** Marked when a current displacement FVG overlaps (even partially) with a prior opposing FVG.

### Retracement & Entry
- **D-24: OTE Anchor.** Measure the Fibonacci retracement (70.5% - 79%) from the **Sweep Extreme** (Level 0) to the **Displacement High/Low** (Level 1).
- **D-25: Retrace Expiry.** A signal is invalidated if price does not return to the OTE zone within **60 minutes (60 candles)** from the displacement high/low.

### Confluence Scoring (M1 Baseline)
- **D-26: Scoring Matrix.** Every setup starts with a baseline and adds points:
  - **SMT Divergence (NQ vs ES)**: +2.0
  - **Institutional Level Sweep (PDH/L, ONH/L, Session H/L)**: +1.5
  - **Minor Structural Swing Sweep**: +1.0
  - **BPR / Inversion FVG Presence**: +1.0
  - **HTF Trend/Bias Alignment**: +1.0
  - **OTE Zone Hit**: +0.5
- **D-27: Threshold.** Minimum Confluence Score for a valid V1 setup is **4.0**.

### the agent's Discretion
- **Multi-Level Scoring**: if multiple levels are swept, the agent decides if scoring should be additive or use the max of the levels.
- **Precision**: 0.5 point increments for scoring.

</decisions>

<canonical_refs>
## Canonical References
- `C:\Users\thoma\Trading\Strategies\The Blueprint\strategy_spec.txt` — Section 4 (Implementation Rules) and Section 6.
</canonical_refs>

<deferred>
## Deferred Ideas
- **Dynamic Weighting**: Milestone 2 will replace the manual scoring matrix (D-26) with ML-derived feature weights.
</deferred>
