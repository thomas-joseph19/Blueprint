"""
Signal helper functions for Quant Charts strategies.

These are standalone helper functions for common strategy patterns.
Import directly from quant_charts for cleaner code:

    from quant_charts import cross_above, cross_below, above, below, between

Example:
    from quant_charts import ta, cross_above, cross_below

    fast_ma = ta.sma(price, fast_period)
    slow_ma = ta.sma(price, slow_period)

    entry_long = cross_above(fast_ma, slow_ma)  # Much cleaner than manual detection!
    exit_long = cross_below(fast_ma, slow_ma)
"""

import numpy as np
import pandas as pd
from typing import Union

# Type alias for array-like inputs
ArrayLike = Union[pd.Series, np.ndarray, list]


def _to_numpy(arr: ArrayLike) -> np.ndarray:
    """Convert to numpy array if needed."""
    if isinstance(arr, pd.Series):
        return arr.values.astype(np.float64)
    elif isinstance(arr, np.ndarray):
        return arr.astype(np.float64)
    return np.asarray(arr, dtype=np.float64)


def cross_above(series1: ArrayLike, series2_or_value: Union[ArrayLike, float, int]) -> np.ndarray:
    """
    Detect when series1 crosses ABOVE series2 (or a threshold value).

    This is equivalent to:
        (series1 > series2) & (series1.shift(1) <= series2.shift(1))

    But much cleaner to read and write!

    Args:
        series1: The series that is crossing (e.g., fast MA, RSI)
        series2_or_value: What it's crossing over - another series or a constant value

    Returns:
        Boolean numpy array where True indicates a cross above occurred

    Examples:
        # MA crossover
        entry = cross_above(fast_ma, slow_ma)

        # RSI crosses above oversold level
        entry = cross_above(rsi, 30)

        # Price crosses above SMA
        entry = cross_above(df['close'], ta.sma(df['close'], 20))
    """
    s1 = _to_numpy(series1)

    # Handle scalar threshold (e.g., cross_above(rsi, 30))
    if isinstance(series2_or_value, (int, float)):
        s2 = np.full(len(s1), series2_or_value, dtype=np.float64)
    else:
        s2 = _to_numpy(series2_or_value)

    if len(s1) != len(s2):
        raise ValueError(f"Series lengths must match: {len(s1)} vs {len(s2)}")

    # Result array, default False
    result = np.zeros(len(s1), dtype=bool)

    if len(s1) < 2:
        return result

    # Vectorized comparison (avoiding Python loops)
    # Current values
    s1_curr = s1[1:]
    s2_curr = s2[1:]
    # Previous values
    s1_prev = s1[:-1]
    s2_prev = s2[:-1]

    # Handle NaN: crossover is False where any value is NaN
    valid = ~(np.isnan(s1_curr) | np.isnan(s1_prev) | np.isnan(s2_curr) | np.isnan(s2_prev))

    # Cross above: was at or below, now above
    crosses = (s1_prev <= s2_prev) & (s1_curr > s2_curr) & valid

    result[1:] = crosses
    return result


def cross_below(series1: ArrayLike, series2_or_value: Union[ArrayLike, float, int]) -> np.ndarray:
    """
    Detect when series1 crosses BELOW series2 (or a threshold value).

    This is equivalent to:
        (series1 < series2) & (series1.shift(1) >= series2.shift(1))

    But much cleaner to read and write!

    Args:
        series1: The series that is crossing (e.g., fast MA, RSI)
        series2_or_value: What it's crossing below - another series or a constant value

    Returns:
        Boolean numpy array where True indicates a cross below occurred

    Examples:
        # MA crossunder
        exit = cross_below(fast_ma, slow_ma)

        # RSI crosses below overbought level
        exit = cross_below(rsi, 70)

        # Price crosses below SMA
        exit = cross_below(df['close'], ta.sma(df['close'], 20))
    """
    s1 = _to_numpy(series1)

    # Handle scalar threshold
    if isinstance(series2_or_value, (int, float)):
        s2 = np.full(len(s1), series2_or_value, dtype=np.float64)
    else:
        s2 = _to_numpy(series2_or_value)

    if len(s1) != len(s2):
        raise ValueError(f"Series lengths must match: {len(s1)} vs {len(s2)}")

    # Result array, default False
    result = np.zeros(len(s1), dtype=bool)

    if len(s1) < 2:
        return result

    # Vectorized comparison
    s1_curr = s1[1:]
    s2_curr = s2[1:]
    s1_prev = s1[:-1]
    s2_prev = s2[:-1]

    # Handle NaN
    valid = ~(np.isnan(s1_curr) | np.isnan(s1_prev) | np.isnan(s2_curr) | np.isnan(s2_prev))

    # Cross below: was at or above, now below
    crosses = (s1_prev >= s2_prev) & (s1_curr < s2_curr) & valid

    result[1:] = crosses
    return result


