"""
Terminal Logger for Quant Charts

Provides structured logging that emits JSON events to stderr for
parsing by the TypeScript backend. This enables rich terminal output
without polluting stdout (which is reserved for execution results).

Event Types:
- step: Major execution milestones (green in UI)
- debug: Detailed internal operations (gray, hidden by default)
- warning: Non-fatal issues (yellow)
- error: Failures with optional line/column for Monaco markers (red)
"""

import sys
import json
import threading
from typing import Optional


class TerminalLogger:
    """
    Emit structured terminal events to stderr.

    Events are prefixed with __TERMINAL_EVENT__ for easy parsing.
    The TypeScript backend extracts these and forwards to the UI.
    """

    # Thread-local storage for script path context
    _context = threading.local()

    # Throttling for high-frequency events
    _last_emit_time = 0
    _min_interval_ms = 5  # Minimum 5ms between debug events

    # Quiet mode: suppress step/debug events (used during optimization batch runs)
    _quiet = False

    @classmethod
    def set_quiet(cls, quiet: bool) -> None:
        """Suppress step/debug events (errors/warnings still emitted)."""
        cls._quiet = quiet

    @classmethod
    def set_context(cls, script_path: str) -> None:
        """Set the current script path for event routing."""
        cls._context.script_path = script_path

    @classmethod
    def get_script_path(cls) -> Optional[str]:
        """Get the current script path from context."""
        return getattr(cls._context, 'script_path', None)

    @classmethod
    def emit(cls, event_type: str, message: str, **kwargs) -> None:
        """
        Emit a structured terminal event.

        Args:
            event_type: One of 'step', 'debug', 'warning', 'error'
            message: Human-readable message
            **kwargs: Additional fields (line, column, traceback, etc.)
        """
        script_path = cls.get_script_path()
        if not script_path:
            # No context set - skip emission
            return

        event = {
            "scriptPath": script_path,
            "type": event_type,
            "message": message,
            **kwargs
        }

        # Emit to stderr with special prefix for parsing
        try:
            print(f"__TERMINAL_EVENT__{json.dumps(event)}", file=sys.stderr, flush=True)
        except Exception:
            # Don't let logging errors break execution
            pass

    @classmethod
    def step(cls, message: str, **kwargs) -> None:
        """
        Log a major execution step.

        These are always visible in the terminal UI.
        Use for: initialization, data loading, calculate(), plotting, completion

        Example:
            TerminalLogger.step("Initializing indicator: spread")
            TerminalLogger.step("Loading data: 50,000 rows")
        """
        if cls._quiet:
            return
        cls.emit('step', message, **kwargs)

    @classmethod
    def debug(cls, message: str, **kwargs) -> None:
        """
        Log detailed debug information.

        Hidden by default in terminal UI (toggle to show).
        Use for: cache operations, internal function calls, intermediate values

        Example:
            TerminalLogger.debug("Clearing module cache")
            TerminalLogger.debug(f"Cache hit for {key}")
        """
        if cls._quiet:
            return
        import time

        # Throttle debug events to prevent spam
        now = time.time() * 1000
        if now - cls._last_emit_time < cls._min_interval_ms:
            return
        cls._last_emit_time = now

        cls.emit('debug', message, **kwargs)

    @classmethod
    def warning(cls, message: str, **kwargs) -> None:
        """
        Log a warning (non-fatal issue).

        Always visible, styled yellow in terminal UI.
        Use for: deprecations, suboptimal conditions, recoverable issues

        Example:
            TerminalLogger.warning("Using fallback price source")
            TerminalLogger.warning("Large dataset may be slow")
        """
        cls.emit('warning', message, **kwargs)

    @classmethod
    def error(cls, message: str, line: Optional[int] = None,
              column: Optional[int] = None, traceback: Optional[str] = None,
              **kwargs) -> None:
        """
        Log an error.

        Always visible, styled red in terminal UI.
        If line/column provided, enables Monaco editor markers and clickable links.

        Example:
            TerminalLogger.error("Syntax error: unexpected indent", line=12, column=5)
            TerminalLogger.error("NameError: 'foo' is not defined", traceback=tb)
        """
        extra = {}
        if line is not None:
            extra['line'] = line
        if column is not None:
            extra['column'] = column
        if traceback is not None:
            extra['traceback'] = traceback

        cls.emit('error', message, **extra, **kwargs)

    @classmethod
    def syntax_error(cls, error: SyntaxError, file_path: Optional[str] = None) -> None:
        """
        Log a Python syntax error with line/column information.

        Extracts line, column, and message from SyntaxError for Monaco markers.

        Example:
            try:
                ast.parse(code)
            except SyntaxError as e:
                TerminalLogger.syntax_error(e)
        """
        message = f"SyntaxError: {error.msg}" if error.msg else str(error)

        cls.error(
            message,
            line=error.lineno,
            column=error.offset,
        )
