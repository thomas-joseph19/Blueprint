"""
Fast AST-based metadata extractor - NO heavy imports (numpy/pandas/numba)

This script extracts @indicator/@strategy/@script decorator metadata by parsing
the Python source code as an Abstract Syntax Tree (AST), without executing the file.

This eliminates the 1-3 second CPU spike caused by importing heavy libraries like
Numba (LLVM), NumPy (SIMD), and Pandas during startup.

Usage:
    python extract_metadata_fast.py file1.py              # Single file
    python extract_metadata_fast.py file1.py file2.py ... # Batch mode
"""
import ast
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Enum value maps for AST-only extraction (no imports allowed)
_ENUM_VALUES = {
    "Source": {
        "BID": "bidPrice", "ASK": "askPrice", "MID": "midPrice", "SPREAD": "spread",
        "OPEN": "open", "HIGH": "high", "LOW": "low", "CLOSE": "close",
        "VOLUME": "volume", "DELTA": "delta", "VWAP": "vwap",
        "HL2": "hl2", "HLC3": "hlc3", "OHLC4": "ohlc4",
    },
    "Timeframe": {
        "TICK": "tick", "S1": "1s", "S5": "5s", "S10": "10s", "S30": "30s",
        "M1": "1m", "M5": "5m", "M15": "15m", "M30": "30m", "H1": "1h", "H4": "4h",
    },
    "DataMode": {
        "TICK": "tick", "OHLC": "ohlc", "BOTH": "both",
    },
}


def _resolve_enum(node: ast.Attribute) -> Optional[str]:
    """Resolve an enum AST node like Source.CLOSE to its string value 'close'"""
    if isinstance(node.value, ast.Name):
        enum_map = _ENUM_VALUES.get(node.value.id)
        if enum_map:
            return enum_map.get(node.attr)
    return None


def extract_metadata(file_path: str) -> Dict[str, Any]:
    """
    Extract metadata using AST parsing - NO imports executed

    Args:
        file_path: Absolute path to the Python file

    Returns:
        Dictionary with metadata or error information
    """
    try:
        source = Path(file_path).read_text(encoding='utf-8')
        tree = ast.parse(source)

        # Find decorated class or function
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call):
                        func_name = _get_decorator_name(decorator.func)
                        if func_name in ('indicator', 'strategy', 'script'):
                            metadata = _extract_decorator_args(decorator, func_name)

                            # Extract parameters from class body or function args
                            if isinstance(node, ast.ClassDef):
                                metadata['parameters'] = _extract_class_parameters(node)
                            else:
                                metadata['parameters'] = _extract_function_parameters(node)

                            return {
                                "metadata": metadata,
                                "format": "ast",
                                "script_type": func_name
                            }

        return {"error": "No @indicator, @strategy, or @script decorator found"}
    except SyntaxError as e:
        return {"error": f"SyntaxError: {e.msg} at line {e.lineno}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {str(e)}"}


def _get_decorator_name(node: ast.expr) -> Optional[str]:
    """Get decorator function name from AST node"""
    if isinstance(node, ast.Name):
        return node.id
    elif isinstance(node, ast.Attribute):
        return node.attr
    return None


def _extract_decorator_args(call: ast.Call, decorator_type: str) -> Dict[str, Any]:
    """Extract arguments from @decorator(name="...", overlay=True, ...)"""
    metadata = {
        "script_type": decorator_type,
        "version": "1.0.0",
        "data_mode": "both",
        "overlay": True,
        "description": "",
        "plots": [],  # Required by validation schema (populated at runtime)
    }

    # Handle positional arg (first arg is often the name for @indicator)
    if call.args:
        try:
            metadata["name"] = ast.literal_eval(call.args[0])
        except:
            pass

    # Handle keyword args
    for kw in call.keywords:
        if kw.arg is None:
            continue
        try:
            value = ast.literal_eval(kw.value)
            metadata[kw.arg] = value
        except:
            # Skip values that can't be literal_eval'd (e.g., DataMode.BOTH, Timeframe.M5)
            if kw.arg == 'data_mode':
                if isinstance(kw.value, ast.Attribute):
                    metadata['data_mode'] = kw.value.attr.lower()
            elif kw.arg == 'timeframe':
                if isinstance(kw.value, ast.Attribute):
                    tf_map = {
                        'TICK': 'tick', 'S1': '1s', 'S5': '5s', 'S10': '10s', 'S30': '30s',
                        'M1': '1m', 'M5': '5m', 'M15': '15m', 'M30': '30m',
                        'H1': '1h', 'H4': '4h',
                    }
                    metadata['timeframe'] = tf_map.get(kw.value.attr, 'tick')

    # Compute allowed_timeframes based on data_mode
    all_ohlc = ["1s", "5s", "10s", "30s", "1m", "5m", "15m", "30m", "1h", "4h"]
    dm = metadata.get("data_mode", "both")
    if dm == "tick":
        metadata["allowed_timeframes"] = ["tick"]
    elif dm == "ohlc":
        metadata["allowed_timeframes"] = all_ohlc
    else:  # "both" or default
        metadata["allowed_timeframes"] = ["tick"] + all_ohlc

    return metadata


