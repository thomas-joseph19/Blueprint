"""
Chart execution context for Quant Charts indicators.

This module provides helper functions that adapt to the current chart's data mode
(tick vs OHLC). Use these to write indicators that work seamlessly with both data types.

PERFORMANCE OPTIMIZATION (2024):
- PriceSeries now returns FastSeries instead of pd.Series
- FastSeries automatically uses Numba JIT for rolling operations (10-50x speedup)
- User code unchanged: close.rolling(20).mean() just works faster

Example usage:
    from quant_charts import close, high, low, price

    # Simple: Use global price variables (Pine Script style)
    sma = close.rolling(20).mean()  # Automatically uses JIT!

    # Or use price() for auto-selection with mode-specific overrides
    sma = price().rolling(20).mean()
    sma = price(tick="midPrice", ohlc="close").rolling(20).mean()
"""

from typing import Callable, Optional, TypeVar, Union
import pandas as pd
import numpy as np

from .terminal_logger import TerminalLogger

# Import FastSeries for JIT-accelerated operations
try:
    from quant_charts.fast_dataframe import FastSeries
    FAST_SERIES_AVAILABLE = True
except ImportError:
    FAST_SERIES_AVAILABLE = False
    FastSeries = None

# Module-level context (set by execute_indicator.py before running indicators)
_context = {
    'data_mode': 'both',       # 'tick', 'ohlc', or 'both'
    'source_data_type': None,  # 'TBBO' or 'OHLC' - distinguishes native OHLC from tick-derived
    'df': None,                # DataFrame with tick/OHLC data
}

T = TypeVar('T')


