"""
Quant Charts Python API

A simple, intuitive API for creating indicators, strategies, and scripts.
Inspired by TradingView's PineScript but using standard Python.

Quick Start - Strategy (using your own indicators):
    from quant_charts import strategy, use_indicator, input, cross_above, cross_below

    @strategy(name="MA Crossover", overlay=True)
    class MACrossover:
        fast = input.int(10, "Fast Period")
        slow = input.int(20, "Slow Period")

        def calculate(self, df):
            # Call YOUR indicators from indicators/ folder
            fast_ma = use_indicator('sma', period=self.fast)
            slow_ma = use_indicator('sma', period=self.slow)
            rsi = use_indicator('rsi', period=14)

            return {
                'entry_long': cross_above(fast_ma, slow_ma) & (rsi < 30),
                'exit_long': cross_below(fast_ma, slow_ma),
            }

Quick Start - Indicator:
    from quant_charts import indicator, input, plot, close

    @indicator("SMA", overlay=True)
    class SMA:
        period = input.int(20, "Period")

        def calculate(self, df):
            result = df['close'].rolling(self.period).mean()
            plot(result, f"SMA({self.period})")
            return result

Available Imports:
    - indicator, strategy, script: Decorators to define your code
    - use_indicator: Call your user-defined indicators from strategies
    - input (or Param): Create user-adjustable parameters
    - plot, hline, fill: Draw on the chart
    - close, open, high, low, volume: Price data series
    - delta, vwap: Extended OHLC fields (order flow data)
    - hl2, hlc3, ohlc4: Composite price calculations
    - cross_above, cross_below: Signal crossing detection
    - above, below, between: Value comparison helpers
    - is_tick_mode, is_ohlc_mode, is_native_ohlc: Data mode detection
"""

__version__ = "1.0.0"

from .indicator import indicator
from .strategy import strategy, extract_strategy_scoped_indicators
from .script import script
from .inputs import input, Param
from .plotting import plot, hline, fill
from .tags import define_tag
from .styling import bar_color, wick_color, set_bar_color, plotshape
from .types import Source, DataMode, PlotType, Timeframe
from .context import (
    is_tick_mode,
    is_ohlc_mode,
    is_native_ohlc,
    get_source_data_type,
    price,
    on_tick,
    on_ohlc,
    either,
    # Global price series (Pine Script-style)
    open,
    high,
    low,
    close,
    volume,
    # Extended OHLC fields (order flow data)
    delta,
    vwap,
    # Composite prices
    hl2,
    hlc3,
    ohlc4,
)

# User indicator loader (call your indicators from strategies)
from .indicator_loader import (
    use_indicator,
    clear_indicator_cache,
    list_available_indicators,
    clear_used_indicators,
    get_used_indicators,
)

# Namespace-style indicator access: indicators.sma(period=14)
from .indicators_namespace import indicators

# Backtest results analysis (notebook-style analysis toolkit)
from .results import load_latest, load, BacktestResults

# Signal helper functions (standalone imports for cleaner code)
from .helpers import (
    cross_above,
    cross_below,
    above,
    below,
    between,
    rising,
    falling,
    barssince,
    valuewhen,
)

def __getattr__(name):
    """Allow importing dynamically-created PriceSeries for extra DataFrame columns.
    e.g., `from quant_charts import my_custom_column` works if 'my_custom_column'
    exists in the loaded DataFrame.
    """
    from .context import PriceSeries as _PS
    import quant_charts.context as _ctx
    obj = _ctx.__dict__.get(name)
    if isinstance(obj, _PS):
        return obj
    raise AttributeError(f"module 'quant_charts' has no attribute {name!r}")


__all__ = [
    # Decorators
    "indicator",
    "strategy",
    "extract_strategy_scoped_indicators",  # For extracting @indicator from strategy files
    "script",
    # Input system
    "input",
    "Param",  # Alias for input (avoids shadowing Python's builtin)
    # Plotting
    "plot",
    "hline",
    "fill",
    # Tags
    "define_tag",
    # Styling (bar coloring + shapes)
    "bar_color",
    "wick_color",
    "set_bar_color",
    "plotshape",
    # Types
    "Source",
    "DataMode",
    "PlotType",
    "Timeframe",
    # Data mode helpers
    "is_tick_mode",
    "is_ohlc_mode",
    "is_native_ohlc",
    "get_source_data_type",
    "price",
    "on_tick",
    "on_ohlc",
    "either",
    # Global price series (Pine Script-style)
    "open",
    "high",
    "low",
    "close",
    "volume",
    # Extended OHLC fields (order flow data)
    "delta",
    "vwap",
    # Composite prices
    "hl2",
    "hlc3",
    "ohlc4",
    # User indicator loader
    "use_indicator",
    # Namespace-style indicator access
    "indicators",
    # Backtest results analysis
    "load_latest",
    "load",
    "BacktestResults",
    # Signal helper functions
    "cross_above",
    "cross_below",
    "above",
    "below",
    "between",
    "rising",
    "falling",
    "barssince",
    "valuewhen",
]
