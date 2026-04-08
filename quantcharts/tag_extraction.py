"""
Tag expression extraction using AST parsing.

This module extracts source code expressions from return statements
in indicator functions, enabling automatic tag description generation.

Example:
    @indicator("RSI")
    def rsi(...):
        return {"overbought": rsi_value > overbought}

    # Extracts: {"overbought": "rsi_value > overbought"}
"""

import ast
import inspect
from typing import Dict, Optional


def extract_tag_expressions(func) -> Dict[str, str]:
    """
    Extract tag condition expressions from a function's return statement.

    Parses the function source code to find the return dict and extracts
    the string representation of each value expression.

    Args:
        func: The decorated indicator function

    Returns:
        Dict mapping tag names to their condition expressions as strings
        e.g., {"overbought": "rsi_value > overbought", "oversold": "rsi_value < oversold"}
    """
    try:
        source = inspect.getsource(func)
        # Dedent to handle methods inside classes
        source = inspect.cleandoc(source)
        tree = ast.parse(source)
    except (OSError, SyntaxError, TypeError):
        return {}

    # Find the function definition
    func_def = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Match by name, accounting for possible wrapper names
            if node.name == func.__name__ or node.name in ('calculate', 'wrapped_calculate'):
                func_def = node
                break

    if func_def is None:
        return {}

    # Find return statements that return dicts
    expressions = {}
    for node in ast.walk(func_def):
        if isinstance(node, ast.Return) and node.value is not None:
            if isinstance(node.value, ast.Dict):
                _extract_from_dict(node.value, expressions)

    return expressions


def _extract_from_dict(dict_node: ast.Dict, expressions: Dict[str, str]) -> None:
    """Extract expressions from a dict AST node."""
    for key, value in zip(dict_node.keys, dict_node.values):
        if key is None:
            continue

        # Get tag name from key
        tag_name = None
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            tag_name = key.value
        elif isinstance(key, ast.Str):  # Python 3.7 compat
            tag_name = key.s

        if tag_name:
            expr_source = _ast_to_source(value)
            if expr_source:
                expressions[tag_name] = prettify_expression(expr_source)


def _ast_to_source(node: ast.AST) -> Optional[str]:
    """
    Convert an AST node back to source code.

    Uses ast.unparse() which is available in Python 3.9+.
    """
    try:
        return ast.unparse(node)
    except AttributeError:
        # Fallback for Python < 3.9: use a simple visitor
        return _simple_unparse(node)


def _simple_unparse(node: ast.AST) -> Optional[str]:
    """
    Simple AST unparsing for Python < 3.9.
    Handles common expression types.
    """
    if isinstance(node, ast.Name):
        return node.id
    elif isinstance(node, ast.Constant):
        return repr(node.value)
    elif isinstance(node, ast.Num):  # Python 3.7 compat
        return repr(node.n)
    elif isinstance(node, ast.Str):  # Python 3.7 compat
        return repr(node.s)
    elif isinstance(node, ast.Compare):
        left = _simple_unparse(node.left)
        if left is None:
            return None
        parts = [left]
        for op, comp in zip(node.ops, node.comparators):
            op_str = _get_compare_op(op)
            comp_str = _simple_unparse(comp)
            if op_str and comp_str:
                parts.extend([op_str, comp_str])
        return ' '.join(parts)
    elif isinstance(node, ast.BinOp):
        left = _simple_unparse(node.left)
        right = _simple_unparse(node.right)
        op = _get_bin_op(node.op)
        if left and right and op:
            return f'{left} {op} {right}'
    elif isinstance(node, ast.BoolOp):
        op = ' & ' if isinstance(node.op, ast.And) else ' | '
        parts = [_simple_unparse(v) for v in node.values]
        if all(parts):
            return f'({op.join(parts)})'
    elif isinstance(node, ast.UnaryOp):
        operand = _simple_unparse(node.operand)
        if operand:
            if isinstance(node.op, ast.Not):
                return f'not {operand}'
            elif isinstance(node.op, ast.USub):
                return f'-{operand}'
    elif isinstance(node, ast.Attribute):
        value = _simple_unparse(node.value)
        if value:
            return f'{value}.{node.attr}'
    elif isinstance(node, ast.Subscript):
        value = _simple_unparse(node.value)
        slice_val = _simple_unparse(node.slice)
        if value and slice_val:
            return f'{value}[{slice_val}]'
    elif isinstance(node, ast.Call):
        func = _simple_unparse(node.func)
        if func:
            args = [_simple_unparse(a) for a in node.args]
            if all(args):
                return f'{func}({", ".join(args)})'

    return None


def _get_compare_op(op: ast.cmpop) -> Optional[str]:
    """Get string representation of comparison operator."""
    ops = {
        ast.Eq: '==',
        ast.NotEq: '!=',
        ast.Lt: '<',
        ast.LtE: '<=',
        ast.Gt: '>',
        ast.GtE: '>=',
        ast.Is: 'is',
        ast.IsNot: 'is not',
        ast.In: 'in',
        ast.NotIn: 'not in',
    }
    return ops.get(type(op))


def _get_bin_op(op: ast.operator) -> Optional[str]:
    """Get string representation of binary operator."""
    ops = {
        ast.Add: '+',
        ast.Sub: '-',
        ast.Mult: '*',
        ast.Div: '/',
        ast.Mod: '%',
        ast.Pow: '**',
        ast.LShift: '<<',
        ast.RShift: '>>',
        ast.BitOr: '|',
        ast.BitXor: '^',
        ast.BitAnd: '&',
        ast.FloorDiv: '//',
    }
    return ops.get(type(op))


def prettify_expression(expr: str) -> str:
    """
    Clean up extracted expression for human-readable display.

    - Normalizes whitespace
    - Removes unnecessary parentheses for simple expressions
    """
    # Normalize whitespace
    expr = ' '.join(expr.split())

    return expr
