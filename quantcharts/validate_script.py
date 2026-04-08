"""
Script validation for Quant Charts

Validates indicator/strategy scripts without requiring chart execution.
Three levels of validation:
1. Syntax check - ast.parse() for pure Python syntax errors
2. Import check - Verify all imports can be resolved
3. Dry run - Execute with mock data to catch runtime errors

Results are emitted via TerminalLogger for display in EditorTerminal.
"""

import sys
import json
import ast
import importlib.util
import inspect
import re
import traceback as tb_module
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add quant_charts to path
quant_charts_path = str(Path(__file__).parent)
if quant_charts_path not in sys.path:
    sys.path.insert(0, quant_charts_path)

import pandas as pd
import numpy as np

from quant_charts.terminal_logger import TerminalLogger


def check_syntax(file_path: str) -> Dict[str, Any]:
    """
    Level 1: Pure syntax validation using ast.parse()

    This is fast and doesn't execute any code.
    """
    TerminalLogger.step("Checking syntax...")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        TerminalLogger.step("Syntax check passed")
        return {"valid": True, "level": "syntax"}
    except SyntaxError as e:
        TerminalLogger.syntax_error(e, file_path)
        return {
            "valid": False,
            "level": "syntax",
            "error": f"SyntaxError: {e.msg}" if e.msg else str(e),
            "line": e.lineno,
            "column": e.offset
        }


def check_imports(file_path: str) -> Dict[str, Any]:
    """
    Level 2: Validate all imports can be resolved

    Parses the AST to find all import statements and attempts
    to resolve them without executing the full module.
    """
    TerminalLogger.step("Checking imports...")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()

        tree = ast.parse(code)

        # Add necessary paths
        file_path_obj = Path(file_path)
        parent_dir = str(file_path_obj.parent)

        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)
        if quant_charts_path not in sys.path:
            sys.path.insert(0, quant_charts_path)

        import_errors: List[Dict[str, Any]] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    try:
                        importlib.import_module(alias.name)
                    except ImportError as e:
                        import_errors.append({
                            "module": alias.name,
                            "error": str(e),
                            "line": node.lineno
                        })

            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module:  # Skip relative imports with no module
                    try:
                        importlib.import_module(module)
                    except ImportError as e:
                        import_errors.append({
                            "module": module,
                            "error": str(e),
                            "line": node.lineno
                        })

        if import_errors:
            for err in import_errors:
                TerminalLogger.error(
                    f"ImportError: Cannot import '{err['module']}' - {err['error']}",
                    line=err['line']
                )
            return {"valid": False, "level": "imports", "errors": import_errors}

        TerminalLogger.step("Import check passed")
        return {"valid": True, "level": "imports"}

    except Exception as e:
        TerminalLogger.error(f"Import check failed: {str(e)}")
        return {"valid": False, "level": "imports", "error": str(e)}


def create_mock_dataframe(data_mode: str, rows: int = 100) -> pd.DataFrame:
    """
    Create a mock DataFrame for dry run execution.

    Generates synthetic price data that satisfies both tick and OHLC modes.
    """
    timestamps = pd.date_range(start='2024-01-01', periods=rows, freq='1min')
    base_price = 100.0

    # Generate some realistic-looking price movements
    np.random.seed(42)  # Reproducible for consistent validation
    returns = np.random.randn(rows) * 0.001  # Small random returns
    prices = base_price * np.exp(np.cumsum(returns))

    if data_mode == 'tick':
        spread = 0.02
        return pd.DataFrame({
            'timestamp': timestamps.astype(np.int64) // 10**6,  # milliseconds
            'bidPrice': prices - spread/2,
            'askPrice': prices + spread/2,
            'midPrice': prices,
            'spread': np.full(rows, spread),
            'bidSize': np.random.randint(50, 200, rows),
            'askSize': np.random.randint(50, 200, rows),
        })
    else:  # ohlc or both
        high = prices * 1.002
        low = prices * 0.998
        open_prices = prices * (1 + np.random.randn(rows) * 0.001)

        return pd.DataFrame({
            'timestamp': timestamps.astype(np.int64) // 10**6,
            'open': open_prices,
            'high': high,
            'low': low,
            'close': prices,
            'volume': np.random.randint(500, 2000, rows),
            'tickCount': np.random.randint(5, 20, rows),
            # Also include tick columns for 'both' mode
            'bidPrice': prices - 0.01,
            'askPrice': prices + 0.01,
            'midPrice': prices,
        })


