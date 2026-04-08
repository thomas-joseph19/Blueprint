"""
Indicator executor for Quant Charts

This script is called by the Electron backend to execute indicators
decorated with @indicator, @strategy, or @script.

Supports two data transfer modes:
- JSON (--stdin): Legacy, slower (~2s for 1M ticks)
- Binary (--binary): Fast, ~20x faster with numpy.frombuffer()
"""

import sys
import json
import importlib.util
import inspect
import ast
import pandas as pd
import numpy as np
from pathlib import Path

from quant_charts.terminal_logger import TerminalLogger


def validate_python_syntax(file_path: str) -> dict:
    """
    Validate Python syntax before execution.

    Uses ast.parse() to check for syntax errors without executing code.
    Returns line/column information for Monaco editor markers.

    Returns:
        {"valid": True} on success
        {"valid": False, "error": str, "line": int, "column": int} on failure
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        return {"valid": True}
    except SyntaxError as e:
        return {
            "valid": False,
            "error": f"SyntaxError: {e.msg}" if e.msg else str(e),
            "line": e.lineno,
            "column": e.offset,
            "text": e.text.strip() if e.text else None
        }
    except Exception as e:
        return {
            "valid": False,
            "error": str(e),
            "line": None,
            "column": None
        }


def _convert_plot_data_to_list(values) -> list:
    """
    Convert plot data to JSON-serializable list.

    Handles numpy arrays (from optimized plot()) and other types.
    Converts NaN/Inf to None for valid JSON.
    """
    if isinstance(values, np.ndarray):
        # PERF: Use numpy ops for NaN/Inf handling
        mask = np.isnan(values) | np.isinf(values)
        if np.any(mask):
            result_list = values.tolist()
            for i in np.where(mask)[0]:
                result_list[i] = None
            return result_list
        return values.tolist()
    elif hasattr(values, '_values'):
        # FastSeries
        return _convert_plot_data_to_list(values._values)
    elif hasattr(values, 'values'):
        # pandas Series
        return _convert_plot_data_to_list(values.values)
    elif hasattr(values, 'tolist'):
        return values.tolist()
    else:
        return list(values)


def _convert_tags_to_json(tags: dict) -> dict:
    """
    Convert tags dict to JSON-serializable format.

    Handles numpy arrays (from optimized indicator.py) by converting to lists.
    """
    result = {}
    for tag_name, tag_values in tags.items():
        if isinstance(tag_values, np.ndarray):
            # Boolean arrays - convert to list of bools
            result[tag_name] = tag_values.tolist()
        elif hasattr(tag_values, '_values'):
            # FastSeries
            result[tag_name] = tag_values._values.tolist()
        elif hasattr(tag_values, 'tolist'):
            result[tag_name] = tag_values.tolist()
        else:
            result[tag_name] = tag_values
    return result


def execute_decorator_indicator(file_path: str, df: pd.DataFrame, parameters: dict, data_mode: str = "both", use_binary_output: bool = False, source_data_type: str = None, tags_only: bool = False) -> dict:
    """
    Execute a decorator-based indicator with a pre-loaded DataFrame.

    This is the shared logic used by:
    - execute_indicator_binary() for standalone execution (spawned process)
    - strategy_executor.py for persistent process execution (no spawn overhead)

    Args:
        file_path: Path to the indicator Python file
        df: Pre-loaded DataFrame with tick/OHLC data
        parameters: Dict of parameter names to values
        data_mode: Current chart data mode ('tick', 'ohlc', or 'both')
        use_binary_output: If True, write series values to binary files instead of JSON
                          This is ~50x faster for large datasets (1M values: 50ms vs 2700ms)
        source_data_type: Source data type ('TBBO' or 'OHLC'). When 'OHLC', the data
                         has native OHLC values (not derived from tick midPrice).
        tags_only: If True, skip all series processing — only return tags.
                   Used by meta indicators during optimization where only tag booleans are needed.

    Returns:
        Dictionary with execution results:
        {
            "success": True,
            "overlay": bool,
            "series": [...],  # If use_binary_output, values replaced with valuesPath
            "tags": {...},
            "tagConfig": {...}
        }
    """
    import time
    import tempfile
    import struct
    timings = {}
    start_time = time.perf_counter()
    indicator_name = Path(file_path).stem

    # Set up terminal logger context for this execution
    # Suppress step/debug logs during optimization (tags_only mode)
    TerminalLogger.set_quiet(tags_only)
    TerminalLogger.set_context(file_path)
    TerminalLogger.step(f"Initializing: {indicator_name}")

    try:
        # STEP 1: Validate syntax before execution
        syntax_result = validate_python_syntax(file_path)
        if not syntax_result["valid"]:
            error_msg = syntax_result["error"]
            line = syntax_result.get("line")
            column = syntax_result.get("column")

            TerminalLogger.error(
                error_msg,
                line=line,
                column=column
            )

            return {
                "success": False,
                "error": error_msg,
                "syntax_error": {
                    "line": line,
                    "column": column,
                    "message": error_msg
                }
            }

        # Add parent directory to Python path
        file_path_obj = Path(file_path)
        parent_dir = str(file_path_obj.parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        # Add quant_charts package to path
        quant_charts_path = str(Path(__file__).parent)
        if quant_charts_path not in sys.path:
            sys.path.insert(0, quant_charts_path)

        timings['path_setup'] = (time.perf_counter() - start_time) * 1000

        # STEP 2: Load data
        row_count = len(df) if df is not None else 0
        TerminalLogger.step(f"Loading data: {row_count:,} rows ({data_mode} mode)")

        # Load the module
        module_name = file_path_obj.stem

        # CRITICAL: Remove cached modules to force fresh execution with new context
        # Without this, Python may return a cached module where class definitions
        # captured stale data from a previous day's context
        if module_name in sys.modules:
            del sys.modules[module_name]
            TerminalLogger.debug(f"Cleared module cache: {module_name}")

        # Set up execution context - PriceSeries proxies read from _context dict in-place
        # DO NOT clear quant_charts.context from sys.modules! The PriceSeries objects
        # (close, open, high, etc.) in quant_charts.__init__ hold references to the
        # original module's _context dict. Clearing creates a new module with a new dict,
        # breaking the proxy chain. _set_context() updates the dict in-place instead.
        from quant_charts.context import _set_context
        _set_context(data_mode, df, source_data_type)

        TerminalLogger.debug(f"Loading module: {file_path}")
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            TerminalLogger.error("Failed to load module spec")
            return {"error": "Failed to load module spec"}

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        timings['module_load'] = (time.perf_counter() - start_time) * 1000

        # Find the indicator class
        indicator_class = None
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if hasattr(obj, '_indicator_metadata') or hasattr(obj, '_strategy_metadata'):
                indicator_class = obj
                break

        if indicator_class is None:
            # Try legacy format - look for calculate function
            if hasattr(module, 'calculate'):
                TerminalLogger.step("Executing calculate() [legacy mode]")
                result = module.calculate(df, parameters)
                series_count = len(result.get('series', []))
                tag_count = len(result.get('tags', {}))
                total_ms = int((time.perf_counter() - start_time) * 1000)
                TerminalLogger.step(f"Complete: {series_count} series, {tag_count} tags ({total_ms}ms)")
                return {
                    "success": True,
                    "overlay": result.get('overlay', True),
                    "series": result.get('series', []),
                    "tags": _convert_tags_to_json(result.get('tags', {})),
                    "tagConfig": result.get('tagConfig', {}),
                }
            else:
                TerminalLogger.error("No @indicator decorator or calculate() function found")
                return {"error": "No @indicator decorator or calculate() function found"}

        timings['indicator_init'] = (time.perf_counter() - start_time) * 1000

        # STEP 3: Log parameters
        if parameters:
            param_str = ", ".join(f"{k}={v}" for k, v in parameters.items())
            TerminalLogger.step(f"Parameters: {param_str}")
        else:
            TerminalLogger.debug("No parameters specified")

        # Instantiate indicator with parameters
        indicator = indicator_class(**parameters)

        # STEP 4: Execute calculate
        TerminalLogger.step("Executing calculate()")
        result = indicator.calculate(df)
        timings['indicator_calc'] = (time.perf_counter() - start_time) * 1000

        # Transform plot objects preserving ALL visual metadata
        # PERF: When tags_only=True (meta indicators during optimization),
        # skip all series processing — no binary writes, no numpy conversions.
        series_data = []
        for plot_obj in ([] if tags_only else result.get('series', [])):
            values = plot_obj.get("data", [])
            is_numpy = plot_obj.get("_is_numpy", False)

            series_entry = {
                "name": plot_obj.get("name"),
                "color": plot_obj.get("color", "#2962FF"),
                "lineWidth": plot_obj.get("lineWidth", 2),
                "type": plot_obj.get("type", "line"),
                "opacity": plot_obj.get("opacity", 100),
                "visible": plot_obj.get("visible", True),
            }

            if use_binary_output and len(values) > 1000:
                # PERF: Binary output - numpy array can be written directly
                # No tolist() needed at all! For 1M values: ~10ms vs ~2500ms
                import os
                fd, values_path = tempfile.mkstemp(suffix='.values', prefix='qc_ind_')
                os.close(fd)

                # Convert to numpy array for efficient binary write
                if is_numpy or isinstance(values, np.ndarray):
                    # Already numpy - just ensure float64
                    arr = values.astype(np.float64) if values.dtype != np.float64 else values
                elif hasattr(values, 'values'):
                    arr = values.values.astype(np.float64)
                elif hasattr(values, '__len__'):
                    arr = np.asarray(values, dtype=np.float64)
                else:
                    arr = np.array(list(values), dtype=np.float64)

                # Write binary: header (8 bytes) + data
                with open(values_path, 'wb') as f:
                    f.write(struct.pack('<Q', len(arr)))  # u64 LE count
                    f.write(arr.tobytes())

                series_entry["valuesPath"] = values_path
            else:
                # JSON output - must convert to list (only for small datasets)
                if is_numpy or isinstance(values, np.ndarray):
                    # PERF: Use numpy ops instead of Python loop for NaN/Inf handling
                    arr = values.astype(np.float64) if not isinstance(values, np.ndarray) or values.dtype != np.float64 else values
                    mask = np.isnan(arr) | np.isinf(arr)
                    if np.any(mask):
                        result_list = arr.tolist()
                        for i in np.where(mask)[0]:
                            result_list[i] = None
                        series_entry["values"] = result_list
                    else:
                        series_entry["values"] = arr.tolist()
                elif hasattr(values, 'tolist'):
                    series_entry["values"] = values.tolist()
                else:
                    series_entry["values"] = list(values)

            series_data.append(series_entry)

        # PERF: Handle numpy arrays in tags - use binary output for large tags
        tags_data = {}
        tags_raw = result.get('tags', {})
        for tag_name, tag_values in tags_raw.items():
            if isinstance(tag_values, np.ndarray):
                if use_binary_output and len(tag_values) > 1000:
                    # Write packed booleans to binary file (8x smaller than raw bytes)
                    import os
                    fd, tag_path = tempfile.mkstemp(suffix='.tag', prefix='qc_tag_')
                    os.close(fd)

                    # Pack booleans: np.packbits packs 8 bools into 1 byte
                    packed = np.packbits(tag_values.astype(np.uint8))
                    with open(tag_path, 'wb') as f:
                        f.write(struct.pack('<Q', len(tag_values)))  # u64 LE count
                        f.write(packed.tobytes())

                    tags_data[tag_name] = {"tagPath": tag_path, "count": len(tag_values)}
                else:
                    # Small dataset - convert to list
                    tags_data[tag_name] = tag_values.tolist()
            elif hasattr(tag_values, 'tolist'):
                tags_data[tag_name] = tag_values.tolist()
            else:
                tags_data[tag_name] = tag_values

        timings['result_transform'] = (time.perf_counter() - start_time) * 1000

        # STEP 5: Log completion
        series_count = len(series_data)
        tag_count = len(tags_data)
        total_ms = int(timings['result_transform'])
        TerminalLogger.step(f"Complete: {series_count} series, {tag_count} tags ({total_ms}ms)")

        final_result = {
            "success": True,
            "overlay": result.get('overlay', True),
            "series": series_data,
            "tags": tags_data,
            "tagConfig": result.get('tagConfig', {}),
        }

        # Pass through bar styling and shapes (from bar_color/plotshape calls)
        if not tags_only:
            bar_styles = result.get('barStyles')
            if bar_styles:
                final_result["barStyles"] = bar_styles
            shapes = result.get('shapes')
            if shapes:
                final_result["shapes"] = shapes

        return final_result

    except Exception as e:
        import traceback
        tb = traceback.format_exc()

        # Try to extract line number from traceback for Monaco markers
        error_line = None
        error_column = None

        # Parse traceback to find the line in the indicator file
        tb_lines = tb.split('\n')
        for i, line in enumerate(tb_lines):
            if file_path in line or indicator_name in line:
                # Next line might have "line X"
                import re
                line_match = re.search(r'line (\d+)', line)
                if line_match:
                    error_line = int(line_match.group(1))
                    break

        # Log the error with traceback
        error_msg = f"{type(e).__name__}: {str(e)}"
        TerminalLogger.error(error_msg, line=error_line, column=error_column, traceback=tb)

        return {
            "success": False,
            "error": error_msg,
            "traceback": tb,
            "error_line": error_line,
            "error_column": error_column
        }


def execute_indicator_stdin(file_path: str, parameters: dict, data_mode: str = "both", source_data_type: str = None) -> dict:
    """
    Execute an indicator with tick data from stdin instead of file

    Args:
        file_path: Path to the indicator Python file
        parameters: Dict of parameter names to values
        data_mode: Current chart data mode ('tick', 'ohlc', or 'both')
        source_data_type: Source data type ('TBBO' or 'OHLC')

    Returns:
        Dictionary with execution results
    """
    try:
        # Add parent directory to Python path
        file_path_obj = Path(file_path)
        parent_dir = str(file_path_obj.parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        # Add quant_charts package to path
        quant_charts_path = str(Path(__file__).parent)
        if quant_charts_path not in sys.path:
            sys.path.insert(0, quant_charts_path)

        # Load the module
        module_name = file_path_obj.stem

        # Clear cached module to force fresh execution
        if module_name in sys.modules:
            del sys.modules[module_name]

        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            return {"error": "Failed to load module spec"}

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # NEW: Read tick data from stdin (JSON format)
        stdin_data = sys.stdin.read()
        if not stdin_data:
            return {"error": "No tick data received on stdin"}

        ticks_json = json.loads(stdin_data)
        df = pd.DataFrame(ticks_json)

        # Ensure proper data types
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

        # Auto-detect source_data_type if not provided
        if source_data_type is None:
            # If we have bidPrice/askPrice, it's TBBO; otherwise check for OHLC columns
            if 'bidPrice' in df.columns or 'askPrice' in df.columns:
                source_data_type = 'TBBO'
            elif all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                source_data_type = 'OHLC'
            else:
                source_data_type = 'TBBO'  # Default to TBBO

        if source_data_type == 'OHLC':
            # Native OHLC data - add composite price columns
            if 'hl2' not in df.columns:
                df['hl2'] = (df['high'] + df['low']) / 2
            if 'hlc3' not in df.columns:
                df['hlc3'] = (df['high'] + df['low'] + df['close']) / 3
            if 'ohlc4' not in df.columns and 'open' in df.columns:
                df['ohlc4'] = (df['open'] + df['high'] + df['low'] + df['close']) / 4
            # Add midPrice for compatibility
            if 'midPrice' not in df.columns:
                df['midPrice'] = df['close']
        else:
            # TBBO tick data - add OHLC columns from midPrice for backward compatibility
            if 'midPrice' in df.columns and 'close' not in df.columns:
                df['open'] = df['midPrice']
                df['high'] = df['midPrice']
                df['low'] = df['midPrice']
                df['close'] = df['midPrice']

            # Add computed price columns if OHLC available
            if all(col in df.columns for col in ['high', 'low', 'close']):
                if 'hl2' not in df.columns:
                    df['hl2'] = (df['high'] + df['low']) / 2
                if 'hlc3' not in df.columns:
                    df['hlc3'] = (df['high'] + df['low'] + df['close']) / 3
                if 'ohlc4' not in df.columns and 'open' in df.columns:
                    df['ohlc4'] = (df['open'] + df['high'] + df['low'] + df['close']) / 4

        # Set up execution context for data mode helpers (price(), is_tick_mode(), etc.)
        from quant_charts.context import _set_context
        _set_context(data_mode, df, source_data_type)

        # Find the indicator class
        indicator_class = None
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if hasattr(obj, '_indicator_metadata') or hasattr(obj, '_strategy_metadata'):
                indicator_class = obj
                break

        if indicator_class is None:
            # Try legacy format - look for calculate function
            if hasattr(module, 'calculate'):
                result = module.calculate(df, parameters)
                return {
                    "success": True,
                    "overlay": result.get('overlay', True),
                    "series": result.get('series', []),
                    "tags": _convert_tags_to_json(result.get('tags', {})),
                }
            else:
                return {"error": "No @indicator decorator or calculate() function found"}

        # Instantiate indicator with parameters
        indicator = indicator_class(**parameters)

        # Call calculate method
        result = indicator.calculate(df)

        # Transform plot objects preserving ALL visual metadata
        series_data = []
        for plot_obj in result.get('series', []):
            series_data.append({
                "name": plot_obj.get("name"),
                "values": _convert_plot_data_to_list(plot_obj.get("data", [])),
                "color": plot_obj.get("color", "#2962FF"),
                "lineWidth": plot_obj.get("lineWidth", 2),
                "type": plot_obj.get("type", "line"),
                "opacity": plot_obj.get("opacity", 100),
                "visible": plot_obj.get("visible", True),
            })

        return {
            "success": True,
            "overlay": result.get('overlay', True),
            "series": series_data,
            "tags": _convert_tags_to_json(result.get('tags', {})),
            "tagConfig": result.get('tagConfig', {}),
        }

    except Exception as e:
        import traceback
        return {
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc()
        }


def execute_indicator_binary(file_path: str, parameters: dict, data_mode: str = "both", tick_count: int = 0, source_data_type: str = "TBBO") -> dict:
    """
    Execute an indicator with binary data from stdin (~20x faster than JSON)

    Binary formats:
    - TBBO: 56 bytes per tick (7 Float64 fields)
      Fields: timestamp, bidPrice, askPrice, midPrice, spread, bidSize, askSize
    - OHLC: 64 bytes per bar (8 Float64 fields)
      Fields: timestamp, open, high, low, close, volume, delta, vwap

    Args:
        file_path: Path to the indicator Python file
        parameters: Dict of parameter names to values
        data_mode: Current chart data mode ('tick', 'ohlc', or 'both')
        tick_count: Expected number of rows for validation
        source_data_type: Source data type ('TBBO' or 'OHLC')

    Returns:
        Dictionary with execution results
    """
    import time
    timings = {}
    start_time = time.perf_counter()
    indicator_name = Path(file_path).stem

    try:
        # Add parent directory to Python path
        file_path_obj = Path(file_path)
        parent_dir = str(file_path_obj.parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        # Add quant_charts package to path
        quant_charts_path = str(Path(__file__).parent)
        if quant_charts_path not in sys.path:
            sys.path.insert(0, quant_charts_path)

        # Load the module
        module_name = file_path_obj.stem

        # Clear cached module to force fresh execution
        if module_name in sys.modules:
            del sys.modules[module_name]

        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            return {"error": "Failed to load module spec"}

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Read binary tick data from stdin - instant with numpy.frombuffer()
        timings['stdin_start'] = (time.perf_counter() - start_time) * 1000
        binary_data = sys.stdin.buffer.read()
        timings['stdin_read'] = (time.perf_counter() - start_time) * 1000
        if not binary_data:
            return {"error": "No binary tick data received on stdin"}

        # Convert to numpy array - instant, no parsing overhead
        # Layout depends on source_data_type:
        # - TBBO: 7 Float64 per tick = 56 bytes per tick
        # - OHLC: 8 Float64 per bar = 64 bytes per bar
        if source_data_type == 'OHLC':
            data_array = np.frombuffer(binary_data, dtype=np.float64).reshape(-1, 8)
            columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'delta', 'vwap']
        else:
            data_array = np.frombuffer(binary_data, dtype=np.float64).reshape(-1, 7)
            columns = ['timestamp', 'bidPrice', 'askPrice', 'midPrice', 'spread', 'bidSize', 'askSize']

        timings['numpy_parse'] = (time.perf_counter() - start_time) * 1000

        # Validate row count
        actual_count = len(data_array)
        if tick_count > 0 and actual_count != tick_count:
            return {"error": f"Row count mismatch: expected {tick_count}, got {actual_count}"}

        # Create DataFrame with column names
        df = pd.DataFrame(data_array, columns=columns)
        timings['df_create'] = (time.perf_counter() - start_time) * 1000

        # OPTIMIZATION: Skip datetime conversion - keep as Unix ms
        # Indicators rarely need datetime objects, saves ~150ms for 830k ticks
        # df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')  # REMOVED

        if source_data_type == 'OHLC':
            # Native OHLC data - add composite price columns
            df['hl2'] = (df['high'] + df['low']) / 2
            df['hlc3'] = (df['high'] + df['low'] + df['close']) / 3
            df['ohlc4'] = (df['open'] + df['high'] + df['low'] + df['close']) / 4
            # Add midPrice for compatibility (approximation from OHLC)
            df['midPrice'] = df['close']  # Use close as midPrice proxy
        else:
            # TBBO tick data - add synthetic OHLC columns if needed
            if data_mode != 'tick':
                df['open'] = df['midPrice']
                df['high'] = df['midPrice']
                df['low'] = df['midPrice']
                df['close'] = df['midPrice']
                # Computed columns - simplified since all OHLC are same for ticks
                df['hl2'] = df['midPrice']
                df['hlc3'] = df['midPrice']
                df['ohlc4'] = df['midPrice']

        timings['df_transform'] = (time.perf_counter() - start_time) * 1000

        # Set up execution context for data mode helpers
        from quant_charts.context import _set_context
        _set_context(data_mode, df, source_data_type)

        # Find the indicator class
        indicator_class = None
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if hasattr(obj, '_indicator_metadata') or hasattr(obj, '_strategy_metadata'):
                indicator_class = obj
                break

        if indicator_class is None:
            if hasattr(module, 'calculate'):
                result = module.calculate(df, parameters)
                return {
                    "success": True,
                    "overlay": result.get('overlay', True),
                    "series": result.get('series', []),
                    "tags": _convert_tags_to_json(result.get('tags', {})),
                }
            else:
                return {"error": "No @indicator decorator or calculate() function found"}

        # Instantiate indicator with parameters
        timings['indicator_init'] = (time.perf_counter() - start_time) * 1000
        indicator = indicator_class(**parameters)

        # Call calculate method
        result = indicator.calculate(df)
        timings['indicator_calc'] = (time.perf_counter() - start_time) * 1000

        # Transform plot objects preserving ALL visual metadata
        series_data = []
        for plot_obj in result.get('series', []):
            series_data.append({
                "name": plot_obj.get("name"),
                "values": _convert_plot_data_to_list(plot_obj.get("data", [])),
                "color": plot_obj.get("color", "#2962FF"),
                "lineWidth": plot_obj.get("lineWidth", 2),
                "type": plot_obj.get("type", "line"),
                "opacity": plot_obj.get("opacity", 100),
                "visible": plot_obj.get("visible", True),
            })
        timings['result_transform'] = (time.perf_counter() - start_time) * 1000

        # Log timing breakdown to stderr (won't interfere with JSON on stdout)
        timing_msg = (
            f"[PERF:Python] {indicator_name} timing: "
            f"stdinRead={timings['stdin_read'] - timings['stdin_start']:.0f}ms, "
            f"numpyParse={timings['numpy_parse'] - timings['stdin_read']:.0f}ms, "
            f"dfCreate={timings['df_create'] - timings['numpy_parse']:.0f}ms, "
            f"dfTransform={timings['df_transform'] - timings['df_create']:.0f}ms, "
            f"indicatorCalc={timings['indicator_calc'] - timings['indicator_init']:.0f}ms, "
            f"resultTransform={timings['result_transform'] - timings['indicator_calc']:.0f}ms, "
            f"total={timings['result_transform']:.0f}ms"
        )
        print(timing_msg, file=sys.stderr)

        return {
            "success": True,
            "overlay": result.get('overlay', True),
            "series": series_data,
            "tags": _convert_tags_to_json(result.get('tags', {})),
            "tagConfig": result.get('tagConfig', {}),
        }

    except Exception as e:
        import traceback
        return {
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc()
        }


def execute_indicator(file_path: str, data_path: str, parameters: dict) -> dict:
    """
    Execute an indicator with given parameters and data

    Args:
        file_path: Path to the indicator Python file
        data_path: Path to the parquet data file
        parameters: Dict of parameter names to values

    Returns:
        Dictionary with execution results
    """
    try:
        # Add parent directory to Python path
        file_path_obj = Path(file_path)
        parent_dir = str(file_path_obj.parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        # Add quant_charts package to path
        quant_charts_path = str(Path(__file__).parent)
        if quant_charts_path not in sys.path:
            sys.path.insert(0, quant_charts_path)

        # Load the module
        module_name = file_path_obj.stem

        # Clear cached module to force fresh execution
        if module_name in sys.modules:
            del sys.modules[module_name]

        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            return {"error": "Failed to load module spec"}

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Load data
        df = pd.read_parquet(data_path)

        # Determine data mode and source_data_type from columns
        from quant_charts.context import _set_context
        if 'bidPrice' in df.columns or 'bid_px_00' in df.columns:
            data_mode = 'tick'
            source_data_type = 'TBBO'
        elif 'midPrice' in df.columns and 'open' not in df.columns:
            data_mode = 'tick'
            source_data_type = 'TBBO'
        elif all(col in df.columns for col in ['open', 'high', 'low', 'close']):
            data_mode = 'ohlc'
            source_data_type = 'OHLC'
        else:
            data_mode = 'tick'
            source_data_type = 'TBBO'

        _set_context(data_mode, df, source_data_type)

        # Find the indicator class
        indicator_class = None
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if hasattr(obj, '_indicator_metadata') or hasattr(obj, '_strategy_metadata'):
                indicator_class = obj
                break

        if indicator_class is None:
            # Try legacy format - look for calculate function
            if hasattr(module, 'calculate'):
                # Legacy format - call calculate directly
                result = module.calculate(df, parameters)
                return {
                    "success": True,
                    "overlay": result.get('overlay', True),
                    "series": result.get('series', []),
                    "tags": _convert_tags_to_json(result.get('tags', {})),
                }
            else:
                return {"error": "No @indicator decorator or calculate() function found"}

        # Instantiate indicator with parameters
        indicator = indicator_class(**parameters)

        # Call calculate method
        result = indicator.calculate(df)

        # Return formatted result
        # Transform plot objects preserving ALL visual metadata
        series_data = []
        for plot_obj in result.get('series', []):
            series_data.append({
                "name": plot_obj.get("name"),
                "values": _convert_plot_data_to_list(plot_obj.get("data", [])),
                "color": plot_obj.get("color", "#2962FF"),
                "lineWidth": plot_obj.get("lineWidth", 2),
                "type": plot_obj.get("type", "line"),
                "opacity": plot_obj.get("opacity", 100),
                "visible": plot_obj.get("visible", True),
            })

        return {
            "success": True,
            "overlay": result.get('overlay', True),
            "series": series_data,
            "tags": _convert_tags_to_json(result.get('tags', {})),
            "tagConfig": result.get('tagConfig', {}),
        }

    except Exception as e:
        import traceback
        return {
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc()
        }


if __name__ == "__main__":
    # Binary mode (fastest): execute_indicator.py --binary <file_path> <parameters_json> <data_mode> <row_count> [source_data_type]
    if len(sys.argv) >= 2 and sys.argv[1] == '--binary':
        if len(sys.argv) < 6:
            print(json.dumps({"error": "Usage: --binary <file_path> <parameters_json> <data_mode> <row_count> [source_data_type]"}))
            sys.exit(1)

        file_path = sys.argv[2]
        parameters = json.loads(sys.argv[3])
        data_mode = sys.argv[4]
        tick_count = int(sys.argv[5])
        source_data_type = sys.argv[6] if len(sys.argv) > 6 else 'TBBO'
        result = execute_indicator_binary(file_path, parameters, data_mode, tick_count, source_data_type)
        print(json.dumps(result))

    # JSON stdin mode (legacy): execute_indicator.py --stdin <file_path> <parameters_json> [data_mode]
    elif len(sys.argv) >= 2 and sys.argv[1] == '--stdin':
        if len(sys.argv) < 4:
            print(json.dumps({"error": "Usage: --stdin <file_path> <parameters_json> [data_mode]"}))
            sys.exit(1)

        file_path = sys.argv[2]
        parameters = json.loads(sys.argv[3])
        data_mode = sys.argv[4] if len(sys.argv) > 4 else 'both'
        result = execute_indicator_stdin(file_path, parameters, data_mode)
        print(json.dumps(result))

    # Legacy file mode (backward compatibility)
    else:
        if len(sys.argv) < 4:
            print(json.dumps({"error": "Usage: <file_path> <data_path> <parameters_json>"}))
            sys.exit(1)

        file_path = sys.argv[1]
        data_path = sys.argv[2]
        parameters = json.loads(sys.argv[3])
        result = execute_indicator(file_path, data_path, parameters)
        print(json.dumps(result))
