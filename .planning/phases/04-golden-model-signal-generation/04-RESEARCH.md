# Phase 4 Research: Signal Generation & Confluence Logic

## Standard Stack
- **NumPy**: For high-speed overlapping zone calculations (BPR/IFVG).
- **Polars**: For multi-instrument (NQ/ES) signal alignment.

## Architecture Patterns
- **Triple-Confirm Logic**: Sweep -> Displacement -> Retrace. A signal is only valid if all three stages occur in sequence within a temporal window.
- **Zone Intersection**: BPR calculation involves finding the intersection $[max(low_1, low_2), min(high_1, high_2)]$ of two overlapping price gaps.
- **Fibonacci Anchoring**: Using the *absolute wick extreme* of the liquidity sweep as the 0% anchor to ensure total structural coverage.

## Signal Definitions
- **Balanced Price Range (BPR)**: Created when a price gap is filled by an opposing gap immediately. This signifies a "High Resistance" zone.
- **Inversion FVG (IFVG)**: A failed FVG that has been "closed through" by a candle body.
- **SMT Divergence**: A non-confirmation between NQ and ES at a key liquidity level.

## Confluence Scoring Matrix (M1 Baseline)
Score 1.0 point for each:
1. **Kill Zone**: Trade occurs in London Open, NY Open, or Silver Bullet.
2. **HTF Alignment**: Trend aligns with 4H/Daily bias.
3. **Liquidity Sweep**: Valid raid of a session or daily extreme.
4. **SMT Presence**: NQ/ES divergence at the sweep point.
5. **MSS + Displacement**: Structural break with a 2x ATR body candle.
6. **Premium/Discount (OTE)**: Entry is in the 0.62–0.79 retracement zone.
7. **Institutional Array**: Entry aligns with a BPR or Inversion FVG.

**Minimum Threshold**: 4.0 points.

## Common Pitfalls
- **Anchor Drift**: Moving the Fibonacci 0% anchor after the sweep candle. It must stay fixed at the extreme.
- **Weak Displacement**: Counting small "creeping" moves as displacement. Must have an aggressive FVG.
- **SMT Noise**: Identifying SMT on minor intraday pivots instead of major liquidity wipes.

## RESEARCH COMPLETE
