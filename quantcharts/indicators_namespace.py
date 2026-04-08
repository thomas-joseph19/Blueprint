"""
Indicators namespace for Quant Charts

Provides a namespace-style interface to call user indicators:
    indicators.sma(period=14)
    indicators.rsi(period=14, color="#FF0000")

This is syntactic sugar over use_indicator() for cleaner strategy code.
"""

from .indicator_loader import use_indicator, list_available_indicators
from .terminal_logger import TerminalLogger


class _IndicatorProxy:
    """
    Proxy that allows indicators.sma(period=14) style calls.

    Any attribute access returns a callable that invokes use_indicator.
    """

    def __getattr__(self, name: str):
        """
        Return a callable that invokes the named indicator.

        Args:
            name: The indicator name (e.g., 'sma', 'rsi')

        Returns:
            Callable that passes kwargs to use_indicator
        """
        def indicator_caller(**kwargs):
            # Skip logging in batch mode (optimization workers) for performance
            from . import indicator_loader
            if not indicator_loader._batch_mode:
                if kwargs:
                    param_str = ", ".join(f"{k}={v}" for k, v in kwargs.items())
                    TerminalLogger.step(f"Computing indicators.{name}({param_str})")
                else:
                    TerminalLogger.step(f"Computing indicators.{name}()")
            return use_indicator(name, **kwargs)

        return indicator_caller

    def __dir__(self):
        """
        Return list of available indicators for autocomplete.
        """
        try:
            return list_available_indicators()
        except Exception:
            return []


# Singleton instance
indicators = _IndicatorProxy()
