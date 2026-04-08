"""
Bar styling and shape plotting functions for indicators and strategies.

This module provides candle coloring and shape marker capabilities,
similar to TradingView's barcolor() and plotshape() functions.

Example:
    from quant_charts import set_bar_color, plotshape, bar_color, wick_color

    # Color candles red where RSI is overbought
    set_bar_color(rsi > 70, "#ff0000")

    # Color candles green where RSI is oversold
    set_bar_color(rsi < 30, "#00ff00")

    # Plot triangles at crossover points
    plotshape(cross_above(fast_ma, slow_ma), shape="triangle_up", color="#00ff00")
    plotshape(cross_below(fast_ma, slow_ma), shape="triangle_down", color="#ff0000")

    # Full array-based coloring (one color per bar)
    colors = np.where(df['close'] > sma, "#22c55e", "#ef4444")
    bar_color(colors)
"""

from typing import Any, Optional, Union
import numpy as np
import pandas as pd

from .terminal_logger import TerminalLogger


# ─── Global Storage ───────────────────────────────────────────────────────────

_current_bar_styles = {
    "bodyColor": None,   # np.ndarray of object (hex strings or None)
    "wickColor": None,   # np.ndarray of object (hex strings or None)
    "count": 0,
}

_current_shapes = []  # list of shape dicts


def reset_styles():
    """Reset the global style storage (called before each calculation)."""
    global _current_bar_styles, _current_shapes
    _current_bar_styles = {
        "bodyColor": None,
        "wickColor": None,
        "count": 0,
    }
    _current_shapes = []


def get_bar_styles():
    """Get merged bar styles from the current calculation."""
    result = {}
    if _current_bar_styles["bodyColor"] is not None:
        result["bodyColor"] = _current_bar_styles["bodyColor"].tolist()
    if _current_bar_styles["wickColor"] is not None:
        result["wickColor"] = _current_bar_styles["wickColor"].tolist()
    if result:
        result["count"] = int(_current_bar_styles["count"])
    return result if result else None


def get_shapes():
    """Get all shapes from the current calculation."""
    return _current_shapes if _current_shapes else None


# ─── Helper ───────────────────────────────────────────────────────────────────

def _to_bool_array(condition: Any) -> np.ndarray:
    """Convert condition to a boolean numpy array."""
    if isinstance(condition, pd.Series):
        return condition.values.astype(bool)
    elif isinstance(condition, np.ndarray):
        return condition.astype(bool)
    return np.asarray(condition, dtype=bool)


def _ensure_color_array(n: int, field: str) -> np.ndarray:
    """Ensure the global color array exists and has the right size."""
    global _current_bar_styles
    if _current_bar_styles[field] is None:
        _current_bar_styles[field] = np.full(n, None, dtype=object)
        _current_bar_styles["count"] = max(_current_bar_styles["count"], n)
    return _current_bar_styles[field]


# ─── Public API: Array-Based ──────────────────────────────────────────────────

def bar_color(colors: Any):
    """
    Set candle body color per bar using an array of hex color strings.

    Args:
        colors: Array-like of hex color strings (e.g., "#ff0000") or None per bar.
                None values keep the default chart color.

    Example:
        # Color based on close vs SMA
        colors = np.where(df['close'] > sma, "#22c55e", "#ef4444")
        bar_color(colors)

        # Using pandas conditions
        colors = pd.Series(None, index=df.index, dtype=object)
        colors[rsi > 70] = "#ef4444"
        colors[rsi < 30] = "#22c55e"
        bar_color(colors)
    """
    global _current_bar_styles
    TerminalLogger.step("Setting bar colors")

    if isinstance(colors, pd.Series):
        arr = colors.values.astype(object)
    elif isinstance(colors, np.ndarray):
        arr = colors.astype(object)
    else:
        arr = np.asarray(colors, dtype=object)

    _current_bar_styles["bodyColor"] = arr
    _current_bar_styles["count"] = max(_current_bar_styles["count"], len(arr))


