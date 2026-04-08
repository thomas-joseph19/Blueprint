"""
Technical Analysis Library for Quant Charts

This module provides fast technical analysis functions that automatically use
JIT acceleration for large datasets. Users write normal Python code - we
optimize behind the scenes.

Usage:
    from quant_charts import ta

    # Calculate indicators
    sma = ta.sma(df['close'], 20)
    rsi = ta.rsi(df['close'], 14)
    macd_line, signal, histogram = ta.macd(df['close'])

All functions accept pandas Series or numpy arrays and return numpy arrays.
For datasets > 10,000 values, JIT-compiled versions are automatically used,
providing 10-100x speedup compared to pure Python/pandas.
"""

import numpy as np
import pandas as pd
from typing import Union, Tuple

from .jit_helpers import (
    NUMBA_AVAILABLE,
    JIT_THRESHOLD,
    rolling_mean_jit,
    rolling_std_jit,
    ema_jit,
    rsi_jit,
    macd_jit,
    bollinger_bands_jit,
    atr_jit,
    stochastic_jit,
)

# Type alias for array-like inputs
ArrayLike = Union[pd.Series, np.ndarray]


def _to_numpy(arr: ArrayLike) -> np.ndarray:
    """Convert pandas Series to numpy array if needed."""
    if isinstance(arr, pd.Series):
        return arr.values.astype(np.float64)
    return np.asarray(arr, dtype=np.float64)


def _to_series(arr: np.ndarray, index=None) -> pd.Series:
    """Convert numpy array to pandas Series with optional index."""
    return pd.Series(arr, index=index)


def _use_jit(n: int) -> bool:
    """Check if JIT should be used based on array size."""
    return NUMBA_AVAILABLE and n >= JIT_THRESHOLD


# =============================================================================
# Moving Averages
# =============================================================================

def sma(source: ArrayLike, period: int) -> np.ndarray:
    """
    Simple Moving Average (SMA).

    Args:
        source: Price data (pandas Series or numpy array)
        period: Moving average period

    Returns:
        numpy array with SMA values

    Example:
        sma20 = ta.sma(df['close'], 20)
    """
    arr = _to_numpy(source)

    if _use_jit(len(arr)):
        return rolling_mean_jit(arr, period)
    else:
        # Fallback to pandas
        return pd.Series(arr).rolling(period).mean().values


def ema(source: ArrayLike, period: int) -> np.ndarray:
    """
    Exponential Moving Average (EMA).

    Uses the standard formula: EMA = alpha * value + (1-alpha) * prev_EMA
    where alpha = 2 / (period + 1)

    Args:
        source: Price data (pandas Series or numpy array)
        period: EMA period

    Returns:
        numpy array with EMA values

    Example:
        ema20 = ta.ema(df['close'], 20)
    """
    arr = _to_numpy(source)

    if _use_jit(len(arr)):
        return ema_jit(arr, period)
    else:
        # Fallback to pandas
        return pd.Series(arr).ewm(span=period, adjust=False).mean().values


def wma(source: ArrayLike, period: int) -> np.ndarray:
    """
    Weighted Moving Average (WMA).

    Args:
        source: Price data
        period: WMA period

    Returns:
        numpy array with WMA values
    """
    arr = _to_numpy(source)
    weights = np.arange(1, period + 1, dtype=np.float64)

    result = np.empty(len(arr), dtype=np.float64)
    result[:period - 1] = np.nan

    for i in range(period - 1, len(arr)):
        result[i] = np.sum(arr[i - period + 1:i + 1] * weights) / np.sum(weights)

    return result


# =============================================================================
# Momentum Indicators
# =============================================================================

