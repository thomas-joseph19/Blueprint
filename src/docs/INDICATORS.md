# The Golden Model: Indicator Derivations (Audit Proof)

This document provides the mathematical justification and derivation for every indicator used in the engine. This ensures **Dimension 8 (Pure-Math Auditability)** and zero-lookahead bias.

## 1. Average True Range (ATR)
Used for stop-loss (SL) calculations and volatility-adjusted thresholds.

### Mathematical Formula:
1.  **True Range ($TR_t$):**
    $$TR_t = \max(High_t - Low_t, |High_t - Close_{t-1}|, |Low_t - Close_{t-1}|)$$
2.  **Wilder's Smoothing ($ATR_t$):**
    $$ATR_t = \frac{ATR_{t-1} \cdot (N-1) + TR_t}{N}$$
    *Where $N$ is the period (default: 14).*

### the agent's Zero-Bias Shift:
To prevent lookahead, the value calculated at index $t$ is stored at index $t+1$ in the system's runtime.
- **Rule**: When evaluating a trade at $T_{now}$, the engine strictly uses $ATR_{T_{prev}}$.

---

## 2. Fair Value Gap (FVG)
Identifies liquidity imbalances and displacement.

### Mathematical Definition:
An FVG exists if there is a non-overlapping price range between three consecutive candles ($C_1, C_2, C_3$).
- **Bullish FVG (Internal)**: $Low(C_3) > High(C_1)$
- **Bearish FVG (Internal)**: $High(C_3) < Low(C_1)$

### Logic Boundary:
A "Balanced Price Range" (BPR) is confirmed when a the current FVG's overlap $[Low, High]$ intersects with a prior opposing FVG's range.

---

## 3. SMT Divergence (Symmetry Audit)
Used to identify institutional manipulation.

### Calculation Rule:
- **Bearish SMT**: $High_{NQ, t} > High_{NQ, t-1}$ BUT $High_{ES, t} < High_{ES, t-1}$.
- **Bullish SMT**: $Low_{NQ, t} < Low_{NQ, t-1}$ BUT $Low_{ES, t} > Low_{ES, t-1}$.
*These are calculated at synchronized minute intervals.*