def wick_color(colors: Any):
    """
    Set candle wick color per bar using an array of hex color strings.

    Args:
        colors: Array-like of hex color strings or None per bar.

    Example:
        wick_color(np.where(volume > avg_vol, "#ffffff", None))
    """
    global _current_bar_styles
    TerminalLogger.step("Setting wick colors")

    if isinstance(colors, pd.Series):
        arr = colors.values.astype(object)
    elif isinstance(colors, np.ndarray):
        arr = colors.astype(object)
    else:
        arr = np.asarray(colors, dtype=object)

    _current_bar_styles["wickColor"] = arr
    _current_bar_styles["count"] = max(_current_bar_styles["count"], len(arr))


# ─── Public API: Condition-Based ──────────────────────────────────────────────

def set_bar_color(
    condition: Any,
    color: str,
    wick: Optional[str] = None,
):
    """
    Set candle color where a boolean condition is True.

    Multiple calls are composable — later calls override earlier ones
    for bars where the condition is True (last-writer-wins).

    Args:
        condition: Boolean array-like. Bars where True get the color.
        color: Hex color string for the candle body (e.g., "#ff0000").
        wick: Optional hex color string for the wick. If None, wick keeps default.

    Example:
        set_bar_color(rsi > 70, "#ef4444")           # Red when overbought
        set_bar_color(rsi < 30, "#22c55e")            # Green when oversold
        set_bar_color(rsi > 70, "#ef4444", wick="#ff6666")  # Red body + lighter wick
    """
    global _current_bar_styles
    TerminalLogger.step(f"Setting bar color: {color}")

    mask = _to_bool_array(condition)
    n = len(mask)

    body_arr = _ensure_color_array(n, "bodyColor")
    body_arr[mask] = color

    if wick is not None:
        wick_arr = _ensure_color_array(n, "wickColor")
        wick_arr[mask] = wick


# ─── Public API: Shape Plotting ───────────────────────────────────────────────

VALID_SHAPES = {
    "triangle_up", "triangle_down",
    "circle", "diamond", "square",
    "arrow_up", "arrow_down", "cross",
}

VALID_LOCATIONS = {"above", "below", "at"}
VALID_SIZES = {"small", "medium", "large"}


def plotshape(
    condition: Any,
    shape: str = "triangle_up",
    location: str = "above",
    color: str = "#00ff00",
    size: str = "small",
    text: Optional[str] = None,
):
    """
    Plot a shape marker at bars where condition is True.

    Args:
        condition: Boolean array-like. Shapes appear where True.
        shape: Shape type. One of: triangle_up, triangle_down, circle,
               diamond, square, arrow_up, arrow_down, cross.
        location: Where to draw relative to the bar.
                  "above" = above the high, "below" = below the low, "at" = at close.
        color: Hex color string for the shape.
        size: Shape size. One of: small, medium, large.
        text: Optional text label to display near the shape.

    Example:
        plotshape(cross_above(fast, slow), shape="triangle_up", color="#22c55e")
        plotshape(cross_below(fast, slow), shape="triangle_down",
                  location="below", color="#ef4444")
        plotshape(volume_spike, shape="diamond", color="#e0af68", text="VOL")
    """
    global _current_shapes

    if shape not in VALID_SHAPES:
        raise ValueError(f"Invalid shape '{shape}'. Must be one of: {VALID_SHAPES}")
    if location not in VALID_LOCATIONS:
        raise ValueError(f"Invalid location '{location}'. Must be one of: {VALID_LOCATIONS}")
    if size not in VALID_SIZES:
        raise ValueError(f"Invalid size '{size}'. Must be one of: {VALID_SIZES}")

    mask = _to_bool_array(condition)
    indices = np.where(mask)[0].astype(np.int64).tolist()

    if not indices:
        TerminalLogger.debug(f"plotshape: no bars match condition for shape '{shape}'")
        return

    TerminalLogger.step(f"Plotting {len(indices)} shapes: {shape}")

    _current_shapes.append({
        "indices": indices,
        "shape": shape,
        "location": location,
        "color": color,
        "size": size,
        "text": text,
    })
