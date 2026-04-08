# Phase 5 Research: Execution & Position Management

## Standard Stack
- **Integer Arithmetic**: Use Ticks (Price / 0.25) for all internal P&L and calculation logic to prevent floating-point drift.
- **State Machine**: For managing complex multi-target orders (TP1, TP2, BE).

## Architecture Patterns
- **High-Fidelity "Touch-is-Fill"**: 
  - A Limit Buy is only filled if `Low < LimitPrice`. If `Low == LimitPrice`, we assume we are at the back of the queue and did not get filled.
- **Unit Split Pattern**: Treat each trade as an array of `PositionUnit` objects, each with its own TP but shared SL.
- **Collision Priority**: If a 1-minute candle contains both the SL and TP price levels, the STOP is assumed to have been hit first (Conservative/Institutional standard).

## Risk Management Logic
- **Breakeven (BE) Trigger**: Once TP1 is hit, the SL for all remaining units is moved to `Entry + 1 tick` (to cover fees).
- **Structural Trailing**: SL is moved only when a new Swing Point is confirmed (N+2 candles later).
- **Session Liquidation**: All positions must be force-closed at 16:59 ET before the CME maintenance hour.

## Precision P&L Formula
- **NQ Result**: $(ExitTicks - EntryTicks) \times 0.25 \times 20.00 \times Contracts$
- **Fees**: Fixed $2.50 per side ($5.00 round trip) per contract.

## Common Pitfalls
- **Gap Skips**: Orders placed at a level that is "gapped over" must be filled at the opening price of the next candle (Slippage).
- **Double Counting**: Ensuring TP1 units are deducted from the active margin calculation once hit.
- **Midnight DST**: Forgetting that session liquidation times change relative to UTC during DST transitions.

## RESEARCH COMPLETE
