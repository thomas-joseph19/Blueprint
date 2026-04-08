# Phase 7: Trade Logic Audit & Baseline Simulation - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Finalize and sign-off on the mechanical backtest engine (Milestone 1). This phase conducts a massive, 2-year simulation (2023-2024), verifies its absolute reproducibility via hashing, and conducts a 50-trade "Spot-Audit" to ensure the logic is 100% aligned with the strategy specification.
</domain>

<decisions>
## Implementation Decisions

### Audit & Verification
- **D-43: Golden Baseline Period (2023-2024).** Use this range to capture high-resolution baseline performance for "The Golden Model" before ML optimization.
- **D-44: 50-Trade Spot-Audit.** Identify 50 random setups (25 longs, 25 shorts) from the baseline run and generate a detailed "Logic Proof" for each to confirm correct SMT, Sweep, MSS, and OTE entry.
- **D-45: Reproducibility Hashing.** Implement a `SHA-256` hashing system for the `trades.parquet` outputs to verify that running the backtest on the same code and data produces bit-identical results.

### Institutional Sign-Off
- **D-46: Verification Report (M1).** Generate `BASELINE_M1_SIGNOFF.md` which summarizes:
  - **No Lookahead**: Confirmation that every trade was entered only AFTER the N=2 swing confirmation.
  - **Account Integrity**: Calculation check for point values, commissions, and max drawdown.
  - **SMT Accuracy**: Verification of the NQ/ES divergence trigger for the audit sample.

### Data & Comparison
- **D-47: Static Baseline Persistence.** Save the final metrics (Sharpe, Sortino, Drawdown) as a "Ground Truth" configuration for Milestone 2 comparison.

### the agent's Discretion
- **Sample Selection**: the agent decides the "Spread" of the 50-trade samples (e.g. distributed across different months/hours) to provide a representative audit.
- **Audit Logging**: Choice of audit log verbosity level.

</decisions>

<canonical_refs>
## Canonical References
- `C:\Users\thoma\Trading\Strategies\The Blueprint\.planning\ROADMAP.md` — Section REQ-M1-07 and Phase 7.
</canonical_refs>

<deferred>
## Deferred Ideas
- **Machine Learning**: Milestone 1 is now considered complete after this phase. Milestone 2 (Phase 8-12) will begin immediately after sign-off.
</deferred>