class PriceSeries:
    """
    Proxy object that lazily accesses DataFrame columns from the execution context.

    This solves Python's import semantics issue where imported values don't update.
    When you do `from quant_charts import close`, you get this proxy object, not a
    raw pd.Series. The proxy reads from _context['df'] on every access, so it always
    has the current data.

    Usage:
        close.rolling(20).mean()  # Calls __getattr__('rolling') -> df['close'].rolling
        close + high  # Calls __add__ -> df['close'] + df['high']
    """

    def __init__(self, column: str, fallback: str = None):
        """
        Args:
            column: Primary column name to read from DataFrame
            fallback: Fallback column if primary doesn't exist (e.g., 'midPrice' for tick mode)
        """
        # Use object.__setattr__ to avoid triggering our __setattr__
        object.__setattr__(self, '_column', column)
        object.__setattr__(self, '_fallback', fallback)

    def _get_series(self) -> Union[pd.Series, 'FastSeries']:
        """
        Get the price series from the current context.

        OPTIMIZATION: Returns FastSeries for JIT-accelerated operations.
        This makes close.rolling(20).mean() use Numba JIT automatically.
        """
        df = _context.get('df')
        if df is None or len(df) == 0:
            return pd.Series(dtype=float)

        # Get the column data
        col_data = None
        if self._column in df.columns:
            col_data = df[self._column]
        elif self._fallback and self._fallback in df.columns:
            col_data = df[self._fallback]

        if col_data is None:
            return pd.Series(dtype=float)

        # PERF: Return FastSeries for JIT acceleration
        # This makes rolling operations 10-50x faster automatically
        if FAST_SERIES_AVAILABLE:
            return FastSeries(col_data, name=self._column)

        return col_data

    # Delegate all attribute access to the underlying Series
    def __getattr__(self, name):
        return getattr(self._get_series(), name)

    def __setattr__(self, name, value):
        # Prevent accidental attribute setting
        raise AttributeError(f"Cannot set attribute '{name}' on PriceSeries")

    def __iter__(self):
        return iter(self._get_series())

    def __len__(self):
        return len(self._get_series())

    def __getitem__(self, key):
        return self._get_series()[key]

    def __repr__(self):
        return f"PriceSeries('{self._column}', fallback='{self._fallback}')"

    def __str__(self):
        return str(self._get_series())

    # Arithmetic operations - return actual Series results
    def __add__(self, other):
        return self._get_series() + (other._get_series() if isinstance(other, PriceSeries) else other)

    def __radd__(self, other):
        return other + self._get_series()

    def __sub__(self, other):
        return self._get_series() - (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rsub__(self, other):
        return other - self._get_series()

    def __mul__(self, other):
        return self._get_series() * (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rmul__(self, other):
        return other * self._get_series()

    def __truediv__(self, other):
        return self._get_series() / (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rtruediv__(self, other):
        return other / self._get_series()

    def __floordiv__(self, other):
        return self._get_series() // (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rfloordiv__(self, other):
        return other // self._get_series()

    def __mod__(self, other):
        return self._get_series() % (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rmod__(self, other):
        return other % self._get_series()

    def __pow__(self, other):
        return self._get_series() ** (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rpow__(self, other):
        return other ** self._get_series()

    def __neg__(self):
        return -self._get_series()

    def __pos__(self):
        return +self._get_series()

    def __abs__(self):
        return abs(self._get_series())

    # Comparison operations
    def __gt__(self, other):
        return self._get_series() > (other._get_series() if isinstance(other, PriceSeries) else other)

    def __ge__(self, other):
        return self._get_series() >= (other._get_series() if isinstance(other, PriceSeries) else other)

    def __lt__(self, other):
        return self._get_series() < (other._get_series() if isinstance(other, PriceSeries) else other)

    def __le__(self, other):
        return self._get_series() <= (other._get_series() if isinstance(other, PriceSeries) else other)

    def __eq__(self, other):
        if isinstance(other, PriceSeries):
            return self._get_series() == other._get_series()
        return self._get_series() == other

    def __ne__(self, other):
        if isinstance(other, PriceSeries):
            return self._get_series() != other._get_series()
        return self._get_series() != other

    # Bitwise operations (for boolean Series)
    def __and__(self, other):
        return self._get_series() & (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rand__(self, other):
        return other & self._get_series()

    def __or__(self, other):
        return self._get_series() | (other._get_series() if isinstance(other, PriceSeries) else other)

    def __ror__(self, other):
        return other | self._get_series()

    def __xor__(self, other):
        return self._get_series() ^ (other._get_series() if isinstance(other, PriceSeries) else other)

    def __rxor__(self, other):
        return other ^ self._get_series()

    def __invert__(self):
        return ~self._get_series()


# Create proxy instances - these are what get imported by indicator files
# They lazily read from _context['df'] on every access
open = PriceSeries('open', fallback='midPrice')
high = PriceSeries('high', fallback='midPrice')
low = PriceSeries('low', fallback='midPrice')
close = PriceSeries('close', fallback='midPrice')
volume = PriceSeries('volume')
# Extended OHLC fields (order flow data)
delta = PriceSeries('delta')  # Order flow delta (buys - sells)
vwap = PriceSeries('vwap')    # Volume weighted average price
# Composite prices
hl2 = PriceSeries('hl2')
hlc3 = PriceSeries('hlc3')
ohlc4 = PriceSeries('ohlc4')


def _set_context(data_mode: str, df: pd.DataFrame, source_data_type: str = None) -> None:
    """
    Internal: Set the execution context (called by execute_indicator.py)

    The PriceSeries proxy objects will automatically read from this context
    when accessed. No need to reassign global variables.

    Also creates PriceSeries proxies for any extra columns in the DataFrame,
    making them accessible as globals (e.g., `from quant_charts.context import my_column`).

    Args:
        data_mode: Chart display mode ('tick', 'ohlc', or 'both')
        df: DataFrame with tick/OHLC data
        source_data_type: Source data type ('TBBO' or 'OHLC'). When 'OHLC',
            the data has native OHLC values (not derived from tick midPrice).
    """
    _context['data_mode'] = data_mode
    _context['source_data_type'] = source_data_type
    _context['df'] = df

    # Dynamically create PriceSeries for extra columns not already defined
    if df is not None:
        module = globals()
        standard_columns = {
            'open', 'high', 'low', 'close', 'volume', 'delta', 'vwap',
            'hl2', 'hlc3', 'ohlc4', 'timestamp', 'ts_event',
            'bidPrice', 'askPrice', 'midPrice', 'bidSize', 'askSize',
            'bid_px', 'ask_px', 'bid_sz', 'ask_sz',
        }
        for col in df.columns:
            if col not in standard_columns and col not in module:
                module[col] = PriceSeries(col)


def _get_df() -> pd.DataFrame:
    """
    Internal: Get the current DataFrame from context
    """
    df = _context.get('df')
    if df is None:
        raise RuntimeError("No DataFrame in context. This function must be called during indicator execution.")
    return df


def is_tick_mode() -> bool:
    """
    Check if the chart is displaying tick data.

    Returns:
        True if in tick mode (bidPrice/askPrice/midPrice available),
        False if in OHLC mode (open/high/low/close aggregated).

    Example:
        if is_tick_mode():
            # Use spread calculation
            spread = price("ask") - price("bid")
        else:
            # Use standard price
            result = price()
    """
    return _context.get('data_mode') == 'tick'


def is_ohlc_mode() -> bool:
    """
    Check if the chart is displaying OHLC bars.

    Returns:
        True if in OHLC mode (real open/high/low/close variation),
        False if in tick mode.

    Example:
        if is_ohlc_mode():
            # Calculate true range
            tr = high - low
        else:
            # Can't calculate meaningful range in tick mode
            tr = 0
    """
    return _context.get('data_mode') == 'ohlc'


def is_native_ohlc() -> bool:
    """
    Check if the source data is native OHLC (not derived from tick midPrice).

    Native OHLC data has real open/high/low/close variation from aggregated bars,
    while tick-derived OHLC has O=H=L=C=midPrice (no intra-bar price movement).

    Use this to determine if OHLC-specific calculations like True Range (ATR)
    will produce meaningful results.

    Returns:
        True if source data is native OHLC,
        False if source data is TBBO (tick data).

    Example:
        if is_native_ohlc():
            # True range is meaningful
            tr = high - low
        else:
            # All OHLC are same (midPrice), TR would be 0
            tr = price().rolling(2).apply(lambda x: abs(x[1] - x[0]))
    """
    return _context.get('source_data_type') == 'OHLC'


def get_source_data_type() -> str:
    """
    Get the source data type ('TBBO' or 'OHLC').

    Returns:
        'TBBO' for tick data (bid/ask based)
        'OHLC' for native OHLC bar data
        None if not set
    """
    return _context.get('source_data_type')


def price(source: str = "auto", *, tick: str = None, ohlc: str = None) -> Union[pd.Series, 'FastSeries']:
    """
    Get price data, automatically selecting the best source based on data mode.

    This is the recommended way to get price data in indicators that should
    work with both tick and OHLC data.

    OPTIMIZATION: Returns FastSeries for JIT-accelerated rolling operations.

    Args:
        source: Price source to use. Options:
            - "auto" (default): midPrice in tick mode, close in OHLC mode
            - "bid": bidPrice in tick mode, close in OHLC mode
            - "ask": askPrice in tick mode, close in OHLC mode
            - "open", "high", "low", "close": Direct column access
            - "hl2", "hlc3", "ohlc4": Composite prices
        tick: Override source specifically for tick mode (e.g., "midPrice", "bidPrice", "askPrice")
        ohlc: Override source specifically for OHLC mode (e.g., "close", "open", "hl2")

    Returns:
        FastSeries (or pd.Series if FastSeries unavailable) with the requested price data

    Example:
        # Auto-select best price source
        sma = price().rolling(20).mean()  # Uses JIT automatically!

        # Explicit per-mode sources
        sma = price(tick="midPrice", ohlc="close").rolling(20).mean()

        # Use bid price in tick mode, low in OHLC mode
        support = price(tick="bidPrice", ohlc="low").rolling(20).min()
    """
    df = _get_df()
    is_tick = is_tick_mode()

    # Determine column based on mode and overrides
    if is_tick:
        if tick:
            col = tick
        elif source == "auto":
            col = "midPrice"
        elif source == "bid":
            col = "bidPrice"
        elif source == "ask":
            col = "askPrice"
        else:
            col = source
    else:
        if ohlc:
            col = ohlc
        elif source == "auto":
            col = "close"
        elif source in ("bid", "ask"):
            col = "close"  # No bid/ask in OHLC mode, fallback to close
        else:
            col = source

    # Return the column or empty Series if not found
    if col in df.columns:
        TerminalLogger.debug(f"Getting price: {col}")
        col_data = df[col]
        # PERF: Return FastSeries for JIT acceleration
        if FAST_SERIES_AVAILABLE:
            return FastSeries(col_data, name=col)
        return col_data

    TerminalLogger.warning(f"Price column not found: {col}")
    return pd.Series(dtype=float, index=df.index if len(df) > 0 else None)


def on_tick(func: Callable[[], T]) -> Callable[[], Optional[T]]:
    """
    Decorator for tick-mode specific logic.

    The decorated function will only execute when the chart is in tick mode.
    Returns None otherwise.

    Example:
        @on_tick
        def spread_indicator():
            spread = price("ask") - price("bid")
            return spread.rolling(20).mean()

        result = spread_indicator()  # Returns calculated value in tick mode, None in OHLC
    """
    def wrapper() -> Optional[T]:
        if is_tick_mode():
            return func()
        return None
    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper


def on_ohlc(func: Callable[[], T]) -> Callable[[], Optional[T]]:
    """
    Decorator for OHLC-mode specific logic.

    The decorated function will only execute when the chart is in OHLC mode.
    Returns None otherwise.

    Example:
        @on_ohlc
        def atr_indicator():
            tr = high - low
            return tr.rolling(14).mean()

        result = atr_indicator()  # Returns calculated value in OHLC mode, None in tick
    """
    def wrapper() -> Optional[T]:
        if is_ohlc_mode():
            return func()
        return None
    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper


def either(tick_func: Callable[[], T], ohlc_func: Callable[[], T]) -> T:
    """
    Execute the appropriate function based on data mode.

    Convenience function for when you have two different implementations
    and want to use the correct one based on the current data mode.

    Args:
        tick_func: Function to call in tick mode
        ohlc_func: Function to call in OHLC mode

    Returns:
        Result from the appropriate function

    Example:
        def tick_version():
            return price("midPrice").rolling(20).mean()

        def ohlc_version():
            return price("close").rolling(20).mean()

        result = either(tick_version, ohlc_version)
    """
    if is_tick_mode():
        return tick_func()
    else:
        return ohlc_func()
