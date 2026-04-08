# Phase 2 Research: Swing Detection Logic

## Standard Stack
- **Polars**: For pre-calculating swing masks using vectorized `shift` operations.
- **Python Dataclasses**: For structured memory of active swings.

## Architecture Patterns
- **Confirmed-at Pattern**: Swings are only added to the registry at the *close* of the confirmation candle (T+2 for a 5-candle model).
- **Registry Pruning**: Maintains exactly the last 500 bars of confirmed structural data.
- **State Transition Machine**: Swings transition from `ACTIVE` -> `SWEPT` (wick) or `ACTIVE` -> `BROKEN` (body close).

## Swing Identification Logic (N=2 Confirmation)
- **Swing High**: `High[i-2]` is a Swing High if:
  - `High[i-2] > High[i-4]`
  - `High[i-2] > High[i-3]`
  - `High[i-2] > High[i-1]`
  - `High[i-2] > High[i]`
- **Confirmed at**: Index `i` close. 
- **Zero-Bias Check**: At index `i`, the engine only knows the swing at price $P_{i-2}$ exists *after* candle `i` completes.

## Wick-Sweep vs. Body-Close
- **Liquidity Sweep (Wick)**:
  - Bearish: `Current_High > Level` AND `Current_Close < Level`.
  - Bullish: `Current_Low < Level` AND `Current_Close > Level`.
- **Market Structure Shift (Body Close)**:
  - Bearish: `Current_Close < Level`.
  - Bullish: `Current_Close > Level`.

## Common Pitfalls
- **Premature Confirmation**: Counting a swing before the right-side candles have closed.
- **Memory Saturation**: Storing every minor fluctuation instead of confirmed ICT pivots.
- **Index Offsets**: Off-by-one errors in $T-N$ calculations leading to lookahead leaks.

## RESEARCH COMPLETE
