# The Golden Model: Institutional-Grade Backtest Engine

> **Status:** Active
> **Core Value:** Automate, backtest, and stress-test the "Golden Model" (ICT/SMC based) strategy with zero hindsight bias and institutional-grade metrics.

## What This Is
A multi-milestone project to build a robust trading engine for NQ and ES futures. 
1. **Milestone 1 (Mechanical Engine):** Hardcode the strategy rules (The Golden Model), resolve execution against 10 years of 1-min data, and generate interactive performance reports.
2. **Milestone 2 (ML Optimization):** Use XGBoost/Optuna to filter setups based on contextual features and run "Reality-First" Monte Carlo stress tests.

## The Strategy: The Golden Model
- **Logic:** ICT/SMC based (Sweep -> Displacement -> Retrace -> Target).
- **Triggers:** OTE (70.5%-79% retracement) + LTF PD array (FVG/IFVG/BPR).
- **Bias:** Multi-timeframe (Daily/4H/1H) PDA analysis + Daily Profile (OHLC/OLHC).
- **Confluence:** Minimum score of 4.0 required for entry.
- **Instruments:** ES & NQ (parallell tracking for SMT).

## Requirements

### Active
- [ ] **REQ-M1-01:** Data Infrastructure for 1-min OHLCV (Parquet support)
- [ ] **REQ-M1-02:** Rolling Swing High/Low Detection (No hindsight bias)
- [ ] **REQ-M1-03:** Liquidity Level Registry (ONH/ONL, PDH/PDL, Asia/London Sessions)
- [ ] **REQ-M1-04:** ICT Structural Concepts (FVG, IFVG, BPR, OTE)
- [ ] **REQ-M1-05:** Signal Generation Engine (Golden Model Confluence Score)
- [ ] **REQ-M1-06:** Trade Execution Simulator (Limit orders, SL, TP, BE tracking)
- [ ] **REQ-M1-07:** Performance Metrics (Sharpe, Sortino, Drawdown, Profit Factor)
- [ ] **REQ-M1-08:** Interactive Visualization (Plotly Trade Charts)

### Out of Scope
- [Exclusion 1] — Real-time live trading (V1/V2 focus is backtesting).
- [Exclusion 2] — Trading instruments other than ES/NQ.

## Key Decisions
| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Parquet Data | Efficiently handles 10y+ of 1m data (4M+ rows) | Pending |
| Limit Orders Only | Strict adherence to strategy specification | Pending |
| Rolling Confirmation | Prevents lookahead bias (confirm after N candles) | Pending |

## Evolution
This document evolves at phase transitions and milestone boundaries.

---
*Last updated: 2026-04-07 after initialization*
