"""
User Indicator Loader for Quant Charts

This module provides the `use_indicator()` function that allows strategies to call
user-defined indicators from the indicators/ folder.

Usage in strategies:
    from quant_charts import strategy, use_indicator, cross_above

    @strategy(name="MA Crossover")
    class MACrossover:
        fast = input.int(10, "Fast Period")
        slow = input.int(20, "Slow Period")

        def calculate(self, df):
            # Call YOUR indicators from indicators/ folder
            fast_sma = use_indicator('sma', period=self.fast)
            slow_sma = use_indicator('sma', period=self.slow)
            rsi = use_indicator('rsi', period=14)

            return {
                'entry_long': cross_above(fast_sma, slow_sma),
                'exit_long': cross_below(fast_sma, slow_sma),
            }
"""

import os
import sys
import importlib.util
import inspect
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import numpy as np
import pandas as pd

# Cache for indicator results (keyed by indicator_name + params hash)
_indicator_cache: Dict[str, np.ndarray] = {}

# Cache for loaded indicator modules
_module_cache: Dict[str, Any] = {}

# Track indicators used during current strategy execution (for batch return)
_used_indicators: List[Dict] = []

# Current execution context (set by strategy executor)
_context = {
    'df': None,
    'indicators_path': None,
    'data_mode': 'both',
}

# Batch mode flag: when True, skip visualization tracking and logging overhead
# Set by optimization workers to avoid unnecessary work per-parameter
_batch_mode: bool = False


def _set_indicator_context(df: pd.DataFrame, indicators_path: str, data_mode: str = 'both', batch_mode: bool = False):
    """Set the execution context for indicator loading (called by executor).

    Args:
        batch_mode: If True, skip visualization tracking and logging for performance.
                    Used by optimization workers processing many parameter sets.
    """
    global _batch_mode
    _context['df'] = df
    _context['indicators_path'] = indicators_path
    _context['data_mode'] = data_mode
    _batch_mode = batch_mode
    # Clear cache when context changes (new data)
    _indicator_cache.clear()

    # Also set context in context.py so that global price series (close, high, etc.) work
    # when indicators are called via use_indicator()
    try:
        from . import context
        context._set_context(data_mode, df)
    except (ImportError, AttributeError):
        pass


def clear_used_indicators():
    """Clear the list of used indicators (called before strategy execution)."""
    global _used_indicators
    _used_indicators = []


def get_used_indicators() -> List[Dict]:
    """Get the list of indicators used during current strategy execution.

    Returns list of dicts with:
        - name: Indicator name
        - filePath: Path to indicator file
        - params: Parameters passed to indicator
        - metadata: Indicator metadata (name, overlay, parameters, etc.)
        - series: Visualization-ready plot data
        - overlay: Whether indicator overlays on price chart
    """
    return _used_indicators.copy()


def _extract_indicator_metadata(module: Any, indicator_class: Any) -> Dict:
    """Extract metadata from an indicator class for frontend display."""
    if not hasattr(indicator_class, '_indicator_metadata'):
        return {'name': indicator_class.__name__, 'overlay': True, 'parameters': []}

    metadata = indicator_class._indicator_metadata

    # Convert metadata to dict format
    result = {
        'name': getattr(metadata, 'name', indicator_class.__name__),
        'description': getattr(metadata, 'description', ''),
        'overlay': getattr(metadata, 'overlay', True),
        'data_mode': getattr(metadata, 'data_mode', 'both'),
    }

    # Extract parameters
    params_list = []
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
            params_list.append(param_dict)

    result['parameters'] = params_list
    return result


def _get_cache_key(indicator_name: str, params: Dict[str, Any]) -> str:
    """Generate cache key from indicator name and parameters."""
    params_str = json.dumps(params, sort_keys=True, default=str)
    return f"{indicator_name}:{hashlib.md5(params_str.encode()).hexdigest()}"


