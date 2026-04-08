# ML Optimization Backlog: The Golden Model

This document tracks all strategy parameters and decision thresholds identified during the mechanical build (Milestone 1) as potential candidates for Machine Learning optimization in Milestone 2.

## Candidates for Optimization

| ID | Phase | Component | Baseline (M1) | ML Goal (M2) |
|---|---|---|---|---|
| **ML-01** | Phase 2 | **Swing Lookback Window** | 500 bars | Dynamically adjust the "Structural Memory" based on volatility (ATR). |
| **ML-02** | Phase 3 | **EQH/EQL Threshold** | 2 ticks (ES) / 8 ticks (NQ) | Use classification to identify "True" equal highs versus noise. |
| **ML-03** | Phase 4 | **Displacement Strength** | MSS + 2x ATR Body | Optimize the "Magnitude" required for a valid displacement leg. |
| **ML-04** | Phase 4 | **Retrace Time Limit** | 60 mins (1 hr) | Predict the "Decay" of a setup's probability as time-to-retrace increases. |
| **ML-05** | Phase 4 | **Confluence Weights** | Manual Matrix (D-25) | Use Feature Importance (XGBoost) to weight confluences (SMT, FVG, BPR). |
| **ML-06** | Phase 5 | **Multi-TP Handling** | TP1 @ 1:1, TP2 @ Draw | Optimize target placement based on the specific "Model Type" (MMXM). |
| **ML-07** | Phase 5 | **Break-Even Trigger** | BE at 50% to target | Optimize the "Risk-Free" point to maximize win-rate vs expectancy. |

## Feature Vectors (Candidates)
- Time of Day (London/NY/Power Hour)
- SMT Divergence Magnitude
- Sweep Liquidity Type (ONH vs minor swing)
- HTF Displacement Velocity
- Higher Timeframe (HTF) Bias Alignment