def rsi(source: ArrayLike, period: int = 14) -> np.ndarray:
    """
    Relative Strength Index (RSI).

    Uses Wilder's smoothed moving average for gains and losses.

    Args:
        source: Price data (typically close prices)
        period: RSI period (default 14)

    Returns:
        numpy array with RSI values (0-100)

    Example:
        rsi14 = ta.rsi(df['close'], 14)
    """
    arr = _to_numpy(source)

    if _use_jit(len(arr)):
        return rsi_jit(arr, period)
    else:
        # Fallback to pandas
        delta = pd.Series(arr).diff()
        gain = delta.where(delta > 0, 0.0)
        loss = (-delta).where(delta < 0, 0.0)

        avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi.values


def macd(source: ArrayLike, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Moving Average Convergence Divergence (MACD).

    Args:
        source: Price data (typically close prices)
        fast: Fast EMA period (default 12)
        slow: Slow EMA period (default 26)
        signal: Signal line EMA period (default 9)

    Returns:
        Tuple of (macd_line, signal_line, histogram)

    Example:
        macd_line, signal_line, histogram = ta.macd(df['close'])
    """
    arr = _to_numpy(source)

    if _use_jit(len(arr)):
        return macd_jit(arr, fast, slow, signal)
    else:
        # Fallback to pandas
        s = pd.Series(arr)
        fast_ema = s.ewm(span=fast, adjust=False).mean()
        slow_ema = s.ewm(span=slow, adjust=False).mean()
        macd_line = fast_ema - slow_ema
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        return macd_line.values, signal_line.values, histogram.values


def stochastic(high: ArrayLike, low: ArrayLike, close: ArrayLike,
               k_period: int = 14, d_period: int = 3) -> Tuple[np.ndarray, np.ndarray]:
    """
    Stochastic Oscillator.

    Args:
        high: High prices
        low: Low prices
        close: Close prices
        k_period: %K lookback period (default 14)
        d_period: %D smoothing period (default 3)

    Returns:
        Tuple of (%K, %D)

    Example:
        k, d = ta.stochastic(df['high'], df['low'], df['close'])
    """
    h = _to_numpy(high)
    l = _to_numpy(low)
    c = _to_numpy(close)

    if _use_jit(len(c)):
        return stochastic_jit(h, l, c, k_period, d_period)
    else:
        # Fallback to pandas
        hs = pd.Series(h)
        ls = pd.Series(l)
        cs = pd.Series(c)

        lowest_low = ls.rolling(k_period).min()
        highest_high = hs.rolling(k_period).max()

        k = 100 * (cs - lowest_low) / (highest_high - lowest_low)
        d = k.rolling(d_period).mean()

        return k.values, d.values


# =============================================================================
# Volatility Indicators
# =============================================================================

def bollinger_bands(source: ArrayLike, period: int = 20, std_dev: float = 2.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Bollinger Bands.

    Args:
        source: Price data (typically close prices)
        period: Moving average period (default 20)
        std_dev: Number of standard deviations (default 2.0)

    Returns:
        Tuple of (upper_band, middle_band, lower_band)

    Example:
        upper, middle, lower = ta.bollinger_bands(df['close'])
    """
    arr = _to_numpy(source)

    if _use_jit(len(arr)):
        return bollinger_bands_jit(arr, period, std_dev)
    else:
        # Fallback to pandas
        s = pd.Series(arr)
        middle = s.rolling(period).mean()
        std = s.rolling(period).std()
        upper = middle + std_dev * std
        lower = middle - std_dev * std
        return upper.values, middle.values, lower.values


def atr(high: ArrayLike, low: ArrayLike, close: ArrayLike, period: int = 14) -> np.ndarray:
    """
    Average True Range (ATR).

    Args:
        high: High prices
        low: Low prices
        close: Close prices
        period: ATR period (default 14)

    Returns:
        numpy array with ATR values

    Example:
        atr14 = ta.atr(df['high'], df['low'], df['close'], 14)
    """
    h = _to_numpy(high)
    l = _to_numpy(low)
    c = _to_numpy(close)

    if _use_jit(len(c)):
        return atr_jit(h, l, c, period)
    else:
        # Fallback to pandas
        hs = pd.Series(h)
        ls = pd.Series(l)
        cs = pd.Series(c)

        tr1 = hs - ls
        tr2 = (hs - cs.shift(1)).abs()
        tr3 = (ls - cs.shift(1)).abs()

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        return atr.values


def stddev(source: ArrayLike, period: int) -> np.ndarray:
    """
    Rolling Standard Deviation.

    Args:
        source: Price data
        period: Lookback period

    Returns:
        numpy array with standard deviation values

    Example:
        std20 = ta.stddev(df['close'], 20)
    """
    arr = _to_numpy(source)

    if _use_jit(len(arr)):
        return rolling_std_jit(arr, period)
    else:
        return pd.Series(arr).rolling(period).std().values


# =============================================================================
# Trend Indicators
# =============================================================================

def highest(source: ArrayLike, period: int) -> np.ndarray:
    """
    Highest value over period.

    Args:
        source: Price data (typically high prices)
        period: Lookback period

    Returns:
        numpy array with highest values

    Example:
        highest20 = ta.highest(df['high'], 20)
    """
    return pd.Series(_to_numpy(source)).rolling(period).max().values


def lowest(source: ArrayLike, period: int) -> np.ndarray:
    """
    Lowest value over period.

    Args:
        source: Price data (typically low prices)
        period: Lookback period

    Returns:
        numpy array with lowest values

    Example:
        lowest20 = ta.lowest(df['low'], 20)
    """
    return pd.Series(_to_numpy(source)).rolling(period).min().values


def crossover(series1: ArrayLike, series2: ArrayLike) -> np.ndarray:
    """
    Detect crossover (series1 crosses above series2).

    Args:
        series1: First series
        series2: Second series (or constant value)

    Returns:
        Boolean array where True indicates crossover

    Example:
        # SMA crossover
        cross = ta.crossover(ta.sma(df['close'], 10), ta.sma(df['close'], 20))
    """
    s1 = _to_numpy(series1)

    if isinstance(series2, (int, float)):
        s2 = np.full_like(s1, series2)
    else:
        s2 = _to_numpy(series2)

    result = np.zeros(len(s1), dtype=np.bool_)
    for i in range(1, len(s1)):
        result[i] = s1[i] > s2[i] and s1[i - 1] <= s2[i - 1]

    return result


def crossunder(series1: ArrayLike, series2: ArrayLike) -> np.ndarray:
    """
    Detect crossunder (series1 crosses below series2).

    Args:
        series1: First series
        series2: Second series (or constant value)

    Returns:
        Boolean array where True indicates crossunder

    Example:
        # SMA crossunder
        cross = ta.crossunder(ta.sma(df['close'], 10), ta.sma(df['close'], 20))
    """
    s1 = _to_numpy(series1)

    if isinstance(series2, (int, float)):
        s2 = np.full_like(s1, series2)
    else:
        s2 = _to_numpy(series2)

    result = np.zeros(len(s1), dtype=np.bool_)
    for i in range(1, len(s1)):
        result[i] = s1[i] < s2[i] and s1[i - 1] >= s2[i - 1]

    return result


# =============================================================================
# Helper Functions
# =============================================================================

def change(source: ArrayLike, length: int = 1) -> np.ndarray:
    """
    Price change over length periods.

    Args:
        source: Price data
        length: Number of periods (default 1)

    Returns:
        numpy array with price changes
    """
    arr = _to_numpy(source)
    result = np.empty(len(arr), dtype=np.float64)
    result[:length] = np.nan
    result[length:] = arr[length:] - arr[:-length]
    return result


def roc(source: ArrayLike, length: int = 1) -> np.ndarray:
    """
    Rate of Change (percentage).

    Args:
        source: Price data
        length: Number of periods (default 1)

    Returns:
        numpy array with percentage changes
    """
    arr = _to_numpy(source)
    result = np.empty(len(arr), dtype=np.float64)
    result[:length] = np.nan
    result[length:] = 100 * (arr[length:] - arr[:-length]) / arr[:-length]
    return result