def dry_run(file_path: str) -> Dict[str, Any]:
    """
    Level 3: Execute with mock data to catch runtime errors.

    This actually loads and runs the indicator/strategy code with
    synthetic data to catch errors that only manifest at runtime.

    Handles both patterns:
    - Indicators: @indicator decorated class with calculate(self, df) method
    - Strategies: @strategy decorated class with calculate(self, df) method
    """
    TerminalLogger.step("Running dry run execution...")

    try:
        # Setup paths
        file_path_obj = Path(file_path)
        parent_dir = str(file_path_obj.parent)
        module_name = file_path_obj.stem

        # Derive indicators_path from script location
        # For workspaces/default/strategies/foo.py -> workspaces/default/indicators/
        # For workspaces/default/indicators/bar.py -> workspaces/default/indicators/
        workspace_dir = file_path_obj.parent.parent
        indicators_path = str(workspace_dir / 'indicators')

        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)
        if quant_charts_path not in sys.path:
            sys.path.insert(0, quant_charts_path)

        # Clear module cache to get fresh load
        if module_name in sys.modules:
            del sys.modules[module_name]

        # Clear quant_charts modules to reset state
        for mod in list(sys.modules.keys()):
            if mod.startswith('quant_charts'):
                del sys.modules[mod]

        # Create mock data FIRST (before setting context)
        data_mode = 'both'  # Use 'both' for maximum compatibility during validation
        mock_df = create_mock_dataframe(data_mode)

        # Re-import quant_charts after clearing and set ALL contexts BEFORE loading module
        from quant_charts.context import _set_context
        from quant_charts.plotting import reset_plots, get_plots
        from quant_charts.indicator_loader import _set_indicator_context, clear_used_indicators

        # Set context for global price series (close, open, high, low, etc.)
        _set_context(data_mode, mock_df)

        # Set context for indicator loader (indicators.sma(), use_indicator())
        _set_indicator_context(mock_df, indicators_path, data_mode)
        clear_used_indicators()

        # Clear any existing plots
        reset_plots()

        # NOW load the module (after all contexts are ready)
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            TerminalLogger.error("Failed to load module spec")
            return {"valid": False, "level": "dry_run", "error": "Failed to load module"}

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Detect script type and find the entry point
        script_type = None
        detected_data_mode = 'both'
        target_func = None
        target_class = None
        default_params = {}

        # Import InputParameter for type checking
        from quant_charts.inputs import InputParameter

        # Check ALL classes for decorators (both @indicator and @strategy)
        # Note: @indicator wraps functions into FunctionIndicatorWrapper CLASS
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if hasattr(obj, '_indicator_metadata'):
                # Found indicator (class-based or FunctionIndicatorWrapper)
                target_class = obj
                script_type = "indicator"
                metadata = obj._indicator_metadata
                detected_data_mode = getattr(metadata, 'data_mode', 'both')
                break
            elif hasattr(obj, '_strategy_metadata'):
                # Found strategy class
                target_class = obj
                script_type = "strategy"
                metadata = obj._strategy_metadata
                detected_data_mode = getattr(metadata, 'data_mode', 'both')

                # Extract default parameter VALUES (not InputParameter objects!)
                for attr_name in dir(obj):
                    if not attr_name.startswith('_'):
                        attr_val = getattr(obj, attr_name, None)
                        if isinstance(attr_val, InputParameter):
                            default_params[attr_name] = attr_val.default
                break

        # For strategies: prefer class-based calculate(), fall back to legacy strategy() function
        if script_type == "strategy" and target_class is not None:
            if not hasattr(target_class, 'calculate'):
                # No calculate() method - check for legacy strategy() function
                if hasattr(module, 'strategy') and callable(module.strategy):
                    target_func = module.strategy
                else:
                    TerminalLogger.error("Strategy class missing calculate() method")
                    return {"valid": False, "level": "dry_run", "error": "Strategy class missing calculate() method"}

        if script_type is None:
            TerminalLogger.error("No @indicator or @strategy decorator found")
            return {"valid": False, "level": "dry_run", "error": "No decorator found"}

        TerminalLogger.step(f"Detected {script_type} with data_mode='{detected_data_mode}'")

        # Execute based on script type
        result = None
        series_count = 0
        tag_count = 0
        signal_count = 0

        if script_type == "indicator":
            # Indicators: create instance and call calculate()
            TerminalLogger.step("Executing indicator...")
            instance = target_class()
            result = instance.calculate(mock_df)

        elif script_type == "strategy":
            if target_class is not None and hasattr(target_class, 'calculate'):
                # Modern pattern: @strategy class with calculate() method
                TerminalLogger.step(f"Executing @strategy class calculate() with params: {default_params}")
                strategy_instance = target_class(**default_params)
                calc_result = strategy_instance.calculate(mock_df)
                # Extract signals from decorated calculate() wrapper
                signals = calc_result.get('signals', {}) if isinstance(calc_result, dict) else calc_result
                if isinstance(signals, dict):
                    result = signals
                else:
                    result = calc_result
            elif target_func is not None:
                # Legacy pattern: strategy(df, params) function
                TerminalLogger.step(f"Executing strategy(df, params) with params: {default_params}")
                result = target_func(mock_df, default_params)

        # Validate result structure
        if result is not None:
            # Handle DataFrame result (strategies return DataFrame)
            if hasattr(result, 'columns'):
                for key in ['entry_long', 'exit_long', 'entry_short', 'exit_short']:
                    if key in result.columns:
                        signal_count += 1
            # Handle dict result
            elif isinstance(result, dict):
                for key in ['entry_long', 'exit_long', 'entry_short', 'exit_short']:
                    if key in result:
                        signal_count += 1
                series_count = len(result.get('series', []))
                tag_count = len(result.get('tags', {}))

        # Also check plots collected by plot() calls
        plots = get_plots()
        series_count = max(series_count, len(plots))

        if script_type == "strategy":
            TerminalLogger.step(f"Dry run complete: {signal_count} signals, {series_count} plots")
        else:
            TerminalLogger.step(f"Dry run complete: {series_count} series, {tag_count} tags")

        return {
            "valid": True,
            "level": "dry_run",
            "script_type": script_type,
            "series_count": series_count,
            "tag_count": tag_count,
            "signal_count": signal_count if script_type == "strategy" else 0
        }

    except Exception as e:
        tb = tb_module.format_exc()

        # Extract line number from traceback
        error_line = None
        for line in tb.split('\n'):
            if file_path in line or module_name in line:
                match = re.search(r'line (\d+)', line)
                if match:
                    error_line = int(match.group(1))
                    break

        error_msg = f"{type(e).__name__}: {str(e)}"
        TerminalLogger.error(error_msg, line=error_line, traceback=tb)

        return {
            "valid": False,
            "level": "dry_run",
            "error": error_msg,
            "line": error_line,
            "traceback": tb
        }


