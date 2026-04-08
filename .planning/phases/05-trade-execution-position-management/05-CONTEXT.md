# Phase 5: Trade Execution & Position Management - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary
Implement the trade execution engine and position state machine. This phase handles limit order lifecycle, risk management (SL, TP, BE), and trailing stops on 1-min candles for NQ futures.
</domain>

<decisions>
## Implementation Decisions

### Order Handling
- **D-28: Limit Order Engine.** Use "Touch-is-Fill" logic for backtest simplicity. 
- **D-29: Asset Scope (NQ Only).** The execution engine trades only NQ. ES data is used exclusively for SMT and structural context.
- **D-30: Position Concurrency.** Allow multiple concurrent NQ positions if valid signals are generated.

### Position Management
- **D-31: Multi-TP Scaling.** Split every position into two contracts/halves (50/50 split).
- **D-32: Break-Even (BE) Trigger.** Move SL to Entry + 1 tick (to cover commission) immediately after TP1 (1.0 RR) is hit.
- **D-33: Trailing Stop Logic.** Trail the remaining half (TP2) based on the **most recent 1-minute structural swing point** (from Phase 2).

### Risk & Cost Model
- **D-34: Configurable Fees.** Commissions and slippage must be user-configurable in `src/config.py`. 
  - *Baseline*: $2.50 per side commission, 1-tick slippage per fill.
- **D-35: Account State.** Maintain an `Account` object to track realized and unrealized P&L, cumulative drawdowns, and margin usage.

### the agent's Discretion
- **Partial Fills**: Not required for this phase (assume fill-all-or-none based on touch).
- **State Transitions**: Choice of state machine architecture (e.g. `PENDING`, `ACTIVE`, `TP1_HIT`, `CLOSED`).

</decisions>

<canonical_refs>
## Canonical References
- `C:\Users\thoma\Trading\Strategies\The Blueprint\strategy_spec.txt` — Section 4 (Implementation Rules) and Section 5 (Exit Rules).
</canonical_refs>

<deferred>
## Deferred Ideas
- **Execution Jitter**: Milestone 2 will introduce stochastic "Reality-First" jitter for fill delays.
</deferred>
