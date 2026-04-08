# Phase 1 Research: Data Infrastructure & Core Candle Math

## Standard Stack
- **Python 3.10+**: Core for high-performance financial modeling.
- **Polars**: High-performance DataFrame library for Parquet (vectorized I/O). Significantly faster than Pandas for scanning large datasets.
- **PyArrow**: Engine for efficient Parquet handling.
- **NumPy**: The engine for pure-math indicators (vectorized math).
- **Numba (Optional)**: JIT compiler for high-speed loops if vectorization is impossible (e.g., recursive indicators).

## Architecture Patterns
- **Partitioned Parquet**: Data stored by `Symbol` and `Year` for sub-second subset loading.
- **The "Shifted Vector" Pattern**: All signal generation logic must be applied to `df.shift(1)` to ensure zero lookahead bias (using past information for future decisions).
- **Columnar Loading**: Scan only required columns (OHLCV) using Polars `scan_parquet` to minimize memory overhead.
- **Pre-calculated Indicator Arrays**: Indicators are calculated vectorially upfront, then the execution engine iterates through them to simulate order flow.

## Pure-Math Indicator Patterns (No TA-Lib)
- **Vectorized Operations**: Use NumPy `convolve` or rolling methods for SMA/EMA.
- **Auditability**: Avoiding TA-Lib ensures the underlying math is visible and can be logged for logic-accurate "Spot-Audits".
- **Lookahead Audit**: Shifted indicators ensure that `Indicator[t]` only uses data from `Price[t-1]`.

## Common Pitfalls
- **DST Misalignment**: ES/NQ trade on US Central Time; data is often UTC or US Eastern. Explicit handling of Daylight Saving Time transitions is critical for session boundaries.
- **Missing Data (CME Gaps)**: Gaps occur during the 5-6 PM ET maintenance hour and weekends. Active session gaps must be identified and `ffill` (forward-filled) or flagged for removal.
- **Float Precision**: Use `float64` for calculations to prevent rounding drift in equity curves.

## Validation Architecture
- **Deterministic Hashing**: SHA256 hashes for all output parquet files to ensure results are 100% reproducible across different machines.
- **Lookahead Detection Unit Tests**: Periodically run the engine with future data randomized; results should remain unchanged.
- **Timeline Alignment**: Generate a complete "Master Index" for CME trading hours to synchronize ES and NQ data perfectly for SMT divergence calculations.
- **Audit Logging**: Store the state of every indicator at the moment of trade discovery (Dimension 8 compliance).

## RESEARCH COMPLETE
