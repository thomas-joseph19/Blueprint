# ML-Enhanced Trading Strategy Backtest Engine

## What This Is

An institutional-grade backtesting and optimization pipeline designed to automate, validate, and stress-test trading strategies. It combines a zero-bias mechanical execution engine with a machine-learning filter and "reality-first" Monte Carlo simulations to identify persistent market edges.

## Core Value

Produce a statistically sound, stress-tested, ML-filtered view of whether a trading strategy has a real, persistent edge, surviving across thousands of alternative market "realities."

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] **M1: Mechanical Backtest Engine** — Build a ground-truth simulation with zero hindsight bias.
- [ ] **Data Infrastructure** — Load OHLCV data (NQ 1min Parquet) and implement candle/instrument math.
- [ ] **Swing & Liquidity Detection** — Detect rolling swing highs/lows and sweep events without lookahead bias.
- [ ] **Signal Generation** — Implement strategy-specific trigger logic (Phase 4).
- [ ] **Execution Engine** — Resolve trade setups into P&L with institutional metrics (Sharpe, Sortino, Drawdown).
- [ ] **M2: ML Optimization & Monte Carlo** — Layer ML filtering and stress testing over the mechanical engine.
- [ ] **Feature Engineering** — Convert setups into fixed-length feature vectors for ML training.
- [ ] **Walk-Forward Analysis** — Train/validate models (XGBoost/Optuna) using a hindsight-free rolling window.
- [ ] **Stochastic Tape Generation** — Create synthetic price paths for reality-first Monte Carlo testing.
- [ ] **Interactive Dashboard** — Visualize equity cones, P&L distributions, and key performance metrics.

### Out of Scope

- [Live Trading Execution] — This engine is for backtesting and validation only.
- [Multi-Asset Portfolio Optimization] — Focused on single-instrument strategy validation (NQ initial target).

## Context

- **Data**: 1-minute OHLCV data for NQ (Nasdaq 100 futures) provided in Parquet format.
- **Strategy**: "The Golden Model" specification provided in a detailed blueprint.
- **Goal**: Transition from a manual/discretionary strategy to a mechanized, ML-optimized system.

## Constraints

- **Lookahead Bias**: All math functions must strictly read only `data[i-N]` through `data[i]`. No future data access.
- **Data Fidelity**: NQ price jumps (e.g. 2008 vs 2024) require day-by-day normalization in the Stochastic Tape Generator.
- **Position Sizing**: Baseline 1% risk per trade on a $100,000 simulated account.
- **Technology**: Python, Pandas (Parquet handle), Plotly (Interactive charts), XGBoost/Optuna (ML).

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Parquet format | Efficient handling of 4M+ rows of 1min data. | — Pending |
| Walk-Forward Analysis | Prevents dataset-level lookahead bias better than random shuffle. | — Pending |
| Stochastic Tape Generation | Tests strategy against alternative price paths, not just historical shuffle. | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-08 after project initialization*
