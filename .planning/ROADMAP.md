# Roadmap: The Golden Model

## Overview
Building a robust, institutional-grade trading engine for NQ/ES futures. Milestone 1 Focuses on a mechanical backtest engine with zero hindsight bias. Milestone 2 introduces ML optimization and Monte Carlo stress testing.

## Phases
- [ ] **Phase 1: Data Infrastructure & Core Candle Math** - Data loading for ES/NQ 1-min Parquet and foundational math.
- [ ] **Phase 2: Swing Detection & Zero-Bias Engine** - Rolling swing detection with confirmation delay to prevent lookahead.
- [ ] **Phase 3: Liquidity Levels & Sweep Detection** - Tracking ONH/L, PDH/L, Asia/London sessions and sweep events.
- [ ] **Phase 4: Golden Model Signal Generation** - Strategy-specific logic: confluences, FVG, BPR, OTE.
- [ ] **Phase 5: Trade Execution & Position Management** - Limit orders, SL/TP management, BE/trailing logic.
- [ ] **Phase 6: Institutional Metrics & Plotly Visualization** - Deep performance metrics and interactive charts.
- [ ] **Phase 7: Trade Logic Audit & Baseline Simulation** - Final verification of the mechanical engine.
- [ ] **Phase 8: Feature Engineering & Dataset Labeling** - Preparing data for ML training.
- [ ] **Phase 9: Walk-Forward Analysis (WFA)** - Implementing the hindsight-free training loop.
- [ ] **Phase 10: Model Training & Dynamic Thresholding** - XGBoost optimization and threshold selection.
- [ ] **Phase 11: "Reality-First" Monte Carlo Stress Test** - Stochastic tape generation and 1,000 synthetic paths.
- [ ] **Phase 12: Final Performance Dashboard** - Equity cone, ruin rate, and final report.

## Phase Details

### Phase 1: Data Infrastructure & Core Candle Math
**Goal**: Load ES/NQ 1-min data and establish foundational data structures.
**Depends on**: Nothing
**Requirements**: REQ-M1-01
**Success Criteria**:
  1. Parquet data loads efficiently for 10y+ of 1-min OHLCV.
  2. `InstrumentConfig` correctly defines tick/point values for ES and NQ.
  3. `Candle` objects are correctly parsed with no missing values.
**Plans**: 2 plans

### Phase 2: Swing Detection & Zero-Bias Engine
**Goal**: Implement rolling swing detection with mandatory confirmation delay.
**Depends on**: Phase 1
**Requirements**: REQ-M1-02
**Success Criteria**:
  1. Swing Highs/Lows are only confirmed after N subsequent candles.
  2. The confirmation point matches real-time execution (no lookahead).
  3. `SwingRegistry` correctly tracks active and broken swings.
**Plans**: 2 plans

[... other phases abbreviated for brevity in ROADMAP.md if needed, but I'll include them all for the parser ...]

### Phase 3: Liquidity Levels & Sweep Detection
**Goal**: Track institutional liquidity levels and detect sweep patterns.
**Depends on**: Phase 2
**Requirements**: REQ-M1-03
**Success Criteria**:
  1. ONH/L, PDH/L, and Session levels are correctly mapped daily.
  2. `detect_sweep` identifies wick extensions with proper recovery validation.
**Plans**: 2 plans

### Phase 4: Golden Model Signal Generation
**Goal**: Implement the core "Golden Model" strategy logic.
**Depends on**: Phase 3
**Requirements**: REQ-M1-04, REQ-M1-05
**Success Criteria**:
  1. FVG, IFVG, and BPR zones are correctly identified.
  2. OTE (70.5-79%) retracement zones are calculated on displacement legs.
  3. Confluence scoring engine yields correct scores based on spec.
**Plans**: 3 plans

### Phase 5: Trade Execution & Position Management
**Goal**: Simulate trade execution with realistic order handling.
**Depends on**: Phase 4
**Requirements**: REQ-M1-06
**Success Criteria**:
  1. Limit orders are filled only when price touches the level.
  2. Stop Loss, Take Profit, and Break-Even logic function as per spec.
  3. Trail-to-HL/LH logic works on 1m/5m candles.
**Plans**: 3 plans

### Phase 6: Institutional Metrics & Plotly Visualization
**Goal**: Generate professional performance reports and charts.
**Depends on**: Phase 5
**Requirements**: REQ-M1-07, REQ-M1-08
**Success Criteria**:
  1. Daily P&L and drawdown metrics are correctly calculated.
  2. Sharpe, Sortino, and Profit Factor match institutional formulas.
  3. Interactive Plotly charts show trade entry/exit/SL/TP clearly.
**Plans**: 2 plans

### Phase 7: Trade Logic Audit & Baseline Simulation
**Goal**: Verify identical results across multiple runs and audit logic.
**Depends on**: Phase 6
**Success Criteria**:
  1. Full backtest runs produce byte-identical trade logs locally.
  2. Audit checklist (RR, Polarity, Commissions) passes 100%.
**Plans**: 1 plan

### Phase 8: Feature Engineering & Dataset Labeling
**Goal**: Prepare historical setups for machine learning.
**Depends on**: Phase 7
**Success Criteria**:
  1. 15+ features are correctly calculated at trigger time.
  2. Multi-class labels (0, 1, 2) are correctly assigned.
**Plans**: 2 plans

### Phase 9: Walk-Forward Analysis (WFA)
**Goal**: Set up the sliding window training/validation loop.
**Depends on**: Phase 8
**Success Criteria**:
  1. Training windows do not leak future information.
  2. Sliding window logic handles 10+ years of data correctly.
**Plans**: 1 plan

### Phase 10: Model Training & Dynamic Thresholding
**Goal**: Train the ML filter and optimize thresholds.
**Depends on**: Phase 9
**Success Criteria**:
  1. XGBoost/Optuna pipeline finds optimal hyperparameters.
  2. Dynamic threshold selection improves Profit Factor out-of-sample.
**Plans**: 2 plans

### Phase 11: "Reality-First" Monte Carlo Stress Test
**Goal**: Stress-test the strategy in synthetic realities.
**Depends on**: Phase 10
**Success Criteria**:
  1. Stochastic Tape Generator maintains OHLC continuity.
  2. 1,000 synthetic paths provide a robust equity cone.
**Plans**: 2 plans

### Phase 12: Final Performance Dashboard
**Goal**: Create the final ensemble dashboard.
**Depends on**: Phase 11
**Success Criteria**:
  1. Dashboard displays equity cone, ruin rate, and final metrics.
  2. Summary report provides clear statistical proof of edge.
**Plans**: 1 plan

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data & Math | 2/2 | completed | 2026-04-08 |
| 2. Swing Detection | 2/2 | completed | 2026-04-08 |
| 3. Liquidity | 2/2 | completed | 2026-04-08 |
| 4. Signal Gen | 3/3 | completed | 2026-04-08 |
| 5. Execution | 3/3 | completed | 2026-04-08 |
| 6. Metrics | 2/2 | completed | 2026-04-08 |
| 7. Audit | 1/1 | completed | 2026-04-08 |
| 8. Features | 0/2 | Not started | - |
| 9. WFA | 0/1 | Not started | - |
| 10. ML Training | 0/2 | Not started | - |
| 11. Monte Carlo | 0/2 | Not started | - |
| 12. Dashboard | 0/1 | Not started | - |
