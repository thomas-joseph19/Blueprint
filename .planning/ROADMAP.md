# Roadmap: ML-Enhanced Trading Strategy Backtest Engine

## Overview

A 12-phase journey from raw futures data to an institutional-grade, ML-optimized trading validation engine. Milestone 1 builds the deterministic mechanical core, while Milestone 2 layers on machine learning filters and Monte Carlo stress testing to prove statistical significance.

## Milestones

- 🚧 **M1: Mechanical Backtest Engine** - Phases 1-7 (Zero-bias simulation core)
- 📋 **M2: ML Optimization & Monte Carlo** - Phases 8-12 (Statistical validation layer)

## Phases

### 🚧 M1: Mechanical Backtest Engine (In Progress)

**Milestone Goal:** Build a ground-truth simulation of the strategy on historical data with zero hindsight bias.

#### Phase 1: Data Infrastructure & Core Candle Math
**Goal**: Load OHLCV data and build foundational data structures.
**Depends on**: Nothing
**Requirements**: CORE-01, CORE-02, CORE-03, CORE-04
**Success Criteria**:
  1. Parquet data loads efficiently into memory-mapped structures.
  2. `Candle` and `InstrumentConfig` objects correctly represent NQ properties.
  3. Full dataset iterates row-by-row without lookahead errors.
**Plans**: 2 plans
- [ ] 01-01: Implement Data Loader and Candle/Instrument Dataclasses.
- [ ] 01-02: Build core math utilities (tick/point mapping, ATR baseline).

#### Phase 2: Swing Detection & Zero-Bias Engine
**Goal**: Rolling swing high/low detector with mandatory confirmation delay.
**Depends on**: Phase 1
**Requirements**: STRUC-01
**Success Criteria**:
  1. Swing Highs/Lows are only confirmed AFTER the lookback window closes.
  2. The confirmation point is correctly marked on the trigger candle, not the apex.
  3. Swings are correctly invalidated when breached by a close.
**Plans**: 1 plan
- [ ] 02-01: Implement `SwingRegistry` and `detect_swing` with confirmation logic.

#### Phase 3: Liquidity Levels & Sweep Detection
**Goal**: Track price levels for trapped orders and detect wick-only sweeps.
**Depends on**: Phase 2
**Requirements**: STRUC-02, STRUC-03
**Success Criteria**:
  1. EQH/EQL and Single Swings are tracked and categorized.
  2. Sweeps are detected ONLY if the body recovers back above/below the level.
  3. No duplicate sweep events occur on the same breach.
**Plans**: 1 plan
- [ ] 03-01: Build `LiquidityLevel` registry and `SweepEvent` detector.

#### Phase 4: Signal Generation (The Golden Model)
**Goal**: Implement the specific trigger logic for the "Golden Model" strategy.
**Depends on**: Phase 3
**Requirements**: STRUC-04
**Success Criteria**:
  1. `TradeSetup` objects are emitted correctly when strategy rules align.
  2. Setup candidates include valid entry, stop, and target prices.
  3. No lookahead bias exists in signal formation.
**Plans**: 1 plan
- [ ] 04-01: Translate strategy specification into Python signal engine.

#### Phase 5: Trade Execution Engine & Reporting
**Goal**: Resolve setups into finalized trades and calculate P&L.
**Depends on**: Phase 4
**Requirements**: EXEC-01, EXEC-02, EXEC-03, EXEC-04
**Success Criteria**:
  1. Setups are evaluated against subsequent bars for entry/stop/target hits.
  2. Position sizing correctly risks 1% of the $100k baseline account.
  3. Interactive Plotly charts generate for every trade taken.
**Plans**: 2 plans
- [ ] 05-01: Build `evaluate_setup` logic and position size calculator.
- [ ] 05-02: Implement Plotly reporting for trade visualization.

#### Phase 6: Institutional Metrics
**Goal**: Translate raw trade logs into risk-adjusted performance statistics.
**Depends on**: Phase 5
**Requirements**: MET-01, MET-02
**Success Criteria**:
  1. Returns are correctly aggregated to daily and normalized.
  2. Sharpe, Sortino, and Max Drawdown match institutional calculation standards.
  3. Final equity curve accurately reflects account state changes.
**Plans**: 1 plan
- [ ] 06-01: Build metrics engine (Sharpe/Sortino/Drawdown/PF).

