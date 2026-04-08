"""
Plotting functions for indicators and strategies

This module provides plotting capabilities similar to TradingView's plot() function.
"""

from typing import Optional, Any
import pandas as pd
from .types import PlotType
from .terminal_logger import TerminalLogger


# Global plot storage for current calculation
_current_plots = []


def reset_plots():
    """Reset the global plot storage (called before each calculation)"""
    global _current_plots
    _current_plots = []


def get_plots():
    """Get all plots from the current calculation"""
    return _current_plots


def plot(
    series: Any,
    name: str,
    color: str = "#2962FF",
    linewidth: int = 2,
    plot_type: PlotType = PlotType.LINE,
    opacity: int = 100,
    visible: bool = True,
):
    """
    Plot a data series on the chart

    Args:
        series: Pandas Series or array-like data to plot
        name: Name of the plot (used in legend)
        color: Hex color string (e.g., "#2962FF")
        linewidth: Line width in pixels
        plot_type: Type of plot visualization
        opacity: Opacity percentage (0-100)
        visible: Whether the plot is initially visible

    Example:
        ```python
        sma = df['close'].rolling(window=20).mean()
        plot(sma, name="SMA", color="#2962FF", linewidth=2)
        ```
    """
    global _current_plots
    import numpy as np

    # Log the plot call
    TerminalLogger.step(f"Plotting series: {name}")

    # PERF: Store raw numpy array, defer conversion until we know output format
    # This avoids the expensive .tolist() when binary output will be used
    # For 1M values: ~10ms vs ~2500ms (250x faster)
    if hasattr(series, '_values'):
        # FastSeries - get underlying numpy directly
        raw_data = series._values
    elif hasattr(series, 'values'):
        # pandas Series
        raw_data = series.values
    elif isinstance(series, np.ndarray):
        raw_data = series
    else:
        raw_data = np.asarray(series, dtype=np.float64)

    plot_data = {
        "name": name,
        "type": str(plot_type),
        "color": color,
        "lineWidth": linewidth,
        "opacity": opacity,
        "visible": visible,
        "data": raw_data,  # Store numpy array, not list
        "_is_numpy": True,  # Flag for downstream code
    }

    _current_plots.append(plot_data)


def hline(
    value: float,
    name: str,
    color: str = "#787B86",
    linewidth: int = 1,
    linestyle: str = "solid",
    visible: bool = True,
):
    """
    Plot a horizontal line at a fixed value

    Args:
        value: Y-axis value for the horizontal line
        name: Name of the line (used in legend)
        color: Hex color string
        linewidth: Line width in pixels
        linestyle: Line style ("solid", "dashed", "dotted")
        visible: Whether the line is initially visible

    Example:
        ```python
        hline(30, name="Oversold", color="#E91E63", linestyle="dashed")
        hline(70, name="Overbought", color="#E91E63", linestyle="dashed")
        ```
    """
    global _current_plots

    TerminalLogger.debug(f"Adding hline: {name} at {value}")

    _current_plots.append({
        "name": name,
        "type": "hline",
        "value": value,
        "color": color,
        "lineWidth": linewidth,
        "lineStyle": linestyle,
        "visible": visible,
    })


def fill(
    series1_name: str,
    series2_name: str,
    color: str,
    opacity: int = 20,
):
    """
    Fill area between two plot series

    Args:
        series1_name: Name of the first series
        series2_name: Name of the second series
        color: Fill color (hex string)
        opacity: Fill opacity percentage (0-100)

    Example:
        ```python
        plot(upper_band, name="Upper")
        plot(lower_band, name="Lower")
        fill("Upper", "Lower", color="#2962FF", opacity=10)
        ```
    """
    global _current_plots

    TerminalLogger.debug(f"Adding fill between: {series1_name} and {series2_name}")

    _current_plots.append({
        "type": "fill",
        "series1": series1_name,
        "series2": series2_name,
        "color": color,
        "opacity": opacity,
    })