def validate(file_path: str, level: str = "all") -> Dict[str, Any]:
    """
    Main validation entry point.

    Args:
        file_path: Path to the Python script
        level: Validation level - "syntax", "imports", "dry_run", or "all" (default)

    Returns:
        Validation result with success/failure info
    """
    TerminalLogger.set_context(file_path)
    TerminalLogger.step(f"Validating: {Path(file_path).name}")

    results = []

    # Level 1: Syntax
    if level in ("syntax", "all"):
        result = check_syntax(file_path)
        results.append(result)
        if not result["valid"]:
            return {"valid": False, "results": results}

    # Level 2: Imports
    if level in ("imports", "all"):
        result = check_imports(file_path)
        results.append(result)
        if not result["valid"]:
            return {"valid": False, "results": results}

    # Level 3: Dry run
    if level in ("dry_run", "all"):
        result = dry_run(file_path)
        results.append(result)
        if not result["valid"]:
            return {"valid": False, "results": results}

    TerminalLogger.step("All validation checks passed!")
    return {"valid": True, "results": results}


# Python builtins + common stdlib names that should never be flagged
_BUILTIN_NAMES = set(dir(__builtins__) if isinstance(__builtins__, dict) else dir(__builtins__))
_BUILTIN_NAMES |= {
    'self', 'cls', 'None', 'True', 'False',
    'pd', 'np', 'math', 'datetime', 'timedelta', 'time', 'os', 'sys', 'json', 're',
    'Dict', 'List', 'Any', 'Optional', 'Tuple', 'Set', 'Union', 'Callable',
}

# quant_charts API names available at runtime
_QUANT_CHARTS_NAMES = {
    # decorators & core
    'strategy', 'indicator', 'input', 'indicators',
    # price accessors
    'price', 'close', 'open', 'high', 'low', 'volume',
    # plotting
    'plot', 'hline', 'tag', 'fill',
    # signals
    'cross_above', 'cross_below',
    # enums / types
    'Timeframe', 'DataMode',
    # utilities
    'is_tick_mode', 'use_indicator',
}