def _extract_class_parameters(node: ast.ClassDef) -> List[Dict[str, Any]]:
    """Extract parameters from class body: period = input.int(20, "Period", min=1)"""
    parameters = []

    for item in node.body:
        if isinstance(item, ast.Assign):
            # Single assignment: period = input.int(...)
            for target in item.targets:
                if isinstance(target, ast.Name) and isinstance(item.value, ast.Call):
                    param = _parse_input_call(target.id, item.value)
                    if param:
                        parameters.append(param)
        elif isinstance(item, ast.AnnAssign):
            # Annotated assignment: period: int = input.int(...)
            if isinstance(item.target, ast.Name) and item.value and isinstance(item.value, ast.Call):
                param = _parse_input_call(item.target.id, item.value)
                if param:
                    parameters.append(param)

    return parameters


def _extract_function_parameters(node: ast.FunctionDef) -> List[Dict[str, Any]]:
    """Extract parameters from function defaults: def fn(period=input.int(20, "Period"))"""
    parameters = []

    # Get argument names and defaults
    args = node.args
    defaults = args.defaults

    # defaults align to the END of args.args
    offset = len(args.args) - len(defaults)

    for i, default in enumerate(defaults):
        arg_name = args.args[offset + i].arg
        if isinstance(default, ast.Call):
            param = _parse_input_call(arg_name, default)
            if param:
                parameters.append(param)

    return parameters


def _parse_input_call(name: str, call: ast.Call) -> Optional[Dict[str, Any]]:
    """Parse input.int(20, "Period", min=1, max=500) into parameter dict"""
    # Check if this is input.type() call
    if not isinstance(call.func, ast.Attribute):
        return None

    if not isinstance(call.func.value, ast.Name):
        return None

    if call.func.value.id not in ('input', 'Param'):
        return None

    param_type = call.func.attr  # int, float, bool, color, string

    param = {
        "name": name,
        "type": param_type,
    }

    # Extract positional args: input.int(default, label, ...)
    if len(call.args) >= 1:
        try:
            param["default"] = ast.literal_eval(call.args[0])
        except:
            # Handle enum-style defaults like Source.CLOSE → "close", Timeframe.M1 → "1m"
            arg = call.args[0]
            if isinstance(arg, ast.Attribute):
                resolved = _resolve_enum(arg)
                if resolved is not None:
                    param["default"] = resolved
                elif isinstance(arg.value, ast.Name):
                    param["default"] = f"{arg.value.id}.{arg.attr}"

    if len(call.args) >= 2:
        try:
            param["label"] = ast.literal_eval(call.args[1])
        except:
            pass

    # Extract keyword args: min=1, max=500, step=1, tooltip="...", options=[...]
    for kw in call.keywords:
        if kw.arg is None:
            continue
        try:
            value = ast.literal_eval(kw.value)
            if kw.arg == 'default':
                param['default'] = value
            elif kw.arg == 'label':
                param['label'] = value
            elif kw.arg in ('min', 'max', 'step', 'tooltip', 'options'):
                param[kw.arg] = value
        except:
            if kw.arg == 'default' and isinstance(kw.value, ast.Attribute):
                resolved = _resolve_enum(kw.value)
                if resolved is not None:
                    param['default'] = resolved
                elif isinstance(kw.value.value, ast.Name):
                    param['default'] = f"{kw.value.value.id}.{kw.value.attr}"

    # Ensure label exists
    if 'label' not in param:
        param['label'] = name.replace('_', ' ').title()

    return param


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No file path provided"}))
        sys.exit(1)

    # Batch mode: multiple file paths (reduces Python process spawning)
    if len(sys.argv) > 2:
        results = {}
        for file_path in sys.argv[1:]:
            results[file_path] = extract_metadata(file_path)
        print(json.dumps(results))
    else:
        # Single file mode (backward compatible)
        file_path = sys.argv[1]
        result = extract_metadata(file_path)
        print(json.dumps(result, indent=2))
