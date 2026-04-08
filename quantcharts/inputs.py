"""
Input parameter system for indicators and strategies

This module provides a declarative way to define parameters for indicators,
similar to TradingView's input() function.
"""

from typing import Any, Optional, List
from .types import Source


class InputParameter:
    """
    Base class for input parameters
    """

    def __init__(
        self,
        default: Any,
        label: str,
        tooltip: Optional[str] = None,
    ):
        self.default = default
        self.label = label
        self.tooltip = tooltip
        self._value = default  # Internal value storage

    def get_value(self):
        """Get the current value of this parameter"""
        return self._value

    def set_value(self, value: Any):
        """Set the value of this parameter"""
        self._value = value


class IntInput(InputParameter):
    """Integer input parameter"""

    def __init__(
        self,
        default: int,
        label: str,
        min: Optional[int] = None,
        max: Optional[int] = None,
        step: int = 1,
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "int"
        self.min = min
        self.max = max
        self.step = step

    def set_value(self, value: Any):
        """Set value with validation"""
        val = int(value)
        if self.min is not None and val < self.min:
            val = self.min
        if self.max is not None and val > self.max:
            val = self.max
        self._value = val


class FloatInput(InputParameter):
    """Float input parameter"""

    def __init__(
        self,
        default: float,
        label: str,
        min: Optional[float] = None,
        max: Optional[float] = None,
        step: float = 0.1,
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "float"
        self.min = min
        self.max = max
        self.step = step

    def set_value(self, value: Any):
        """Set value with validation"""
        val = float(value)
        if self.min is not None and val < self.min:
            val = self.min
        if self.max is not None and val > self.max:
            val = self.max
        self._value = val


class BoolInput(InputParameter):
    """Boolean input parameter"""

    def __init__(
        self,
        default: bool,
        label: str,
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "bool"

    def set_value(self, value: Any):
        """Set value with conversion"""
        self._value = bool(value)


class StringInput(InputParameter):
    """String input parameter"""

    def __init__(
        self,
        default: str,
        label: str,
        options: Optional[List[str]] = None,
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "string"
        self.options = options

    def set_value(self, value: Any):
        """Set value with validation"""
        val = str(value)
        if self.options is not None and val not in self.options:
            val = self.default
        self._value = val


class SourceInput(InputParameter):
    """Data source input parameter"""

    def __init__(
        self,
        default: Source = Source.CLOSE,
        label: str = "Source",
        options: Optional[List[Source]] = None,
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "source"
        self.options = options or [
            Source.OPEN,
            Source.HIGH,
            Source.LOW,
            Source.CLOSE,
        ]

    def set_value(self, value: Any):
        """Set value with validation"""
        if isinstance(value, Source):
            self._value = value
        elif isinstance(value, str):
            try:
                self._value = Source(value)
            except ValueError:
                self._value = self.default
        else:
            self._value = self.default


class ColorInput(InputParameter):
    """Color input parameter"""

    def __init__(
        self,
        default: str = "#2962FF",
        label: str = "Color",
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "color"

    def set_value(self, value: Any):
        """Set value with validation"""
        val = str(value)
        # Basic hex color validation
        if val.startswith("#") and len(val) in [4, 7, 9]:
            self._value = val
        else:
            self._value = self.default


class TimeframeInput(InputParameter):
    """Timeframe input parameter"""

    ALL_TIMEFRAMES = [
        "tick", "1s", "5s", "10s", "30s",
        "1m", "5m", "15m", "30m",
        "1h", "4h",
    ]

    def __init__(
        self,
        default: str = "tick",
        label: str = "Timeframe",
        options: Optional[List[str]] = None,
        tooltip: Optional[str] = None,
    ):
        super().__init__(default, label, tooltip)
        self.type = "timeframe"
        self.options = options or self.ALL_TIMEFRAMES

    def set_value(self, value: Any):
        """Set value with validation"""
        val = str(value.value if hasattr(value, 'value') else value)
        if val in (self.options or self.ALL_TIMEFRAMES):
            self._value = val
        else:
            self._value = self.default


class InputFactory:
    """
    Factory class for creating input parameters.

    This provides a simple way to add user-adjustable parameters
    to your indicators, similar to TradingView's input() function.

    Parameters appear in the indicator settings panel where users
    can customize values without editing code.

    Example:
        from quant_charts import input

        period = input.int(20, "Period", min=1, max=500)
        color = input.color("#2962FF", "Line Color")
    """

    @staticmethod
    def int(
        default: int,
        label: str,
        min: Optional[int] = None,
        max: Optional[int] = None,
        step: int = 1,
        tooltip: Optional[str] = None,
    ) -> IntInput:
        """
        Create an integer parameter.

        Creates a number input in the settings panel.

        Args:
            default: Initial value (e.g., 14 for RSI period)
            label: Display name shown in settings
            min: Minimum allowed value (optional)
            max: Maximum allowed value (optional)
            step: Increment step (default: 1)
            tooltip: Help text shown on hover

        Example:
            period = input.int(20, "Period", min=1, max=500)
            lookback = input.int(100, "Lookback", min=10, max=1000, step=10)
        """
        return IntInput(default, label, min, max, step, tooltip)

    @staticmethod
    def float(
        default: float,
        label: str,
        min: Optional[float] = None,
        max: Optional[float] = None,
        step: float = 0.1,
        tooltip: Optional[str] = None,
    ) -> FloatInput:
        """
        Create a decimal parameter.

        Creates a decimal number input for precise values.
        Perfect for multipliers, thresholds, and percentages.

        Args:
            default: Initial value (e.g., 2.0 for std dev multiplier)
            label: Display name shown in settings
            min: Minimum allowed value (optional)
            max: Maximum allowed value (optional)
            step: Increment step (default: 0.1)
            tooltip: Help text shown on hover

        Example:
            std_dev = input.float(2.0, "Std Dev", min=0.5, max=5.0)
            threshold = input.float(0.5, "Threshold %", min=0.01, max=10.0)
        """
        return FloatInput(default, label, min, max, step, tooltip)

    @staticmethod
    def bool(
        default: bool,
        label: str,
        tooltip: Optional[str] = None,
    ) -> BoolInput:
        """
        Create a toggle parameter.

        Creates a checkbox/toggle in settings.
        Perfect for enabling/disabling features.

        Args:
            default: Initial value (True or False)
            label: Display name shown in settings
            tooltip: Help text shown on hover

        Example:
            show_fill = input.bool(True, "Show Fill")
            show_signals = input.bool(False, "Show Signals")
        """
        return BoolInput(default, label, tooltip)

    @staticmethod
    def string(
        default: str,
        label: str,
        options: Optional[List[str]] = None,
        tooltip: Optional[str] = None,
    ) -> StringInput:
        """
        Create a dropdown or text parameter.

        Creates a dropdown menu if options provided,
        or a text input otherwise.

        Args:
            default: Initial value (must be in options if provided)
            label: Display name shown in settings
            options: List of choices for dropdown (optional)
            tooltip: Help text shown on hover

        Example:
            ma_type = input.string("SMA", "Type", options=["SMA", "EMA", "WMA"])
            custom_name = input.string("My MA", "Label")  # Text input
        """
        return StringInput(default, label, options, tooltip)

    @staticmethod
    def source(
        default: Source = Source.CLOSE,
        label: str = "Source",
        options: Optional[List[Source]] = None,
        tooltip: Optional[str] = None,
    ) -> SourceInput:
        """
        Create a price source selector.

        Lets users choose which price to use for calculations.
        Creates a dropdown with available price sources.

        Args:
            default: Initial source (use Source enum)
            label: Display name shown in settings
            options: Limit available sources (optional)
            tooltip: Help text shown on hover

        Available sources:
            Source.CLOSE, Source.OPEN, Source.HIGH, Source.LOW,
            Source.HL2, Source.HLC3, Source.OHLC4

        Example:
            src = input.source(Source.CLOSE, "Price Source")
        """
        return SourceInput(default, label, options, tooltip)

    @staticmethod
    def color(
        default: str = "#2962FF",
        label: str = "Color",
        tooltip: Optional[str] = None,
    ) -> ColorInput:
        """
        Create a color picker parameter.

        Creates a color picker in settings.

        Args:
            default: Initial hex color (e.g., "#2962FF")
            label: Display name shown in settings
            tooltip: Help text shown on hover

        Common colors:
            #2962FF - Blue (default)
            #26A69A - Green (bullish)
            #EF5350 - Red (bearish)
            #FF9800 - Orange
            #9C27B0 - Purple

        Example:
            line_color = input.color("#2962FF", "Line Color")
            fill_color = input.color("#26A69A", "Fill Color")
        """
        return ColorInput(default, label, tooltip)

    @staticmethod
    def timeframe(
        default: str = "tick",
        label: str = "Timeframe",
        options: Optional[List[str]] = None,
        tooltip: Optional[str] = None,
    ) -> TimeframeInput:
        """
        Create a timeframe selector parameter.

        Creates a dropdown in the settings panel for selecting timeframes.
        For indicators, this controls visibility — the indicator is only shown
        when the chart matches this timeframe. "tick" means visible on all timeframes.

        Args:
            default: Initial timeframe (e.g., "tick", "1m", "5m", "1h")
            label: Display name shown in settings
            options: Limit available timeframes (optional, defaults to all)
            tooltip: Help text shown on hover

        Available timeframes:
            "tick" (raw data), "1s", "5s", "10s", "30s",
            "1m", "5m", "15m", "30m", "1h", "4h"

        Example:
            tf = input.timeframe("5m", "Indicator Timeframe")
        """
        return TimeframeInput(default, label, options, tooltip)


# Create singleton instance for easy access
# Usage: input.int(), input.float(), input.color(), etc.
input = InputFactory()

# Alias to avoid shadowing Python's builtin input() function
# Usage: Param.int(), Param.float(), Param.color(), etc.
Param = InputFactory()
