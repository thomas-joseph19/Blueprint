"""
Tag configuration for indicators

Supports:
1. Automatic generation from return dict (simple case - recommended)
2. Explicit define_tag() calls (for custom descriptions/colors)

Simple usage (auto-generated):
    @indicator("RSI", overlay=False)
    def rsi(period=input.int(14), overbought=input.int(70), oversold=input.int(30)):
        rsi_value = calculate_rsi(close, period)
        plot(rsi_value, "RSI")

        # Tags auto-configured from return dict:
        # - Label: "Overbought" / "Oversold"
        # - Description: "rsi_value > overbought" / "rsi_value < oversold"
        # - Color: red / green (from defaults)
        return {
            "overbought": rsi_value > overbought,
            "oversold": rsi_value < oversold,
        }

Advanced usage (custom config):
    define_tag("overbought", "RSI exceeded 70", label="OB", color="#FF0000")
    return {"overbought": rsi > 70}
"""

from typing import Optional, Dict, List

# Global tag config storage for current calculation
_current_tag_config: Dict[str, dict] = {}

# Extracted expressions from AST (set by decorator at decoration time)
_tag_expressions: Dict[str, str] = {}


# Default colors for common tag patterns
DEFAULT_TAG_COLORS = {
    # Overbought/Oversold patterns
    'overbought': '#DC2626',  # Red
    'oversold': '#16A34A',    # Green

    # Position patterns
    'above': '#22C55E',       # Green
    'below': '#EF4444',       # Red
    'above_sma': '#22C55E',
    'below_sma': '#EF4444',
    'above_ema': '#22C55E',
    'below_ema': '#EF4444',
    'above_ma': '#22C55E',
    'below_ma': '#EF4444',

    # Crossover patterns
    'bullish_cross': '#22C55E',
    'bearish_cross': '#EF4444',
    'cross_above': '#10B981',
    'cross_below': '#F97316',
    'golden_cross': '#FFD700',
    'death_cross': '#DC2626',

    # Momentum patterns
    'bullish': '#22C55E',
    'bearish': '#EF4444',
    'positive': '#22C55E',
    'negative': '#EF4444',

    # Spread patterns
    'narrow_spread': '#22C55E',
    'wide_spread': '#EF4444',
    'widening': '#F59E0B',
    'tightening': '#3B82F6',

    # Volatility patterns
    'high_volatility': '#F59E0B',
    'low_volatility': '#6366F1',
    'squeeze': '#F59E0B',
    'expansion': '#3B82F6',

    # Band patterns
    'above_upper': '#DC2626',
    'below_lower': '#16A34A',
    'above_band': '#DC2626',
    'below_band': '#16A34A',

    # Signal patterns
    'buy': '#22C55E',
    'sell': '#EF4444',
    'long': '#22C55E',
    'short': '#EF4444',
    'entry': '#3B82F6',
    'exit': '#F59E0B',
}


def reset_tag_config():
    """Reset the global tag config storage (called before each calculation)"""
    global _current_tag_config
    _current_tag_config = {}


def get_tag_config():
    """Get all tag configs from the current calculation"""
    return _current_tag_config


def set_tag_expressions(expressions: Dict[str, str]):
    """
    Set extracted tag expressions (called by decorator).

    Args:
        expressions: Dict mapping tag names to their source code expressions
    """
    global _tag_expressions
    _tag_expressions = expressions


def get_tag_expressions() -> Dict[str, str]:
    """Get the extracted tag expressions."""
    return _tag_expressions


def _auto_generate_label(tag_name: str) -> str:
    """Auto-generate a label from tag name (snake_case -> Title Case)"""
    return tag_name.replace('_', ' ').title()


def _auto_generate_color(tag_name: str) -> Optional[str]:
    """Get default color for a tag name, or None to use frontend defaults"""
    return DEFAULT_TAG_COLORS.get(tag_name)


def _substitute_params(expression: str, params: Dict[str, any]) -> str:
    """
    Substitute parameter names with their actual values in an expression.

    Example:
        expression = "rsi_value > overbought"
        params = {"overbought": 70, "oversold": 30}
        result = "rsi_value > 70"
    """
    import re

    result = expression

    # Sort by length (longest first) to avoid partial replacements
    # e.g., "period2" should be replaced before "period"
    sorted_params = sorted(params.keys(), key=len, reverse=True)

    for param_name in sorted_params:
        value = params[param_name]

        # Skip non-numeric/non-string values (like colors, complex objects)
        if isinstance(value, (int, float)):
            # Use word boundary matching to avoid partial replacements
            pattern = r'\b' + re.escape(param_name) + r'\b'
            result = re.sub(pattern, str(value), result)
        elif isinstance(value, str) and not value.startswith('#'):
            # Include string values but not colors
            pattern = r'\b' + re.escape(param_name) + r'\b'
            result = re.sub(pattern, f'"{value}"', result)

    return result


def _auto_generate_description(tag_name: str, params: Dict[str, any] = None) -> str:
    """
    Generate description from extracted expression or fallback to formatted name.
    Substitutes parameter names with their actual values.
    """
    if tag_name in _tag_expressions:
        expr = _tag_expressions[tag_name]
        if params:
            return _substitute_params(expr, params)
        return expr
    return _auto_generate_label(tag_name)


def auto_generate_tag_config(tag_names: List[str], params: Dict[str, any] = None) -> Dict[str, dict]:
    """
    Auto-generate tag configs for tags that weren't explicitly defined.

    Called after indicator execution to fill in configs for any tags
    in the return dict that weren't configured via define_tag().

    Args:
        tag_names: List of tag names from the return dict
        params: Current parameter values to substitute in descriptions

    Returns:
        Dict of tag configs to merge with explicit configs
    """
    auto_configs = {}

    for tag_name in tag_names:
        if tag_name not in _current_tag_config:
            config = {
                'label': _auto_generate_label(tag_name),
                'description': _auto_generate_description(tag_name, params),
            }

            color = _auto_generate_color(tag_name)
            if color:
                config['color'] = color

            auto_configs[tag_name] = config

    return auto_configs


def define_tag(
    name: str,
    description: str,
    label: Optional[str] = None,
    color: Optional[str] = None,
):
    """
    (Optional) Define custom tag configuration.

    Tags are automatically configured from your return dict. Use this
    function only when you need custom descriptions, labels, or colors.

    Args:
        name: Tag identifier (e.g., "overbought", "oversold")
        description: Custom description text
        label: Display label (defaults to title-cased name)
        color: Hex color string (optional, uses default if not provided)

    Example:
        # Usually not needed - tags auto-configure from return dict
        # Use only for custom descriptions:
        define_tag("signal", "Custom buy signal detected", color="#00FF00")
    """
    global _current_tag_config

    config = {
        "description": description,
    }

    if label is not None:
        config["label"] = label
    else:
        config["label"] = _auto_generate_label(name)

    if color is not None:
        config["color"] = color

    _current_tag_config[name] = config
