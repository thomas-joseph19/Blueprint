"""
Indicator decorator for Quant Charts

This module provides the @indicator decorator for creating technical indicators
in a simple, declarative way similar to TradingView's PineScript.

Supports both class-based and function-based indicators:

Class-based (traditional):
    @indicator("SMA", overlay=True)
    class SMA:
        period = input.int(20, "Period", min=1, max=500)
        def calculate(self, df):
            sma = close.rolling(self.period).mean()
            plot(sma, "SMA", color="#2962FF")

Function-based (Pine Script-like):
    @indicator("SMA", overlay=True)
    def sma(
        period: int = input.int(20, "Period", min=1, max=500),
        color: str = input.color("#2962FF", "Color")
    ):
        result = close.rolling(period).mean()
        plot(result, f"SMA({period})", color=color)
"""

import inspect
import json
from typing import Any, Dict, Optional, Callable, Union
from functools import wraps
from .inputs import InputParameter
from .plotting import reset_plots, get_plots
from .styling import reset_styles, get_bar_styles, get_shapes
from .tags import reset_tag_config, get_tag_config, set_tag_expressions, auto_generate_tag_config
from .tag_extraction import extract_tag_expressions


class IndicatorMetadata:
    """
    Metadata for an indicator
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        overlay: bool = True,
        version: str = "1.0.0",
        data_mode: str = "both",
        timeframe: str = "tick",
    ):
        self.name = name
        self.description = description
        self.overlay = overlay
        self.version = version
        self.data_mode = data_mode  # "tick", "ohlc", or "both"
        self.timeframe = timeframe  # "tick" = visible on all chart timeframes, "1m"/"5m"/etc. = only at that timeframe
        self.parameters = []
        self.script_type = "indicator"  # Used for file type detection

        # Compute allowed timeframes based on data_mode
        all_ohlc = ["1s", "5s", "10s", "30s", "1m", "5m", "15m", "30m", "1h", "4h"]
        if self.data_mode == "tick":
            self.allowed_timeframes = ["tick"]
        elif self.data_mode == "ohlc":
            self.allowed_timeframes = all_ohlc
        else:  # "both" or default
            self.allowed_timeframes = ["tick"] + all_ohlc


def indicator(
    name: str,
    description: str = "",
    overlay: bool = True,
    version: str = "1.0.0",
    data_mode: str = "both",
    timeframe: str = "tick",
):
    """
    Decorator to mark a class as an indicator.

    Args:
        name: Display name of the indicator
        description: Description of what the indicator does
        overlay: True to overlay on price chart, False for separate pane
        version: Version string
        data_mode: Controls data compatibility AND which timeframes users can select in the UI:
            - "both" (default): Works with both tick and OHLC data. User can select any timeframe.
            - "tick": Only works with tick data (bid/ask/spread). Timeframe locked in UI.
            - "ohlc": Only works with OHLC bars. User selects OHLC timeframe in UI.
        timeframe: Default visibility timeframe:
            - "tick" (default): Visible on all chart timeframes
            - "1m", "5m", "15m", "1h", etc.: Only visible when the chart matches this timeframe.
              Users can override via input.timeframe() parameter.

    Example:
        ```python
        from quant_charts import indicator, input, plot, price, DataMode

        @indicator(
            name="Simple Moving Average",
            description="Calculate moving average of price",
            overlay=True,
            data_mode=DataMode.BOTH,  # Works with tick and OHLC
        )
        class SMA:
            period = input.int(default=20, label="Period", min=1, max=200)

            def calculate(self, df):
                # Use price() for automatic tick/OHLC compatibility
                sma = price().rolling(window=self.period).mean()
                plot(sma, name="SMA", color="#2962FF")
        ```
    """
    # Convert DataMode/Timeframe enums to string if needed
    dm = data_mode.value if hasattr(data_mode, 'value') else data_mode
    tf = timeframe.value if hasattr(timeframe, 'value') else timeframe

    def decorator(target):
        # Check if target is a function or class
        if inspect.isfunction(target):
            return _wrap_function(target, name, description, overlay, version, dm, tf)
        elif inspect.isclass(target):
            return _wrap_class(target, name, description, overlay, version, dm, tf)
        else:
            raise TypeError("@indicator must decorate a class or function")

    return decorator


def _wrap_function(func, name, description, overlay, version, data_mode, timeframe="tick"):
    """
    Wrap a function-based indicator to create a class-compatible interface.

    Function-based indicators use parameters as function arguments with input defaults:

        @indicator("SMA", overlay=True)
        def sma(
            period: int = input.int(20, "Period", min=1, max=500),
            color: str = input.color("#2962FF", "Color")
        ):
            result = close.rolling(period).mean()
            plot(result, f"SMA({period})", color=color)
    """
    # Extract tag expressions at decoration time (once, not per execution)
    tag_expressions = extract_tag_expressions(func)

    # Create metadata
    metadata = IndicatorMetadata(name, description, overlay, version, data_mode, timeframe)

    # Extract parameters from function signature
    sig = inspect.signature(func)
    for param_name, param in sig.parameters.items():
        if isinstance(param.default, InputParameter):
            input_param = param.default
            param_data = {
                "name": param_name,
                "type": input_param.type,
                "default": input_param.default.value if hasattr(input_param.default, 'value') else input_param.default,
                "label": input_param.label,
            }

            if input_param.tooltip is not None:
                param_data["tooltip"] = input_param.tooltip
            if hasattr(input_param, "min") and input_param.min is not None:
                param_data["min"] = input_param.min
            if hasattr(input_param, "max") and input_param.max is not None:
                param_data["max"] = input_param.max
            if hasattr(input_param, "step"):
                param_data["step"] = input_param.step
            if hasattr(input_param, "options") and input_param.options is not None:
                param_data["options"] = [
                    opt.value if hasattr(opt, 'value') else opt
                    for opt in input_param.options
                ]

            metadata.parameters.append(param_data)

    # Create a wrapper class that's compatible with the executor
    class FunctionIndicatorWrapper:
        _indicator_metadata = metadata
        _tag_expressions = tag_expressions  # Store for auto-generation

        def __init__(self, **params):
            self.params = params
            # Set parameter values with defaults from signature
            for param_name, param in sig.parameters.items():
                if isinstance(param.default, InputParameter):
                    if param_name in params:
                        setattr(self, param_name, params[param_name])
                    else:
                        default = param.default.default
                        if hasattr(default, 'value'):
                            default = default.value
                        setattr(self, param_name, default)

        def calculate(self, df):
            # Reset global plot, styling, and tag config storage
            reset_plots()
            reset_styles()
            reset_tag_config()

            # Set tag expressions for auto-generation
            set_tag_expressions(self._tag_expressions)

            # Build kwargs from instance attributes
            kwargs = {}
            for param_name in sig.parameters:
                if hasattr(self, param_name):
                    kwargs[param_name] = getattr(self, param_name)

            # Call the user function
            tags_result = func(**kwargs)

            # Process tags using DENSE format: {tag_name: [bool, bool, ...]}
            # PERF: Store numpy arrays, defer .tolist() until output format is known
            tags = {}
            tag_names = []
            if tags_result and isinstance(tags_result, dict):
                import pandas as pd
                import numpy as np
                tag_names = list(tags_result.keys())

                for tag_name, tag_series in tags_result.items():
                    # Convert to numpy boolean array
                    if isinstance(tag_series, pd.Series):
                        arr = tag_series.values
                        if arr.dtype != bool:
                            arr = arr.astype(bool)
                    elif hasattr(tag_series, '__getitem__'):
                        arr = np.asarray(tag_series, dtype=bool)
                    else:
                        continue

                    # PERF: Store numpy array, not list - conversion deferred
                    # For 1M values: ~10ms vs ~1000ms
                    if np.any(arr):
                        tags[tag_name] = arr  # Store numpy, not .tolist()

            # Get explicit configs and auto-generate for any missing
            # Pass kwargs so parameter values can be substituted in descriptions
            explicit_config = get_tag_config()
            auto_config = auto_generate_tag_config(tag_names, kwargs)
            merged_config = {**auto_config, **explicit_config}  # Explicit wins

            result = {
                "overlay": metadata.overlay,
                "series": get_plots(),
                "tags": tags,
                "tagConfig": merged_config,
            }

            # Collect bar styling and shapes (if user called bar_color/plotshape)
            bar_styles = get_bar_styles()
            if bar_styles:
                result["barStyles"] = bar_styles
            shapes = get_shapes()
            if shapes:
                result["shapes"] = shapes

            return result

    # Preserve function name for debugging
    FunctionIndicatorWrapper.__name__ = func.__name__
    FunctionIndicatorWrapper.__doc__ = func.__doc__

    return FunctionIndicatorWrapper


def _wrap_class(cls, name, description, overlay, version, data_mode, timeframe="tick"):
    """Wrap a class-based indicator (original implementation)."""
    # Store metadata on the class
    metadata = IndicatorMetadata(name, description, overlay, version, data_mode, timeframe)

    # Extract tag expressions from calculate method if it exists
    tag_expressions = {}
    if hasattr(cls, 'calculate'):
        tag_expressions = extract_tag_expressions(cls.calculate)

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

    # Store metadata and tag expressions on class
    cls._indicator_metadata = metadata
    cls._tag_expressions = tag_expressions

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

    # Wrap the calculate method to handle plotting
    if hasattr(cls, 'calculate'):
        original_calculate = cls.calculate

        @wraps(original_calculate)
        def wrapped_calculate(self, df):
            import time
            _t0 = time.perf_counter()

            # Reset global plot, styling, and tag config storage
            reset_plots()
            reset_styles()
            reset_tag_config()

            # Set tag expressions for auto-generation
            set_tag_expressions(cls._tag_expressions)

            _t1 = time.perf_counter()

            # Get input parameter values as simple dict
            params = {}
            for attr_name in dir(self):
                if attr_name.startswith("_"):
                    continue
                attr = getattr(self, attr_name)
                if isinstance(attr, InputParameter):
                    value = attr.get_value()
                    # Convert Source enum to string
                    if hasattr(value, 'value'):
                        value = value.value
                    params[attr_name] = value

            # Set instance attributes to parameter values for easy access
            for param_name, param_value in params.items():
                setattr(self, param_name, param_value)

            _t2 = time.perf_counter()

            # Call original calculate
            tags_result = original_calculate(self, df)

            _t3 = time.perf_counter()

            # Convert tag dict to DENSE format: {tag_name: [bool, bool, ...]}
            # PERF: Boolean .tolist() is fast (Python True/False are singletons)
            # Sparse format with .tolist() on int64 indices is 10+ seconds for 500K items!
            tags = {}
            tag_names = []

            if tags_result and isinstance(tags_result, dict) and len(tags_result) > 0:
                import pandas as pd
                import numpy as np
                tag_names = list(tags_result.keys())

                for tag_name, tag_series in tags_result.items():
                    # Convert to numpy boolean array
                    if isinstance(tag_series, pd.Series):
                        arr = tag_series.values
                        if arr.dtype != bool:
                            arr = arr.astype(bool)
                    elif hasattr(tag_series, '__getitem__'):
                        arr = np.asarray(tag_series, dtype=bool)
                    else:
                        continue

                    # PERF: Store numpy array, not list - conversion deferred
                    # For 1M values: ~10ms vs ~1000ms
                    if np.any(arr):  # Only include if at least one True
                        tags[tag_name] = arr  # Store numpy, not .tolist()

            _t4 = time.perf_counter()

            # Get explicit configs and auto-generate for any missing
            # Pass params so parameter values can be substituted in descriptions
            explicit_config = get_tag_config()
            auto_config = auto_generate_tag_config(tag_names, params)
            merged_config = {**auto_config, **explicit_config}  # Explicit wins

            _t5 = time.perf_counter()

            # PERF: Log timing breakdown to stderr (skip in batch/optimization mode)
            from .indicator_loader import _batch_mode
            if not _batch_mode:
                import sys
                print(
                    f"[PERF:Indicator] {cls.__name__} wrapped_calculate: "
                    f"reset={(_t1-_t0)*1000:.0f}ms, "
                    f"params={(_t2-_t1)*1000:.0f}ms, "
                    f"calculate={(_t3-_t2)*1000:.0f}ms, "
                    f"tagConvert={(_t4-_t3)*1000:.0f}ms, "
                    f"tagConfig={(_t5-_t4)*1000:.0f}ms, "
                    f"total={(_t5-_t0)*1000:.0f}ms",
                    file=sys.stderr
                )

            result = {
                "overlay": metadata.overlay,
                "series": get_plots(),
                "tags": tags,
                "tagConfig": merged_config,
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


def get_indicator_metadata(indicator_class) -> Optional[Dict[str, Any]]:
    """
    Extract metadata from an indicator class

    Args:
        indicator_class: The indicator class decorated with @indicator

    Returns:
        Dictionary containing metadata in the format expected by Quant Charts
    """
    if not hasattr(indicator_class, '_indicator_metadata'):
        return None

    metadata = indicator_class._indicator_metadata

    return {
        "name": metadata.name,
        "description": metadata.description,
        "overlay": metadata.overlay,
        "version": metadata.version,
        "script_type": metadata.script_type,
        "data_mode": metadata.data_mode,  # "tick", "ohlc", or "both"
        "timeframe": metadata.timeframe,  # "tick" = visible on all chart timeframes, "1m"/"5m"/etc. = specific
        "allowed_timeframes": metadata.allowed_timeframes,
        "parameters": metadata.parameters,
        "plots": [],  # Plots are determined at execution time, not metadata extraction
    }