#### Phase 7: Trade Logic Audit & Verification
**Goal**: Structured bug-finding pass and reproducibility gate.
**Depends on**: Phase 6
**Requirements**: MET-03
**Success Criteria**:
  1. Backtest runs produce byte-identical trade logs across repeat runs.
  2. Polarity check confirms short trade P&L is calculated correctly.
  3. Reproducibility gate passed for M2 handoff.
**Plans**: 1 plan
- [ ] 07-01: Implement audit suite and verification scripts.

---

### 📋 M2: ML Optimization & Monte Carlo (Planned)

**Milestone Goal:** Apply machine learning filtering and stress testing to validate the strategy's persistent edge.

#### Phase 8: Feature Engineering
**Goal**: Convert setups into numerical feature vectors for training.
**Depends on**: Phase 7
**Requirements**: ML-01, ML-02
**Success Criteria**:
  1. Every `TradeSetup` has 15+ descriptive features (Context/Structure/Risk).
  2. Feature dataset contains multi-class labels (Hard Stop vs Break-Even vs Target).
**Plans**: 1 plan
- [ ] 08-01: Build `FeatureFrame` generator and labeling logic.

#### Phase 9: Data Partitioning (Walk-Forward Analysis)
**Goal**: Design a train/validation split that prevents dataset-level leakage.
**Depends on**: Phase 8
**Requirements**: ML-03
**Success Criteria**:
  1. Rolling windows (2yr train / 6mo valid) are correctly implemented.
  2. No future data from validation sets leaks into their respective training sets.
**Plans**: 1 plan
- [ ] 09-01: Implement Walk-Forward data splitter.

#### Phase 10: Model Training & Signal Filtering
**Goal**: Train XGBoost/Optuna models and filter setups by win probability.
**Depends on**: Phase 9
**Requirements**: ML-04, ML-05
**Success Criteria**:
  1. Optuna successfully optimizes model hyperparameters per window.
  2. Dynamic thresholding selects the optimal Profit Factor cut-off.
  3. `inference_log.csv` correctly captures OOS predictions.
**Plans**: 2 plans
- [ ] 10-01: Integrate XGBoost and Optuna for windowed training.
- [ ] 10-02: Build probability-based setup filtering engine.

#### Phase 11: Reality-First Monte Carlo Stress Testing
**Goal**: Re-simulate strategy performance across 1,000 synthetic price paths.
**Depends on**: Phase 10
**Requirements**: MC-01, MC-02, MC-03, MC-04
**Success Criteria**:
  1. Stochastic Tape Generator creates contiguous synthetic price history.
  2. Full discovery loop re-runs on synthetic data with ML filtering applied.
  3. Ruin rate is calculated using absorbing barrier at -15%.
**Plans**: 2 plans
- [ ] 11-01: Build StochasticTapeGenerator and synthetic re-discovery loop.
- [ ] 11-02: Implement Monte Carlo engine and slippage stressor.

#### Phase 12: Dashboard & Final Metrics
**Goal**: Generate the final interactive validation report.
**Depends on**: Phase 11
**Requirements**: MC-05
**Success Criteria**:
  1. Equity Cone displays P5, P50, and P95 paths clearly.
  2. Key institutional metrics (EV/Trade, p-value, Calmar) are accurately reported.
  3. Dashboard is standalone and interactive (Plotly HTML).
**Plans**: 1 plan
- [ ] 12-01: Build final interactive Plotly dashboard.

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Data & Math | M1 | 0/2 | Not started | - |
| 2. Swing Detection| M1 | 0/1 | Not started | - |
| 3. Liquidity Sweeps| M1 | 0/1 | Not started | - |
| 4. Signal Logic | M1 | 0/1 | Not started | - |
| 5. Execution Engine| M1 | 0/2 | Not started | - |
| 6. Performance Met | M1 | 0/1 | Not started | - |
| 7. Logic Audit | M1 | 0/1 | Not started | - |
| 8. Features | M2 | 0/1 | Not started | - |
| 9. Walk-Forward | M2 | 0/1 | Not started | - |
| 10. ML Filter | M2 | 0/2 | Not started | - |
| 11. Monte Carlo | M2 | 0/2 | Not started | - |
| 12. Dashboard | M2 | 0/1 | Not started | - |

---
*Roadmap defined: 2026-04-08*
*Last updated: 2026-04-08 after project initialization*