class _NameCollector(ast.NodeVisitor):
    """Walk the AST to collect defined and used names."""

    def __init__(self):
        self.defined: Dict[str, int] = {}   # name -> first definition line
        self.used: Dict[str, tuple] = {}    # name -> (line, col_offset)
        self._in_lhs = False

    # --- definitions ---
    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname or alias.name.split('.')[0]
            self.defined.setdefault(name, node.lineno)
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            name = alias.asname or alias.name
            self.defined.setdefault(name, node.lineno)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self.defined.setdefault(node.name, node.lineno)
        for arg in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
            self.defined.setdefault(arg.arg, node.lineno)
        if node.args.vararg:
            self.defined.setdefault(node.args.vararg.arg, node.lineno)
        if node.args.kwarg:
            self.defined.setdefault(node.args.kwarg.arg, node.lineno)
        # Visit decorators (they are usages)
        for dec in node.decorator_list:
            self.visit(dec)
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.defined.setdefault(node.name, node.lineno)
        for dec in node.decorator_list:
            self.visit(dec)
        self.generic_visit(node)

    def visit_Assign(self, node):
        for target in node.targets:
            self._collect_assign_targets(target)
        self.visit(node.value)

    def visit_AnnAssign(self, node):
        if node.target:
            self._collect_assign_targets(node.target)
        if node.value:
            self.visit(node.value)

    def visit_AugAssign(self, node):
        self._collect_assign_targets(node.target)
        self.visit(node.value)

    def visit_For(self, node):
        self._collect_assign_targets(node.target)
        self.generic_visit(node)

    def visit_With(self, node):
        for item in node.items:
            if item.optional_vars:
                self._collect_assign_targets(item.optional_vars)
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.name:
            self.defined.setdefault(node.name, node.lineno)
        self.generic_visit(node)

    def visit_comprehension(self, node):
        self._collect_assign_targets(node.target)
        self.visit(node.iter)
        for if_clause in node.ifs:
            self.visit(if_clause)

    def _collect_assign_targets(self, node):
        if isinstance(node, ast.Name):
            self.defined.setdefault(node.id, node.lineno)
        elif isinstance(node, (ast.Tuple, ast.List)):
            for elt in node.elts:
                self._collect_assign_targets(elt)
        elif isinstance(node, ast.Starred):
            self._collect_assign_targets(node.value)

    # --- usages ---
    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.used.setdefault(node.id, (node.lineno, node.col_offset))

    # Attribute access: track the root name (e.g. 'self' in self.foo)
    def visit_Attribute(self, node):
        self.visit(node.value)

    # Decorator names are usages
    def visit_Call(self, node):
        self.generic_visit(node)


def check_syntax_content(code: str) -> Dict[str, Any]:
    """
    Validate code content: syntax check + undefined name detection.
    Used for real-time editor validation.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {
            "valid": False,
            "error": f"SyntaxError: {e.msg}" if e.msg else str(e),
            "line": e.lineno,
            "column": e.offset
        }

    # Check for undefined names
    collector = _NameCollector()
    collector.visit(tree)

    allowed = _BUILTIN_NAMES | _QUANT_CHARTS_NAMES | set(collector.defined.keys())

    errors = []
    for name, (line, col) in sorted(collector.used.items(), key=lambda x: x[1]):
        if name not in allowed and not name.startswith('_'):
            # col_offset is 0-indexed, Monaco columns are 1-indexed
            col1 = col + 1
            errors.append({
                "error": f"Undefined name '{name}'",
                "line": line,
                "column": col1,
                "endColumn": col1 + len(name)
            })

    if errors:
        return {
            "valid": False,
            "errors": errors,
            # Also include first error at top level for backwards compat
            "error": errors[0]["error"],
            "line": errors[0]["line"],
            "column": errors[0]["column"],
        }

    return {"valid": True}


if __name__ == "__main__":
    # --stdin mode: read code from stdin, syntax check only, return JSON to stdout
    if len(sys.argv) >= 2 and sys.argv[1] == "--stdin":
        code = sys.stdin.read()
        result = check_syntax_content(code)
        print(json.dumps(result))
        sys.exit(0)

    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: validate_script.py <file_path> [level] | --stdin"}))
        sys.exit(1)

    file_path = sys.argv[1]
    level = sys.argv[2] if len(sys.argv) > 2 else "all"

    result = validate(file_path, level)
    print(json.dumps(result))
