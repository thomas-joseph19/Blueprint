# Requirements: ML-Enhanced Trading Strategy Backtest Engine

**Defined:** 2026-04-08
**Core Value:** Produce a statistically sound, stress-tested, ML-filtered view of whether a trading strategy has a real, persistent edge.

## v1 Requirements (M1: Mechanical Engine)

### Core Data & Math (Milestone 1)

- [ ] **CORE-01**: Load 1min OHLCV data from Parquet format with high efficiency.
- [ ] **CORE-02**: Implement `Candle` dataclass and basic price/volume math.
- [ ] **CORE-03**: Configure instrument settings (tick size, point value, commissions).
- [ ] **CORE-04**: Prevent lookahead bias in all calculations (only use `data[i-N:i]`).

### Structure & Signalling (Milestone 1)

- [ ] **STRUC-01**: Implement zero-bias Swing High/Low detection with confirmation delay.
- [ ] **STRUC-02**: Track Liquidity Levels (EQH/EQL/Single Swings) and their status (ACTIVE/BROKEN).
- [ ] **STRUC-03**: Detect Liquidity Sweeps (wick extension + body recovery validation).
- [ ] **STRUC-04**: Generate `TradeSetup` candidates based on strategy-specific signal logic (Golden Model).

### Execution & P&L (Milestone 1)

- [ ] **EXEC-01**: Resolve every `TradeSetup` against subsequent candles (Entry/Stop/Target).
- [ ] **EXEC-02**: Implement institutional-grade position sizing (1% risk baseline).
- [ ] **EXEC-03**: Calculate gross/net P&L per trade including commissions and slippage.
- [ ] **EXEC-04**: Generate per-trade interactive HTML charts (Plotly) for manual verification.

### Reporting & Audit (Milestone 1)

- [ ] **MET-01**: Aggregate daily P&L and normalized returns.
- [ ] **MET-02**: Calculate institutional metrics: Sharpe, Sortino, Max Drawdown, Profit Factor.
- [ ] **MET-03**: Perform system audit check (reproducibility gate, polarity check).

## v2 Requirements (M2: ML & Monte Carlo)

### ML Optimization (Milestone 2)

- [ ] **ML-01**: Extract 15+ contextual/structural features per detected setup.
- [ ] **ML-02**: Implement multi-class labeling (Hard Stop, Break-Even, Target Hit).
- [ ] **ML-03**: Perform hindsight-free Walk-Forward Analysis (2yr train / 6mo valid).
- [ ] **ML-04**: Integrate Optuna for automated hyperparameter tuning per window.
- [ ] **ML-05**: Apply dynamic thresholding for signal filtering based on Profit Factor.

### Monte Carlo Stress Testing (Milestone 2)

- [ ] **MC-01**: Generate synthetic price paths using Stochastic Tape Generation (wick jitter).
- [ ] **MC-02**: Implement day-by-day offset normalization for synthetic tape continuity.
- [ ] **MC-03**: Re-run the full Signal-to-ML loop over 1,000 synthetic realities.
- [ ] **MC-04**: Calculate Ruin Rate (15% drawdown absorbing barrier).
- [ ] **MC-05**: Generate final Dashboard with Equity Cone, P&L Distribution, and p-value.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Live Execution | Focused on backtesting and validation pipeline. |
| Multi-Instrument | Start with NQ; others can follow the same pipeline later. |
| Portfolio Level | Single-strategy focus to prove the edge first. |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| CORE-01-04 | Phase 1 | Pending |
| STRUC-01 | Phase 2 | Pending |
| STRUC-02-03 | Phase 3 | Pending |
| STRUC-04 | Phase 4 | Pending |
| EXEC-01-04 | Phase 5 | Pending |
| MET-01-02 | Phase 6 | Pending |
| MET-03 | Phase 7 | Pending |
| ML-01-02 | Phase 8 | Pending |
| ML-03 | Phase 9 | Pending |
| ML-04-05 | Phase 10 | Pending |
| MC-01-04 | Phase 11 | Pending |
| MC-05 | Phase 12 | Pending |

**Coverage:**
- v1 requirements: 15 total
- v2 requirements: 10 total
- Mapped to phases: 25
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-08*
*Last updated: 2026-04-08 after project initialization*