def _find_indicator_file(indicator_name: str) -> Optional[Path]:
    """Find indicator file by name in the indicators folder."""
    indicators_path = _context.get('indicators_path')
    if not indicators_path:
        return None

    indicators_dir = Path(indicators_path)
    if not indicators_dir.exists():
        return None

    # Try exact match first
    exact_match = indicators_dir / f"{indicator_name}.py"
    if exact_match.exists():
        return exact_match

    # Try with _indicator suffix
    suffixed_match = indicators_dir / f"{indicator_name}_indicator.py"
    if suffixed_match.exists():
        return suffixed_match

    # Search for partial match (case-insensitive)
    for f in indicators_dir.glob("*.py"):
        if indicator_name.lower() in f.stem.lower():
            return f

    return None


def _load_indicator_module(file_path: Path) -> Any:
    """Load an indicator module from file."""
    module_name = file_path.stem

    # Check module cache (with file modification check)
    cache_key = str(file_path)
    mtime = file_path.stat().st_mtime

    if cache_key in _module_cache:
        cached_module, cached_mtime = _module_cache[cache_key]
        if cached_mtime == mtime:
            return cached_module

    # Clear from sys.modules to force fresh load
    if module_name in sys.modules:
        del sys.modules[module_name]

    # Load module
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load indicator: {file_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # Cache module
    _module_cache[cache_key] = (module, mtime)

    return module


def _execute_indicator_full(module: Any, params: Dict[str, Any]) -> Dict:
    """Execute an indicator module and return FULL result including visualization data.

    Returns dict with:
        - indicator_class: The indicator class
        - result: Full result from calculate() (including series, tags, etc.)
        - primary_output: Just the numpy array for strategy logic
    """
    df = _context.get('df')
    data_mode = _context.get('data_mode', 'both')

    if df is None:
        raise RuntimeError("No DataFrame in context. use_indicator() must be called during strategy execution.")

    # Find indicator class (has _indicator_metadata)
    indicator_class = None
    for name, obj in inspect.getmembers(module, inspect.isclass):
        if hasattr(obj, '_indicator_metadata'):
            indicator_class = obj
            break

    if indicator_class is None:
        raise ValueError(f"No @indicator decorated class found in module")

    # Create instance with parameters
    # FunctionIndicatorWrapper and class-based indicators both accept **params
    try:
        instance = indicator_class(**params)
    except TypeError:
        # Fallback for older indicators that don't accept params in __init__
        instance = indicator_class()
        # Apply parameters to instance
        for param_name, param_value in params.items():
            if hasattr(instance, param_name):
                attr = getattr(instance, param_name)
                # If it's an InputParameter, set its value
                if hasattr(attr, 'set_value'):
                    attr.set_value(param_value)
                else:
                    setattr(instance, param_name, param_value)

    # Call calculate method
    if hasattr(instance, 'calculate'):
        result = instance.calculate(df)
    else:
        raise ValueError(f"Indicator class has no calculate() method")

    # Extract primary output for strategy logic
    primary_output = _extract_primary_output(result)

    return {
        'indicator_class': indicator_class,
        'result': result,
        'primary_output': primary_output,
    }


def _extract_primary_output(result: Any) -> np.ndarray:
    """Extract the primary numeric output from an indicator result."""
    # Handle wrapped indicator result format (from @indicator decorator)
    # Format: {"overlay": bool, "series": [...], "tags": {...}, "tagConfig": {...}}
    if isinstance(result, dict) and 'series' in result:
        series_list = result.get('series', [])
        if series_list and len(series_list) > 0:
            # Get the first plot's numeric data
            first_plot = series_list[0]
            if isinstance(first_plot, dict) and 'data' in first_plot:
                data = first_plot['data']
                if isinstance(data, np.ndarray):
                    return data
                elif hasattr(data, 'values'):
                    return data.values
                else:
                    return np.asarray(data, dtype=np.float64)

    # Extract primary output (first series or the result itself)
    if isinstance(result, dict):
        # Return first numeric series found
        for key, value in result.items():
            if isinstance(value, (pd.Series, np.ndarray)):
                if hasattr(value, 'values'):
                    return value.values
                return np.asarray(value)
        # If dict has no series, might be boolean tags - return first one
        for key, value in result.items():
            if hasattr(value, 'values'):
                return value.values
            return np.asarray(value)
    elif isinstance(result, pd.Series):
        return result.values
    elif isinstance(result, np.ndarray):
        return result

    raise ValueError(f"Indicator returned unexpected type: {type(result)}")


def _execute_indicator(module: Any, params: Dict[str, Any]) -> np.ndarray:
    """Execute an indicator module and return its primary output (legacy compatibility)."""
    full_result = _execute_indicator_full(module, params)
    return full_result['primary_output']


def use_indicator(name: str, **params) -> np.ndarray:
    """
    Call a user-defined indicator from the indicators/ folder.

    This function allows strategies to use indicators you've created,
    enabling composable and reusable trading logic.

    Args:
        name: Name of the indicator (matches filename without .py or _indicator.py)
        **params: Parameters to pass to the indicator (overrides defaults)

    Returns:
        numpy array with indicator values

    Examples:
        # Call your SMA indicator
        fast_ma = indicator('sma', period=10)
        slow_ma = indicator('sma', period=20)

        # Call your RSI indicator
        rsi = indicator('rsi', period=14)

        # Call with custom parameters
        bb_upper = indicator('bollinger', period=20, std_dev=2.0)

    Notes:
        - Indicator names are matched case-insensitively
        - Results are cached by (name, params) for performance
        - The indicator receives the same DataFrame as the strategy
        - Indicator visualization data is tracked for batch return to frontend
    """
    global _used_indicators

    # Check cache first
    cache_key = _get_cache_key(name, params)
    if cache_key in _indicator_cache:
        # Even if cached, we still need to track this as a used indicator
        # But we don't re-execute, so we need to store the tracking info separately
        return _indicator_cache[cache_key]

    # Find indicator file
    indicator_file = _find_indicator_file(name)
    if indicator_file is None:
        indicators_path = _context.get('indicators_path', 'indicators/')
        raise FileNotFoundError(
            f"Indicator '{name}' not found in {indicators_path}. "
            f"Create {name}.py or {name}_indicator.py in your indicators folder."
        )

    # Load module (cached by file path + mtime)
    module = _load_indicator_module(indicator_file)

    if _batch_mode:
        # Fast path: skip visualization tracking, metadata extraction
        primary_output = _execute_indicator(module, params)
        _indicator_cache[cache_key] = primary_output
        return primary_output

    # Full path: includes visualization data for frontend
    full_result = _execute_indicator_full(module, params)

    indicator_class = full_result['indicator_class']
    result = full_result['result']
    primary_output = full_result['primary_output']

    # Extract visualization data from result
    series = []
    overlay = True
    if isinstance(result, dict):
        series = result.get('series', [])
        overlay = result.get('overlay', True)

    # Track this indicator with full visualization data for batch return
    _used_indicators.append({
        'name': name,
        'filePath': str(indicator_file),
        'params': params,
        'metadata': _extract_indicator_metadata(module, indicator_class),
        'series': series,
        'overlay': overlay,
    })

    # Cache primary output
    _indicator_cache[cache_key] = primary_output

    return primary_output


def clear_indicator_cache():
    """Clear the indicator result cache (called when data changes)."""
    _indicator_cache.clear()


def list_available_indicators() -> list:
    """List available indicators in the indicators folder."""
    indicators_path = _context.get('indicators_path')
    if not indicators_path:
        return []

    indicators_dir = Path(indicators_path)
    if not indicators_dir.exists():
        return []

    indicators = []
    for f in indicators_dir.glob("*.py"):
        if not f.name.startswith('_'):
            name = f.stem
            if name.endswith('_indicator'):
                name = name[:-10]  # Remove _indicator suffix
            indicators.append(name)

    return sorted(set(indicators))