def above(series: ArrayLike, threshold: Union[ArrayLike, float, int]) -> np.ndarray:
    """
    Check if series is above threshold.

    Args:
        series: The series to check
        threshold: Value or series to compare against

    Returns:
        Boolean numpy array

    Example:
        is_bullish = above(fast_ma, slow_ma)
        is_overbought = above(rsi, 70)
    """
    s = _to_numpy(series)

    if isinstance(threshold, (int, float)):
        return s > threshold
    else:
        t = _to_numpy(threshold)
        return s > t


def below(series: ArrayLike, threshold: Union[ArrayLike, float, int]) -> np.ndarray:
    """
    Check if series is below threshold.

    Args:
        series: The series to check
        threshold: Value or series to compare against

    Returns:
        Boolean numpy array

    Example:
        is_bearish = below(fast_ma, slow_ma)
        is_oversold = below(rsi, 30)
    """
    s = _to_numpy(series)

    if isinstance(threshold, (int, float)):
        return s < threshold
    else:
        t = _to_numpy(threshold)
        return s < t


def between(series: ArrayLike, lower: Union[ArrayLike, float, int], upper: Union[ArrayLike, float, int]) -> np.ndarray:
    """
    Check if series is between lower and upper bounds (inclusive).

    Args:
        series: The series to check
        lower: Lower bound (value or series)
        upper: Upper bound (value or series)

    Returns:
        Boolean numpy array

    Example:
        is_ranging = between(rsi, 30, 70)
    """
    s = _to_numpy(series)

    if isinstance(lower, (int, float)):
        low = lower
    else:
        low = _to_numpy(lower)

    if isinstance(upper, (int, float)):
        high = upper
    else:
        high = _to_numpy(upper)

    return (s >= low) & (s <= high)


def rising(series: ArrayLike, length: int = 1) -> np.ndarray:
    """
    Check if series has been rising for 'length' consecutive bars.

    Args:
        series: The series to check
        length: Number of consecutive rising bars required (default 1)

    Returns:
        Boolean numpy array

    Example:
        is_rising = rising(df['close'], 3)  # Close has risen for 3 bars
    """
    s = _to_numpy(series)
    result = np.zeros(len(s), dtype=bool)

    if len(s) < length + 1:
        return result

    # For each position, check if the last 'length' changes were positive
    for i in range(length, len(s)):
        all_rising = True
        for j in range(length):
            if s[i - j] <= s[i - j - 1]:
                all_rising = False
                break
        result[i] = all_rising

    return result


def falling(series: ArrayLike, length: int = 1) -> np.ndarray:
    """
    Check if series has been falling for 'length' consecutive bars.

    Args:
        series: The series to check
        length: Number of consecutive falling bars required (default 1)

    Returns:
        Boolean numpy array

    Example:
        is_falling = falling(df['close'], 3)  # Close has fallen for 3 bars
    """
    s = _to_numpy(series)
    result = np.zeros(len(s), dtype=bool)

    if len(s) < length + 1:
        return result

    for i in range(length, len(s)):
        all_falling = True
        for j in range(length):
            if s[i - j] >= s[i - j - 1]:
                all_falling = False
                break
        result[i] = all_falling

    return result


def barssince(condition: ArrayLike) -> np.ndarray:
    """
    Count bars since condition was last true.

    Args:
        condition: Boolean array

    Returns:
        Integer numpy array with bar counts (NaN before first True)

    Example:
        bars_since_buy = barssince(entry_signal)
    """
    cond = np.asarray(condition, dtype=bool)
    result = np.empty(len(cond), dtype=np.float64)
    result[:] = np.nan

    last_true = -1
    for i in range(len(cond)):
        if cond[i]:
            last_true = i
            result[i] = 0
        elif last_true >= 0:
            result[i] = i - last_true

    return result


def valuewhen(condition: ArrayLike, source: ArrayLike, occurrence: int = 0) -> np.ndarray:
    """
    Get value of source when condition was true (nth occurrence back).

    Args:
        condition: Boolean array
        source: Value array to sample from
        occurrence: Which occurrence (0 = most recent, 1 = previous, etc.)

    Returns:
        numpy array with values (NaN before enough occurrences)

    Example:
        entry_price = valuewhen(entry_signal, df['close'], 0)
    """
    cond = np.asarray(condition, dtype=bool)
    src = _to_numpy(source)
    result = np.empty(len(cond), dtype=np.float64)
    result[:] = np.nan

    from collections import deque
    true_indices: deque[int] = deque(maxlen=occurrence + 1)

    for i in range(len(cond)):
        if cond[i]:
            true_indices.append(i)

        if len(true_indices) > occurrence:
            idx = true_indices[0]
            result[i] = src[idx]

    return result
