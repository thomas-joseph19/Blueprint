"""
Strategy decorator for Quant Charts

This module provides the @strategy decorator for creating trading strategies.
"""

import inspect
from typing import Any, Dict, Optional
from functools import wraps
from .inputs import InputParameter
from .plotting import reset_plots, get_plots
from .styling import reset_styles, get_bar_styles, get_shapes


class StrategyMetadata:
    """
    Metadata for a strategy
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        version: str = "1.0.0",
        overlay: bool = True,
        data_mode: str = "both",
        visualize: bool = True,
        timeframe: str = "tick",
    ):
        self.name = name
        self.description = description
        self.version = version
        self.overlay = overlay
        self.data_mode = data_mode
        self.visualize = visualize  # Whether to show plots on chart (toggleable in UI)
        self.timeframe = timeframe  # Default execution timeframe (user can override in UI if data_mode allows)
        self.script_type = "strategy"  # Used for file type detection

        # Compute allowed timeframes based on data_mode
        # Controls which timeframes the user can select in the UI
        all_ohlc = ["1s", "5s", "10s", "30s", "1m", "5m", "15m", "30m", "1h", "4h"]
        if self.data_mode == "tick":
            self.allowed_timeframes = ["tick"]
        elif self.data_mode == "ohlc":
            self.allowed_timeframes = all_ohlc
        else:  # "both" or default
            self.allowed_timeframes = ["tick"] + all_ohlc


def strategy(
    name: str,
    description: str = "",
    overlay: bool = True,
    version: str = "1.0.0",
    data_mode: str = None,
    visualize: bool = True,
    timeframe: str = "tick",
):
    """
    Decorator to mark a class as a trading strategy.

    Args:
        name: Display name of the strategy
        overlay: True to overlay on price chart, False for separate pane
        timeframe: Default execution timeframe (users can override in UI if data_mode allows).
                   "tick" (default) = raw tick data, no aggregation.
                   "1s"/"5s"/"10s"/"30s"/"1m"/"5m"/"15m"/"30m"/"1h"/"4h" = aggregate to OHLC bars.
        data_mode: Controls data compatibility AND which timeframes users can select in the UI:
                   "tick"  = tick data only, timeframe locked in UI
                   "ohlc"  = OHLC only, user selects OHLC timeframe in UI
                   "both"  = any data, user selects any timeframe in UI (default)
        visualize: Whether to show indicator plots on chart (default True, toggleable in UI)

    Example:
        ```python
        from quant_charts import strategy, input, indicators, cross_above, cross_below

        @strategy(name="MA Crossover", overlay=True, timeframe="1m", data_mode="both")
        class MACrossover:
            fast = input.int(10, "Fast Period", min=2, max=100)
            slow = input.int(30, "Slow Period", min=5, max=200)

            def calculate(self, df):
                fast_ma = indicators.sma(period=self.fast, color="#47E100")
                slow_ma = indicators.sma(period=self.slow, color="#FF5252")

                return {
                    'entry_long': cross_above(fast_ma, slow_ma),
                    'exit_long': cross_below(fast_ma, slow_ma),
                    'entry_short': cross_below(fast_ma, slow_ma),
                    'exit_short': cross_above(fast_ma, slow_ma),
                }
        ```
    """
    # Auto-infer data_mode from timeframe when not explicitly set
    effective_data_mode = data_mode if data_mode is not None else "both"

    def decorator(cls):
        # Store metadata on the class
        metadata = StrategyMetadata(name, description, version, overlay, effective_data_mode, visualize, timeframe)

        # Initialize parameters list on metadata
        metadata.parameters = []

        # Introspect class attributes to find input parameters
        for attr_name in dir(cls):
            if attr_name.startswith("_"):
                continue

            attr = getattr(cls, attr_name)
            if isinstance(attr, InputParameter):
                param_data = {
                    "name": attr_name,
                    "type": attr.type,
                    "default": attr.default.value if hasattr(attr.default, 'value') else attr.default,
                    "label": attr.label,
                }

                # Only include tooltip if it's not None (avoid JSON null)
                if attr.tooltip is not None:
                    param_data["tooltip"] = attr.tooltip

                # Add type-specific fields
                if hasattr(attr, "min") and attr.min is not None:
                    param_data["min"] = attr.min
                if hasattr(attr, "max") and attr.max is not None:
                    param_data["max"] = attr.max
                if hasattr(attr, "step"):
                    param_data["step"] = attr.step
                if hasattr(attr, "options") and attr.options is not None:
                    param_data["options"] = [
                        opt.value if hasattr(opt, 'value') else opt
                        for opt in attr.options
                    ]

                metadata.parameters.append(param_data)

        # Store metadata on class
        cls._strategy_metadata = metadata

        # Store original init
        original_init = cls.__init__ if hasattr(cls, '__init__') else None

        # Create new __init__ that accepts parameters
        def new_init(self, **params):
            import copy

            # Set parameter values from params dict
            for attr_name in dir(cls):
                if attr_name.startswith("_"):
                    continue
                attr = getattr(cls, attr_name)
                if isinstance(attr, InputParameter):
                    # Create instance-specific copy of the input parameter
                    param_copy = copy.copy(attr)

                    # Update value if provided in params
                    if attr_name in params:
                        param_copy.set_value(params[attr_name])

                    setattr(self, attr_name, param_copy)

            # Call original init if it exists
            if original_init:
                original_init(self)

        cls.__init__ = new_init

        # Wrap the calculate method
        if hasattr(cls, 'calculate'):
            original_calculate = cls.calculate

            @wraps(original_calculate)
            def wrapped_calculate(self, df):
                # Reset global plot and styling storage
                reset_plots()
                reset_styles()

                # Get input parameter values
                params = {}
                for attr_name in dir(self):
                    if attr_name.startswith("_"):
                        continue
                    attr = getattr(self, attr_name)
                    if isinstance(attr, InputParameter):
                        value = attr.get_value()
                        if hasattr(value, 'value'):
                            value = value.value
                        params[attr_name] = value

                # Set instance attributes to parameter values
                for param_name, param_value in params.items():
                    setattr(self, param_name, param_value)

                # Call original calculate
                signals = original_calculate(self, df)

                # Return result structure
                result = {
                    "overlay": metadata.overlay,
                    "visualize": metadata.visualize,
                    "series": get_plots(),
                    "signals": signals if signals else {},
                }

                # Collect bar styling and shapes (if user called bar_color/plotshape)
                bar_styles = get_bar_styles()
                if bar_styles:
                    result["barStyles"] = bar_styles
                shapes = get_shapes()
                if shapes:
                    result["shapes"] = shapes

                return result

            cls.calculate = wrapped_calculate

        return cls

    return decorator


def get_strategy_metadata(strategy_class) -> Optional[Dict[str, Any]]:
    """
    Extract metadata from a strategy class

    Args:
        strategy_class: The strategy class decorated with @strategy

    Returns:
        Dictionary containing metadata
    """
    if not hasattr(strategy_class, '_strategy_metadata'):
        return None

    metadata = strategy_class._strategy_metadata

    return {
        "name": metadata.name,
        "description": metadata.description,
        "overlay": metadata.overlay,
        "visualize": metadata.visualize,
        "version": metadata.version,
        "data_mode": metadata.data_mode,
        "timeframe": metadata.timeframe,
        "allowed_timeframes": metadata.allowed_timeframes,
        "script_type": metadata.script_type,
        "parameters": getattr(metadata, 'parameters', []),
    }


def extract_strategy_scoped_indicators(module) -> list:
    """
    Extract indicators defined inside a strategy file using @indicator decorator.

    This allows users to create indicators within strategy files that are
    private to that strategy. These indicators will appear as separate pillboxes
    on the chart when the strategy is added.

    Args:
        module: The loaded Python module (strategy file)

    Returns:
        List of dicts with indicator metadata:
        [
            {
                'name': 'Custom RSI',
                'metadata': {...},  # Full indicator metadata
                'isStrategyScoped': True,
                'indicatorClass': <class>  # The actual indicator class
            },
            ...
        ]

    Example strategy file with embedded indicator:
        ```python
        from quant_charts import strategy, indicator, input, plot

        @indicator(name="Custom RSI", overlay=False)
        class CustomRSI:
            period = input.int(14, "Period")

            def calculate(self, df):
                # Custom RSI calculation
                delta = df['close'].diff()
                gain = delta.where(delta > 0, 0).rolling(self.period).mean()
                loss = (-delta).where(delta < 0, 0).rolling(self.period).mean()
                rs = gain / loss
                rsi = 100 - (100 / (1 + rs))
                plot(rsi, name="RSI", color="#2962FF")
                return rsi

        @strategy(name="RSI Strategy")
        class RSIStrategy:
            rsi_threshold = input.int(30, "RSI Threshold")

            def calculate(self, df):
                rsi = use_indicator('CustomRSI')  # Use the embedded indicator
                return {'buy': rsi < self.rsi_threshold}
        ```
    """
    indicators = []

    for name, obj in inspect.getmembers(module, inspect.isclass):
        # Check if this class has indicator metadata (decorated with @indicator)
        if hasattr(obj, '_indicator_metadata'):
            # Only include indicators defined in this module (not imported)
            if obj.__module__ == module.__name__:
                metadata = obj._indicator_metadata

                # Build metadata dict for frontend
                indicator_data = {
                    'name': getattr(metadata, 'name', name),
                    'isStrategyScoped': True,
                    'indicatorClass': obj,
                    'metadata': {
                        'name': getattr(metadata, 'name', name),
                        'description': getattr(metadata, 'description', ''),
                        'overlay': getattr(metadata, 'overlay', True),
                        'data_mode': getattr(metadata, 'data_mode', 'both'),
                        'parameters': [],
                    }
                }

                # Extract parameters if available
                if hasattr(metadata, 'parameters'):
                    for param in metadata.parameters:
                        param_dict = {
                            'name': param.get('name', ''),
                            'type': param.get('type', 'int'),
                            'default': param.get('default'),
                            'label': param.get('label', param.get('name', '')),
                        }
                        if 'min' in param:
                            param_dict['min'] = param['min']
                        if 'max' in param:
                            param_dict['max'] = param['max']
                        if 'options' in param:
                            param_dict['options'] = param['options']
                        indicator_data['metadata']['parameters'].append(param_dict)

                indicators.append(indicator_data)

    return indicators
