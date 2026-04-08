"""
Backtest Results Analysis Module for Quant Charts.

Load backtest/optimization results and analyze them with pandas.
Everything is a DataFrame — filter, group, transform however you want.

Quick Start (from analysis export):
    from quant_charts.results import load_latest
    r = load_latest()
    r.summary()              # comprehensive stats table
    r.plot_equity()          # matplotlib equity curve
    r.monthly_returns()      # month × year PnL grid
    r.mae_mfe_analysis()     # MAE/MFE scatter + optimal SL/TP
    r.monte_carlo(1000)      # bootstrap simulation

Quick Start (from CSV export):
    from quant_charts.results import load_csv, list_exports
    list_exports()           # see available CSV exports
    r = load_csv()           # load most recent CSV
    r = load_csv("my_backtest.csv")  # load by name
    r.summary()

Filtering (chainable):
    r.winners()                              # winning trades only
    r.longs().where(duration__lt=300000)      # long trades under 5 min
    r.by_tag('morning').plot_equity()         # tag filter → plot
    r.where(pnl__gt=0, mae__gt=-50)          # custom multi-filter

All filter methods return a new BacktestResults — original is never modified.
"""

from __future__ import annotations

import json
import os
import platform
from pathlib import Path
from typing import Any, Optional, Union

import numpy as np
import pandas as pd


# ─── Path Discovery ──────────────────────────────────────────────────────────

def _get_analysis_dir() -> Path:
    """Get the analysis directory path based on platform."""
    if platform.system() == 'Windows':
        appdata = os.environ.get('APPDATA', '')
        if appdata:
            return Path(appdata) / 'quant-charts' / 'analysis'
    # macOS / Linux fallback
    home = Path.home()
    return home / '.config' / 'quant-charts' / 'analysis'


def _get_exports_dir() -> Path:
    """Get the exports directory where CSV trade exports are saved."""
    if platform.system() == 'Windows':
        appdata = os.environ.get('APPDATA', '')
        if appdata:
            return Path(appdata) / 'quant-charts' / 'workspaces' / 'default' / 'exports'
    home = Path.home()
    return home / '.config' / 'quant-charts' / 'workspaces' / 'default' / 'exports'


def _get_latest_path() -> Path:
    """Read latest.json pointer to find the most recent export."""
    latest_file = _get_analysis_dir() / 'latest.json'
    if not latest_file.exists():
        raise FileNotFoundError(
            f"No analysis exports found. Click 'Analyze' in the backtest tab first.\n"
            f"Expected: {latest_file}"
        )
    with open(latest_file, 'r') as f:
        info = json.load(f)
    return Path(info['path'])


# ─── Loading ─────────────────────────────────────────────────────────────────

def load_latest() -> BacktestResults:
    """Load the most recent backtest analysis export.

    Returns a BacktestResults object with trades, equity, stats, and more.
    Click 'Analyze' in the backtest tab to create an export.
    """
    return load(str(_get_latest_path()))


def load(path: str) -> BacktestResults:
    """Load backtest results from a specific analysis directory.

    Args:
        path: Path to the analysis directory containing trades.json, equity.json, etc.
    """
    d = Path(path)
    if not d.exists():
        raise FileNotFoundError(f"Analysis directory not found: {d}")

    # Load trades
    trades_file = d / 'trades.json'
    if trades_file.exists():
        with open(trades_file, 'r') as f:
            trades_raw = json.load(f)
        trades = pd.DataFrame(trades_raw) if trades_raw else pd.DataFrame()
    else:
        trades = pd.DataFrame()

    # Convert timestamp columns to datetime
    if not trades.empty:
        for col in ['entryTime', 'exitTime']:
            if col in trades.columns:
                trades[col + '_ms'] = trades[col]  # keep original ms
                trades[col] = pd.to_datetime(trades[col], unit='ms', utc=True)
                # Add Eastern Time column
                try:
                    trades[col + '_et'] = trades[col].dt.tz_convert('US/Eastern')
                except Exception:
                    pass  # pytz not installed — skip ET conversion

        # Ensure numeric columns
        numeric_cols = ['pnl', 'pnlPercent', 'entryPrice', 'exitPrice',
                        'mae', 'mfe', 'snr', 'duration', 'stopLoss', 'takeProfit']
        for col in numeric_cols:
            if col in trades.columns:
                trades[col] = pd.to_numeric(trades[col], errors='coerce')

    # Load equity curve
    equity_file = d / 'equity.json'
    if equity_file.exists():
        with open(equity_file, 'r') as f:
            equity_raw = json.load(f)
        equity = pd.DataFrame(equity_raw) if equity_raw else pd.DataFrame()
        if not equity.empty and 'timestamp' in equity.columns:
            equity['timestamp_ms'] = equity['timestamp']
            equity['timestamp'] = pd.to_datetime(equity['timestamp'], unit='ms', utc=True)
            # Compute drawdown percentage if not present
            if 'drawdown_pct' not in equity.columns and 'equity' in equity.columns:
                peak = equity['equity'].cummax()
                dd = peak - equity['equity']
                equity['drawdown_pct'] = np.where(peak > 0, dd / peak * 100, 0.0)
    else:
        equity = pd.DataFrame()

    # Load stats
    stats_file = d / 'stats.json'
    stats = {}
    if stats_file.exists():
        with open(stats_file, 'r') as f:
            stats = json.load(f)

    # Load config
    config_file = d / 'config.json'
    config = {}
    if config_file.exists():
        with open(config_file, 'r') as f:
            config = json.load(f)

    # Load all optimization results
    all_results_file = d / 'all_results.json'
    if all_results_file.exists():
        with open(all_results_file, 'r') as f:
            all_raw = json.load(f)
        if all_raw:
            # Flatten params + stats into single rows
            rows = []
            for entry in all_raw:
                row = {}
                if 'params' in entry:
                    for k, v in entry['params'].items():
                        row[f'param_{k}'] = v
                if 'stats' in entry:
                    row.update(entry['stats'])
                if 'score' in entry:
                    row['score'] = entry['score']
                if 'rank' in entry:
                    row['rank'] = entry['rank']
                rows.append(row)
            all_results = pd.DataFrame(rows)
        else:
            all_results = pd.DataFrame()
    else:
        all_results = pd.DataFrame()

    # Load ticks path
    ticks_path_file = d / 'ticks_path.txt'
    ticks_path = None
    if ticks_path_file.exists():
        ticks_path = ticks_path_file.read_text().strip()

    return BacktestResults(
        trades=trades,
        equity=equity,
        stats=stats,
        config=config,
        all_results=all_results,
        ticks_path=ticks_path,
    )


# ─── CSV Export Loading ─────────────────────────────────────────────────────

def list_exports() -> list[str]:
    """List available CSV trade exports.

    Returns a list of filenames sorted by modification time (newest first).
    Also prints a formatted table for notebook display.
    """
    exports_dir = _get_exports_dir()
    if not exports_dir.exists():
        print("No exports directory found.")
        return []

    files = sorted(exports_dir.glob('*.csv'), key=lambda f: f.stat().st_mtime, reverse=True)
    if not files:
        print("No CSV exports found.")
        return []

    from datetime import datetime
    print(f"{'Filename':<40} {'Modified':<20} {'Size':>8}")
    print("-" * 70)
    for f in files:
        stat = f.stat()
        modified = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')
        size_kb = stat.st_size / 1024
        print(f"{f.name:<40} {modified:<20} {size_kb:>7.1f}K")

    return [f.name for f in files]


def load_csv(name_or_path: str = None) -> 'BacktestResults':
    """Load a CSV trade export into a BacktestResults for analysis.

    Args:
        name_or_path: CSV filename (e.g. "my_backtest.csv"), full path,
                      or None to load the most recent export.

    Returns:
        BacktestResults with trades, equity curve, and full analysis toolkit.
    """
    if name_or_path is None:
        exports_dir = _get_exports_dir()
        if not exports_dir.exists():
            raise FileNotFoundError(
                f"No exports directory found at {exports_dir}\n"
                "Export trades from the Analyzer tab first."
            )
        files = sorted(exports_dir.glob('*.csv'), key=lambda f: f.stat().st_mtime, reverse=True)
        if not files:
            raise FileNotFoundError("No CSV exports found in exports/ directory.")
        csv_path = files[0]
    else:
        p = Path(name_or_path)
        if p.is_absolute() or os.sep in name_or_path or '/' in name_or_path:
            csv_path = p
        else:
            if not name_or_path.endswith('.csv'):
                name_or_path += '.csv'
            csv_path = _get_exports_dir() / name_or_path

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    trades = pd.read_csv(csv_path)

    # timestamp columns: ISO string -> datetime + ms + ET
    for col in ['entryTime', 'exitTime']:
        if col in trades.columns:
            trades[col] = pd.to_datetime(trades[col], utc=True)
            trades[col + '_ms'] = (trades[col].astype('int64') // 10**6).astype('int64')
            try:
                trades[col + '_et'] = trades[col].dt.tz_convert('US/Eastern')
            except Exception:
                pass

    # durationSec -> duration (ms)
    if 'durationSec' in trades.columns:
        trades['duration'] = trades['durationSec'] * 1000
        trades.drop(columns=['durationSec'], inplace=True)

    # numeric coercion
    numeric_cols = ['pnl', 'pnlPercent', 'entryPrice', 'exitPrice',
                    'mae', 'mfe', 'snr', 'quantity', 'stopLoss', 'takeProfit']
    for col in numeric_cols:
        if col in trades.columns:
            trades[col] = pd.to_numeric(trades[col], errors='coerce')

    # tags: semicolon-separated string -> list (needed by by_tag())
    if 'tags' in trades.columns:
        trades['tags'] = trades['tags'].apply(
            lambda x: x.split(';') if isinstance(x, str) and x else []
        )

    # build equity curve from cumulative PnL
    starting_equity = 100_000.0
    equity = pd.DataFrame()
    if not trades.empty and 'pnl' in trades.columns:
        cum_pnl = trades['pnl'].cumsum()
        eq_values = starting_equity + cum_pnl
        peak = eq_values.cummax()
        dd = peak - eq_values
        dd_pct = np.where(peak > 0, dd / peak * 100, 0.0)

        equity = pd.DataFrame({
            'equity': eq_values.values,
            'drawdown_pct': dd_pct,
        })
        if 'exitTime' in trades.columns:
            equity['timestamp'] = trades['exitTime'].values
            equity['timestamp_ms'] = trades['exitTime_ms'].values

    print(f"Loaded {len(trades)} trades from {csv_path.name}")

    return BacktestResults(
        trades=trades,
        equity=equity,
        stats={},
        config={},
        all_results=pd.DataFrame(),
        ticks_path=None,
    )


# ─── MonteCarloResult ────────────────────────────────────────────────────────

class MonteCarloResult:
    """Result of Monte Carlo bootstrap simulation.

    Attributes:
        curves: np.ndarray of shape (n_simulations, n_trades) — cumulative equity
        final_equity: np.ndarray of final equity values per simulation
        max_drawdowns: np.ndarray of max drawdown per simulation
        starting_equity: float — starting equity value
    """

    def __init__(self, curves: np.ndarray, starting_equity: float):
        self.curves = curves
        self.starting_equity = starting_equity
        self.final_equity = curves[:, -1] if curves.shape[1] > 0 else np.array([starting_equity])
        # Compute max drawdown for each simulation
        peaks = np.maximum.accumulate(curves, axis=1)
        drawdowns = peaks - curves
        self.max_drawdowns = drawdowns.max(axis=1)

    def percentile(self, p: float) -> float:
        """Final equity at the given percentile (0-100)."""
        return float(np.percentile(self.final_equity, p))

    def ruin_probability(self, threshold: float) -> float:
        """Probability that equity drops below threshold at any point."""
        min_equity = self.curves.min(axis=1)
        return float((min_equity < threshold).mean())

    def confidence_interval(self, ci: float = 0.95) -> tuple:
        """Confidence interval for final equity.

        Args:
            ci: Confidence level (0-1), default 0.95 for 95% CI.

        Returns:
            (lower, upper) tuple.
        """
        alpha = (1 - ci) / 2
        lower = float(np.percentile(self.final_equity, alpha * 100))
        upper = float(np.percentile(self.final_equity, (1 - alpha) * 100))
        return (lower, upper)

    def expected_max_dd(self, ci: float = 0.95) -> float:
        """Expected max drawdown at given confidence level."""
        return float(np.percentile(self.max_drawdowns, ci * 100))

    def summary(self) -> pd.DataFrame:
        """Summary statistics of the Monte Carlo simulation."""
        rows = {
            'Simulations': len(self.final_equity),
            'Mean Final Equity': self.final_equity.mean(),
            'Median Final Equity': np.median(self.final_equity),
            'Std Dev': self.final_equity.std(),
            '5th Percentile': self.percentile(5),
            '25th Percentile': self.percentile(25),
            '75th Percentile': self.percentile(75),
            '95th Percentile': self.percentile(95),
            'Mean Max DD': self.max_drawdowns.mean(),
            '95th Pctile Max DD': self.expected_max_dd(0.95),
            'P(Ruin < 50%)': self.ruin_probability(self.starting_equity * 0.5),
        }
        return pd.DataFrame.from_dict(rows, orient='index', columns=['Value'])

    def plot(self, ci: float = 0.95, max_curves: int = 100):
        """Plot Monte Carlo equity fan chart with confidence bands.

        Args:
            ci: Confidence interval to shade (default 0.95).
            max_curves: Max individual curves to draw (default 100).
        """
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(12, 6))
        n_trades = self.curves.shape[1]
        x = np.arange(n_trades)

        # Draw sample curves (thin, transparent)
        n_draw = min(max_curves, len(self.curves))
        indices = np.random.choice(len(self.curves), n_draw, replace=False)
        for i in indices:
            ax.plot(x, self.curves[i], color='#7aa2f7', alpha=0.05, linewidth=0.5)

        # Percentile bands
        alpha = (1 - ci) / 2
        lower = np.percentile(self.curves, alpha * 100, axis=0)
        upper = np.percentile(self.curves, (1 - alpha) * 100, axis=0)
        median = np.median(self.curves, axis=0)

        ax.fill_between(x, lower, upper, alpha=0.2, color='#7aa2f7',
                         label=f'{ci*100:.0f}% CI')
        ax.plot(x, median, color='#73daca', linewidth=1.5, label='Median')
        ax.plot(x, np.mean(self.curves, axis=0), color='#f7768e',
                linewidth=1.0, linestyle='--', label='Mean')

        ax.set_xlabel('Trade #')
        ax.set_ylabel('Equity')
        ax.set_title(f'Monte Carlo Simulation ({len(self.curves)} runs)')
        ax.legend(loc='upper left')
        ax.set_facecolor('#08080b')
        fig.patch.set_facecolor('#08080b')
        ax.tick_params(colors='#a1a1aa')
        ax.xaxis.label.set_color('#a1a1aa')
        ax.yaxis.label.set_color('#a1a1aa')
        ax.title.set_color('#f4f4f5')
        for spine in ax.spines.values():
            spine.set_color('#1f1f26')
        ax.legend(facecolor='#111116', edgecolor='#1f1f26', labelcolor='#a1a1aa')

        plt.tight_layout()
        plt.show()
        return fig


# ─── BacktestResults ─────────────────────────────────────────────────────────

class BacktestResults:
    """Full backtest results with analysis toolkit.

    All data is exposed as pandas DataFrames — filter, group, transform
    however you want. Convenience methods are building blocks, not walls.

    Attributes:
        trades: pd.DataFrame — every trade with all fields.
        equity: pd.DataFrame — equity curve (timestamp, equity, drawdown).
        stats: dict — raw stats from the backtester.
        config: dict — strategy config, params, settings, date range.
        all_results: pd.DataFrame — all optimization combos (empty for single backtest).
        ticks_path: str or None — path to source parquet file.
    """

    def __init__(
        self,
        trades: pd.DataFrame,
        equity: pd.DataFrame,
        stats: dict,
        config: dict,
        all_results: pd.DataFrame,
        ticks_path: Optional[str] = None,
    ):
        self.trades = trades
        self.equity = equity
        self.stats = stats
        self.config = config
        self.all_results = all_results
        self.ticks_path = ticks_path

    def __repr__(self) -> str:
        n = len(self.trades)
        strategy = self.config.get('strategyName', 'unknown')
        pnl = self.trades['pnl'].sum() if not self.trades.empty and 'pnl' in self.trades.columns else 0
        return f"BacktestResults({n} trades, strategy='{strategy}', totalPnL=${pnl:.2f})"

    def __len__(self) -> int:
        return len(self.trades)

    # ── Internal helpers ──────────────────────────────────────────────────

    def _clone(self, trades: pd.DataFrame) -> BacktestResults:
        """Create a new BacktestResults with filtered trades but same config.

        Rebuilds the equity curve from the filtered trades so that
        .equity always matches .trades (no stale data from the original).
        """
        if trades.empty:
            equity = pd.DataFrame(columns=['timestamp', 'equity', 'drawdown', 'drawdown_pct'])
        else:
            starting_eq = self.config.get('startingEquity', 100000)
            cum_pnl = trades['pnl'].cumsum()
            eq_values = starting_eq + cum_pnl
            time_col = trades['entryTime'] if 'entryTime' in trades.columns else pd.RangeIndex(len(trades))
            equity = pd.DataFrame({
                'timestamp': time_col.values if hasattr(time_col, 'values') else time_col,
                'equity': eq_values.values,
            })
            peak = equity['equity'].cummax()
            equity['drawdown'] = peak - equity['equity']
            equity['drawdown_pct'] = np.where(peak > 0, equity['drawdown'] / peak * 100, 0.0)
        return BacktestResults(
            trades=trades.reset_index(drop=True),
            equity=equity,
            stats=self.stats,
            config=self.config,
            all_results=self.all_results,
            ticks_path=self.ticks_path,
        )

    def _require_trades(self):
        if self.trades.empty:
            raise ValueError("No trades available. Run a backtest first.")

    def _winners_mask(self) -> pd.Series:
        return self.trades['pnl'] > 0

    def _losers_mask(self) -> pd.Series:
        return self.trades['pnl'] <= 0

    @property
    def _pnl(self) -> pd.Series:
        return self.trades['pnl']

    # ── Dark theme plotting style ─────────────────────────────────────────

    @staticmethod
    def _style_ax(ax, fig, title: str = ''):
        """Apply QC dark theme to matplotlib axes."""
        ax.set_facecolor('#08080b')
        fig.patch.set_facecolor('#08080b')
        ax.tick_params(colors='#a1a1aa')
        ax.xaxis.label.set_color('#a1a1aa')
        ax.yaxis.label.set_color('#a1a1aa')
        if title:
            ax.set_title(title, color='#f4f4f5')
        for spine in ax.spines.values():
            spine.set_color('#1f1f26')

    @staticmethod
    def _style_legend(ax):
        leg = ax.legend(facecolor='#111116', edgecolor='#1f1f26', labelcolor='#a1a1aa')
        return leg

    # ── Filtering & Slicing ───────────────────────────────────────────────

    def where(self, **kwargs) -> BacktestResults:
        """Filter trades using Django-style field lookups. Returns new BacktestResults.

        Supported lookups:
            field=value       — exact match
            field__gt=value   — greater than
            field__lt=value   — less than
            field__gte=value  — greater than or equal
            field__lte=value  — less than or equal
            field__ne=value   — not equal
            field__in=[a,b]   — in list
            field__contains=s — string contains
            field__hour=h     — hour of timestamp (ET if available, else UTC)
            field__minute=m   — minute of timestamp
            field__dayofweek=d — day of week (0=Mon, 6=Sun)

        Examples:
            r.where(pnl__gt=0)                 # winners
            r.where(side='long')               # longs only
            r.where(duration__lt=300000)        # under 5 minutes
            r.where(entryTime__hour__gte=9)     # entries after 9am ET
        """
        self._require_trades()
        mask = pd.Series(True, index=self.trades.index)

        for key, value in kwargs.items():
            parts = key.split('__')
            field = parts[0]

            if len(parts) == 1:
                # Exact match
                mask &= self.trades[field] == value
            elif len(parts) == 2:
                op = parts[1]
                mask &= self._apply_op(field, op, value)
            elif len(parts) == 3:
                # e.g., entryTime__hour__gte=9
                field = parts[0]
                accessor = parts[1]
                op = parts[2]
                series = self._get_accessor(field, accessor)
                mask &= self._apply_op_series(series, op, value)

        return self._clone(self.trades[mask])

    def _apply_op(self, field: str, op: str, value: Any) -> pd.Series:
        """Apply a comparison operator to a field."""
        # Check if it's a timestamp accessor
        if op in ('hour', 'minute', 'dayofweek', 'day', 'month', 'year'):
            series = self._get_accessor(field, op)
            return series == value

        col = self.trades[field]
        ops = {
            'gt': lambda: col > value,
            'lt': lambda: col < value,
            'gte': lambda: col >= value,
            'lte': lambda: col <= value,
            'ne': lambda: col != value,
            'eq': lambda: col == value,
            'in': lambda: col.isin(value),
            'contains': lambda: col.astype(str).str.contains(str(value), na=False),
        }
        if op not in ops:
            raise ValueError(f"Unknown operator: __{op}. Use: gt, lt, gte, lte, ne, eq, in, contains, hour, minute, dayofweek")
        return ops[op]()

    def _apply_op_series(self, series: pd.Series, op: str, value: Any) -> pd.Series:
        """Apply comparison to an already-extracted series."""
        ops = {
            'gt': lambda: series > value,
            'lt': lambda: series < value,
            'gte': lambda: series >= value,
            'lte': lambda: series <= value,
            'ne': lambda: series != value,
            'eq': lambda: series == value,
        }
        if op not in ops:
            raise ValueError(f"Unknown operator: __{op}")
        return ops[op]()

    def _get_accessor(self, field: str, accessor: str) -> pd.Series:
        """Get a datetime accessor (hour, minute, etc.) from a timestamp field."""
        col = self.trades[field]
        # Prefer ET column if available
        et_col = field + '_et'
        if et_col in self.trades.columns:
            col = self.trades[et_col]
        if not hasattr(col, 'dt'):
            raise ValueError(f"Field '{field}' is not a datetime column. Cannot use __{accessor}.")
        return getattr(col.dt, accessor)

    def winners(self) -> BacktestResults:
        """Filter to winning trades (pnl > 0)."""
        self._require_trades()
        return self._clone(self.trades[self._winners_mask()])

    def losers(self) -> BacktestResults:
        """Filter to losing trades (pnl <= 0)."""
        self._require_trades()
        return self._clone(self.trades[self._losers_mask()])

    def longs(self) -> BacktestResults:
        """Filter to long trades only."""
        self._require_trades()
        return self._clone(self.trades[self.trades['side'] == 'long'])

    def shorts(self) -> BacktestResults:
        """Filter to short trades only."""
        self._require_trades()
        return self._clone(self.trades[self.trades['side'] == 'short'])

    def by_tag(self, tag: str) -> BacktestResults:
        """Filter to trades that have the specified tag.

        Args:
            tag: Tag string to filter by (e.g., 'morning', 'high_vol').
        """
        self._require_trades()
        if 'tags' not in self.trades.columns:
            raise ValueError("No tags column in trades. Run optimization with meta indicators.")
        mask = self.trades['tags'].apply(
            lambda t: tag in t if isinstance(t, (list, tuple)) else False
        )
        return self._clone(self.trades[mask])

    def by_exit(self, reason: str) -> BacktestResults:
        """Filter by exit reason: 'signal', 'sl_hit', 'tp_hit', 'eod'."""
        self._require_trades()
        return self._clone(self.trades[self.trades['exitReason'] == reason])

    def date_range(self, start: str, end: str) -> BacktestResults:
        """Filter trades to a date range.

        Args:
            start: Start date string (e.g., '2024-01-01').
            end: End date string (e.g., '2024-03-01').
        """
        self._require_trades()
        s = pd.Timestamp(start, tz='UTC')
        e = pd.Timestamp(end, tz='UTC') + pd.Timedelta(days=1)
        mask = (self.trades['entryTime'] >= s) & (self.trades['entryTime'] < e)
        return self._clone(self.trades[mask])

    def nth(self, n: int) -> pd.Series:
        """Get the nth trade as a pandas Series (0-indexed)."""
        self._require_trades()
        return self.trades.iloc[n]

    # ── Summary & Computed Stats ──────────────────────────────────────────

    def summary(self) -> pd.DataFrame:
        """Comprehensive statistics table. Prints and returns a DataFrame."""
        self._require_trades()
        t = self.trades
        pnl = t['pnl']
        wins = pnl[pnl > 0]
        losses = pnl[pnl <= 0]
        n = len(t)
        n_wins = len(wins)
        n_losses = len(losses)
        win_rate = n_wins / n * 100 if n > 0 else 0
        avg_win = wins.mean() if len(wins) > 0 else 0
        avg_loss = losses.mean() if len(losses) > 0 else 0
        gross_profit = wins.sum() if len(wins) > 0 else 0
        gross_loss = abs(losses.sum()) if len(losses) > 0 else 0

        rows = {}
        rows['Total Trades'] = n
        rows['Winning Trades'] = n_wins
        rows['Losing Trades'] = n_losses
        rows['Win Rate %'] = f"{win_rate:.1f}%"
        rows[''] = '─' * 20  # separator

        rows['Total PnL'] = f"${pnl.sum():.2f}"
        rows['Avg PnL'] = f"${pnl.mean():.2f}" if n > 0 else '$0.00'
        rows['Avg Win'] = f"${avg_win:.2f}"
        rows['Avg Loss'] = f"${avg_loss:.2f}"
        rows['Largest Win'] = f"${pnl.max():.2f}" if n > 0 else '$0.00'
        rows['Largest Loss'] = f"${pnl.min():.2f}" if n > 0 else '$0.00'
        rows[' '] = '─' * 20

        pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        rows['Profit Factor'] = f"{pf:.2f}"
        rows['Payoff Ratio'] = f"{abs(avg_win / avg_loss):.2f}" if avg_loss != 0 else '∞'
        rows['Expectancy'] = f"${self.expectancy():.2f}"
        rows['Kelly %'] = f"{self.kelly():.1f}%"
        rows['  '] = '─' * 20

        rows['Sharpe Ratio'] = f"{self._sharpe():.2f}"
        rows['Sortino Ratio'] = f"{self.sortino():.2f}"
        rows['Calmar Ratio'] = f"{self.calmar():.2f}"
        rows['Recovery Factor'] = f"{self.recovery_factor():.2f}"
        rows['   '] = '─' * 20

        # Drawdown
        if not self.equity.empty and 'equity' in self.equity.columns:
            eq = self.equity['equity']
            peak = eq.cummax()
            dd = peak - eq
            dd_pct = dd / peak * 100
            rows['Max Drawdown $'] = f"${dd.max():.2f}"
            rows['Max Drawdown %'] = f"{dd_pct.max():.1f}%"
            avg_dd = dd_pct[dd_pct > 0].mean() if (dd_pct > 0).any() else 0
            rows['Avg Drawdown %'] = f"{avg_dd:.1f}%"
        elif 'maxDrawdown' in self.stats:
            rows['Max Drawdown $'] = f"${self.stats['maxDrawdown']:.2f}"
            rows['Max Drawdown %'] = f"{self.stats.get('maxDrawdownPercent', 0):.1f}%"
        rows['    '] = '─' * 20

        # MAE/MFE
        if 'mae' in t.columns:
            rows['Avg MAE'] = f"${t['mae'].mean():.2f}"
            rows['Avg MFE'] = f"${t['mfe'].mean():.2f}" if 'mfe' in t.columns else 'N/A'
            rows['Edge Ratio'] = f"{self.edge_ratio():.2f}"
            if 'snr' in t.columns:
                valid_snr = t['snr'].replace([np.inf, -np.inf], np.nan).dropna()
                rows['Avg SNR'] = f"{valid_snr.mean():.2f}" if len(valid_snr) > 0 else 'N/A'
                rows['Median SNR'] = f"{valid_snr.median():.2f}" if len(valid_snr) > 0 else 'N/A'
        rows['     '] = '─' * 20

        # Streaks
        s = self.streaks()
        rows['Max Consecutive Wins'] = s['max_wins']
        rows['Max Consecutive Losses'] = s['max_losses']
        rows['      '] = '─' * 20

        # Duration
        if 'duration' in t.columns:
            avg_dur = t['duration'].mean()
            med_dur = t['duration'].median()
            rows['Avg Duration'] = _format_duration(avg_dur)
            rows['Median Duration'] = _format_duration(med_dur)

        # Trades per day
        if 'entryTime' in t.columns and len(t) >= 2:
            time_span = (t['entryTime'].max() - t['entryTime'].min()).total_seconds() / 86400
            if time_span > 0:
                rows['Trades/Day'] = f"{n / time_span:.1f}"

        df = pd.DataFrame.from_dict(rows, orient='index', columns=['Value'])
        return df

    def expectancy(self) -> float:
        """Expected $ per trade: (win_rate × avg_win) - (loss_rate × avg_loss)."""
        self._require_trades()
        pnl = self._pnl
        n = len(pnl)
        if n == 0:
            return 0.0
        wins = pnl[pnl > 0]
        losses = pnl[pnl <= 0]
        wr = len(wins) / n
        lr = len(losses) / n
        avg_w = wins.mean() if len(wins) > 0 else 0
        avg_l = abs(losses.mean()) if len(losses) > 0 else 0
        return wr * avg_w - lr * avg_l

    def kelly(self) -> float:
        """Kelly criterion — optimal fraction to risk per trade (%).

        Formula: K% = W - (1-W)/R where W=win_rate, R=payoff_ratio.
        """
        self._require_trades()
        pnl = self._pnl
        n = len(pnl)
        if n == 0:
            return 0.0
        wins = pnl[pnl > 0]
        losses = pnl[pnl <= 0]
        if len(losses) == 0 or len(wins) == 0:
            return 0.0
        w = len(wins) / n
        r = abs(wins.mean() / losses.mean())
        k = w - (1 - w) / r
        return k * 100

    def _sharpe(self) -> float:
        """Sharpe ratio (non-annualized): mean(pnl) / std(pnl)."""
        self._require_trades()
        pnl = self._pnl
        if len(pnl) < 2:
            return 0.0
        std = pnl.std()
        if std == 0:
            return 0.0
        return float(pnl.mean() / std)

    def sortino(self) -> float:
        """Sortino ratio — like Sharpe but penalizes only downside volatility."""
        self._require_trades()
        pnl = self._pnl
        if len(pnl) < 2:
            return 0.0
        downside = pnl[pnl < 0]
        if len(downside) == 0:
            return float('inf') if pnl.mean() > 0 else 0.0
        downside_std = downside.std()
        if downside_std == 0:
            return 0.0
        return float(pnl.mean() / downside_std)

    def calmar(self) -> float:
        """Calmar ratio — total return / max drawdown."""
        self._require_trades()
        total_pnl = self._pnl.sum()
        max_dd = self._max_drawdown_dollar()
        if max_dd == 0:
            return float('inf') if total_pnl > 0 else 0.0
        return float(total_pnl / max_dd)

    def recovery_factor(self) -> float:
        """Recovery factor — net profit / max drawdown."""
        return self.calmar()  # Same calculation

    def payoff_ratio(self) -> float:
        """Payoff ratio — avg_win / abs(avg_loss)."""
        self._require_trades()
        wins = self._pnl[self._pnl > 0]
        losses = self._pnl[self._pnl <= 0]
        if len(losses) == 0 or len(wins) == 0:
            return 0.0
        return float(abs(wins.mean() / losses.mean()))

    def _max_drawdown_dollar(self) -> float:
        """Max drawdown in dollars."""
        if not self.equity.empty and 'equity' in self.equity.columns:
            eq = self.equity['equity']
            peak = eq.cummax()
            return float((peak - eq).max())
        # Fallback: compute from trades
        if self.trades.empty:
            return 0.0
        cum_pnl = self._pnl.cumsum()
        peak = cum_pnl.cummax()
        return float((peak - cum_pnl).max())

    # ── Time-Based Analysis ───────────────────────────────────────────────

    def monthly_returns(self) -> pd.DataFrame:
        """Monthly PnL as a Year × Month pivot table."""
        self._require_trades()
        t = self.trades.copy()
        # Use ET if available
        time_col = 'entryTime_et' if 'entryTime_et' in t.columns else 'entryTime'
        t['_year'] = t[time_col].dt.year
        t['_month'] = t[time_col].dt.month
        pivot = t.pivot_table(values='pnl', index='_year', columns='_month',
                              aggfunc='sum', fill_value=0)
        month_names = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun',
                       7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'}
        pivot.columns = [month_names.get(c, c) for c in pivot.columns]
        pivot['Total'] = pivot.sum(axis=1)
        pivot.index.name = 'Year'
        return pivot

    def weekly_returns(self) -> pd.DataFrame:
        """Weekly PnL summary."""
        self._require_trades()
        t = self.trades.copy()
        time_col = 'entryTime_et' if 'entryTime_et' in t.columns else 'entryTime'
        t['_week'] = t[time_col].dt.isocalendar().week.astype(int)
        t['_year'] = t[time_col].dt.year
        grouped = t.groupby(['_year', '_week'])['pnl'].agg(['sum', 'count', 'mean'])
        grouped.columns = ['Total PnL', 'Trades', 'Avg PnL']
        grouped.index.names = ['Year', 'Week']
        return grouped

    def daily_returns(self) -> pd.DataFrame:
        """Daily PnL series."""
        self._require_trades()
        t = self.trades.copy()
        time_col = 'entryTime_et' if 'entryTime_et' in t.columns else 'entryTime'
        t['_date'] = t[time_col].dt.date
        grouped = t.groupby('_date')['pnl'].agg(['sum', 'count', 'mean'])
        grouped.columns = ['Total PnL', 'Trades', 'Avg PnL']
        grouped.index.name = 'Date'
        return grouped

    def by_hour(self, metric: str = 'pnl') -> pd.DataFrame:
        """Group trades by entry hour (Eastern Time if available).

        Args:
            metric: Column to aggregate ('pnl', 'mae', 'mfe', 'snr', 'duration').
        """
        self._require_trades()
        t = self.trades.copy()
        time_col = 'entryTime_et' if 'entryTime_et' in t.columns else 'entryTime'
        t['_hour'] = t[time_col].dt.hour
        grouped = t.groupby('_hour')[metric].agg(['sum', 'count', 'mean'])
        grouped.columns = ['Total', 'Trades', 'Avg']
        grouped.index.name = 'Hour (ET)'
        return grouped

    def by_weekday(self, metric: str = 'pnl') -> pd.DataFrame:
        """Group trades by day of week.

        Args:
            metric: Column to aggregate.
        """
        self._require_trades()
        t = self.trades.copy()
        time_col = 'entryTime_et' if 'entryTime_et' in t.columns else 'entryTime'
        t['_dow'] = t[time_col].dt.dayofweek
        grouped = t.groupby('_dow')[metric].agg(['sum', 'count', 'mean'])
        grouped.columns = ['Total', 'Trades', 'Avg']
        day_names = {0: 'Monday', 1: 'Tuesday', 2: 'Wednesday',
                     3: 'Thursday', 4: 'Friday', 5: 'Saturday', 6: 'Sunday'}
        grouped.index = grouped.index.map(day_names)
        grouped.index.name = 'Day'
        return grouped

    def by_month(self, metric: str = 'pnl') -> pd.DataFrame:
        """Group trades by month."""
        self._require_trades()
        t = self.trades.copy()
        time_col = 'entryTime_et' if 'entryTime_et' in t.columns else 'entryTime'
        t['_month'] = t[time_col].dt.month
        grouped = t.groupby('_month')[metric].agg(['sum', 'count', 'mean'])
        grouped.columns = ['Total', 'Trades', 'Avg']
        month_names = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun',
                       7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'}
        grouped.index = grouped.index.map(month_names)
        grouped.index.name = 'Month'
        return grouped

    def by_duration(self, buckets: Optional[list] = None) -> pd.DataFrame:
        """Group trades by holding time.

        Args:
            buckets: Duration bucket edges in milliseconds. Default:
                     [0, 60000, 300000, 900000, 3600000, inf] (1m, 5m, 15m, 1h, 1h+).
        """
        self._require_trades()
        if 'duration' not in self.trades.columns:
            raise ValueError("No 'duration' column in trades.")
        if buckets is None:
            buckets = [0, 60_000, 300_000, 900_000, 3_600_000, float('inf')]
        labels = []
        for i in range(len(buckets) - 1):
            lo = _format_duration(buckets[i]) if buckets[i] > 0 else '0'
            hi = _format_duration(buckets[i + 1]) if buckets[i + 1] != float('inf') else '∞'
            labels.append(f'{lo}–{hi}')

        t = self.trades.copy()
        t['_bucket'] = pd.cut(t['duration'], bins=buckets, labels=labels, right=False)
        grouped = t.groupby('_bucket', observed=True)['pnl'].agg(['sum', 'count', 'mean'])
        grouped.columns = ['Total PnL', 'Trades', 'Avg PnL']
        grouped.index.name = 'Duration'
        return grouped

    # ── Risk & Drawdown ───────────────────────────────────────────────────

    def drawdown_periods(self, top_n: int = 10) -> pd.DataFrame:
        """Top N drawdown periods with depth, duration, and recovery time.

        Returns DataFrame with: start, end, depth_$, depth_%, duration, recovery_trades.
        """
        self._require_trades()
        # Build equity from trades
        cum_pnl = self._pnl.cumsum()
        starting_eq = self.config.get('startingEquity', 100000)
        eq = cum_pnl + starting_eq

        peak = eq.cummax()
        dd = peak - eq

        # Find drawdown periods
        in_dd = dd > 0
        periods = []
        start_idx = None

        for i in range(len(dd)):
            if in_dd.iloc[i] and start_idx is None:
                start_idx = i
            elif not in_dd.iloc[i] and start_idx is not None:
                # DD ended — find max depth
                dd_slice = dd.iloc[start_idx:i]
                max_depth_idx = dd_slice.idxmax()
                max_depth = dd_slice.max()
                peak_val = peak.iloc[start_idx]
                depth_pct = max_depth / peak_val * 100 if peak_val > 0 else 0
                periods.append({
                    'Start Trade #': start_idx,
                    'End Trade #': i,
                    'Depth $': max_depth,
                    'Depth %': depth_pct,
                    'Trades in DD': i - start_idx,
                    'Recovery Trades': i - int(max_depth_idx),
                })
                start_idx = None

        # Handle open drawdown at end
        if start_idx is not None:
            dd_slice = dd.iloc[start_idx:]
            max_depth = dd_slice.max()
            peak_val = peak.iloc[start_idx]
            depth_pct = max_depth / peak_val * 100 if peak_val > 0 else 0
            periods.append({
                'Start Trade #': start_idx,
                'End Trade #': len(dd) - 1,
                'Depth $': max_depth,
                'Depth %': depth_pct,
                'Trades in DD': len(dd) - start_idx,
                'Recovery Trades': None,  # Still in drawdown
            })

        if not periods:
            return pd.DataFrame(columns=['Start Trade #', 'End Trade #', 'Depth $',
                                         'Depth %', 'Trades in DD', 'Recovery Trades'])

        result = pd.DataFrame(periods)
        result = result.sort_values('Depth $', ascending=False).head(top_n).reset_index(drop=True)
        return result

    def rolling_sharpe(self, window: int = 20) -> pd.Series:
        """Rolling Sharpe ratio over a trade window."""
        self._require_trades()
        pnl = self._pnl
        r_mean = pnl.rolling(window).mean()
        r_std = pnl.rolling(window).std()
        return (r_mean / r_std).rename('Rolling Sharpe')

    def rolling_win_rate(self, window: int = 20) -> pd.Series:
        """Rolling win rate (%) over a trade window."""
        self._require_trades()
        wins = (self._pnl > 0).astype(float)
        return (wins.rolling(window).mean() * 100).rename('Rolling Win Rate %')

    def rolling_pnl(self, window: int = 20) -> pd.Series:
        """Rolling average PnL over a trade window."""
        self._require_trades()
        return self._pnl.rolling(window).mean().rename('Rolling Avg PnL')

    def rolling_expectancy(self, window: int = 20) -> pd.Series:
        """Rolling expectancy over a trade window."""
        self._require_trades()
        pnl = self._pnl
        result = pd.Series(np.nan, index=pnl.index, name='Rolling Expectancy')
        for i in range(window, len(pnl) + 1):
            w = pnl.iloc[i - window:i]
            wins = w[w > 0]
            losses = w[w <= 0]
            wr = len(wins) / window
            lr = len(losses) / window
            avg_w = wins.mean() if len(wins) > 0 else 0
            avg_l = abs(losses.mean()) if len(losses) > 0 else 0
            result.iloc[i - 1] = wr * avg_w - lr * avg_l
        return result

    def underwater(self) -> pd.Series:
        """Running drawdown from peak (negative values = in drawdown)."""
        self._require_trades()
        cum_pnl = self._pnl.cumsum()
        peak = cum_pnl.cummax()
        return (cum_pnl - peak).rename('Underwater')

    # ── MAE/MFE Analysis ──────────────────────────────────────────────────

    def mae_mfe_analysis(self) -> pd.DataFrame:
        """Per-trade MAE/MFE analysis with derived metrics.

        Returns DataFrame with: mae, mfe, pnl, snr, edge_ratio, mfe_efficiency, mae_recovery.
        """
        self._require_trades()
        if 'mae' not in self.trades.columns or 'mfe' not in self.trades.columns:
            raise ValueError("Trades don't have MAE/MFE data.")

        t = self.trades[['pnl', 'mae', 'mfe']].copy()
        t['snr'] = self.trades['snr'] if 'snr' in self.trades.columns else np.nan
        t['outcome'] = np.where(t['pnl'] > 0, 'Win', 'Loss')

        # Edge ratio per trade (MFE / |MAE|)
        t['edge_ratio'] = np.where(
            t['mae'].abs() > 0,
            t['mfe'] / t['mae'].abs(),
            np.inf
        )

        # MFE efficiency: how much of MFE was captured as PnL
        t['mfe_efficiency'] = np.where(
            t['mfe'] > 0,
            t['pnl'] / t['mfe'],
            0
        )

        # MAE recovery: (MFE + MAE) / |MAE| — how well trade recovered from worst point
        t['mae_recovery'] = np.where(
            t['mae'].abs() > 0,
            (t['mfe'] + t['mae']) / t['mae'].abs(),
            np.nan
        )

        # Summary stats at bottom
        print(f"  Edge Ratio (avg MFE / avg |MAE|): {self.edge_ratio():.2f}")
        print(f"  Optimal SL (95th pctile MAE):     ${self.optimal_stop_loss(95):.2f}")
        print(f"  Optimal TP (75th pctile MFE):     ${self.optimal_take_profit(75):.2f}")
        print(f"  Avg MFE Efficiency:               {t['mfe_efficiency'].mean():.1%}")

        return t

    def optimal_stop_loss(self, percentile: float = 95) -> float:
        """What stop loss would have contained X% of adverse excursions?

        Args:
            percentile: Percentile of MAE to contain (default 95 → 95% of trades).

        Returns:
            Dollar value for stop loss (positive number).
        """
        self._require_trades()
        mae = self.trades['mae'].abs()
        return float(np.percentile(mae.dropna(), percentile))

    def optimal_take_profit(self, percentile: float = 75) -> float:
        """What take profit would have captured X% of favorable excursions?

        Args:
            percentile: Percentile of MFE to target (default 75).

        Returns:
            Dollar value for take profit.
        """
        self._require_trades()
        mfe = self.trades['mfe']
        return float(np.percentile(mfe.dropna(), percentile))

    def edge_ratio(self) -> float:
        """Edge ratio — avg MFE / avg |MAE|. Higher = better trade quality."""
        self._require_trades()
        if 'mae' not in self.trades.columns or 'mfe' not in self.trades.columns:
            return 0.0
        avg_mfe = self.trades['mfe'].mean()
        avg_mae = abs(self.trades['mae'].mean())
        if avg_mae == 0:
            return float('inf') if avg_mfe > 0 else 0.0
        return float(avg_mfe / avg_mae)

    def mfe_efficiency(self) -> pd.Series:
        """Per-trade MFE efficiency: pnl / mfe (how much MFE was captured)."""
        self._require_trades()
        mfe = self.trades['mfe']
        return (self._pnl / mfe.where(mfe > 0)).rename('MFE Efficiency')

    def mae_recovery(self) -> pd.Series:
        """Per-trade MAE recovery: (mfe + mae) / |mae|."""
        self._require_trades()
        mae = self.trades['mae']
        mfe = self.trades['mfe']
        return ((mfe + mae) / mae.abs().where(mae.abs() > 0)).rename('MAE Recovery')

    # ── Streak & Sequence Analysis ────────────────────────────────────────

    def streaks(self) -> dict:
        """Win/loss streak analysis.

        Returns dict with: max_wins, max_losses, current_streak,
                          avg_win_streak, avg_loss_streak, streak_series.
        """
        self._require_trades()
        outcomes = (self._pnl > 0).astype(int)  # 1=win, 0=loss

        # Build streak lengths
        streaks_list = []
        current_val = None
        current_len = 0
        for v in outcomes:
            if v == current_val:
                current_len += 1
            else:
                if current_val is not None:
                    streaks_list.append((current_val, current_len))
                current_val = v
                current_len = 1
        if current_val is not None:
            streaks_list.append((current_val, current_len))

        win_streaks = [l for v, l in streaks_list if v == 1]
        loss_streaks = [l for v, l in streaks_list if v == 0]

        # Current streak
        if streaks_list:
            last_val, last_len = streaks_list[-1]
            current = last_len if last_val == 1 else -last_len
        else:
            current = 0

        return {
            'max_wins': max(win_streaks) if win_streaks else 0,
            'max_losses': max(loss_streaks) if loss_streaks else 0,
            'current_streak': current,  # positive=wins, negative=losses
            'avg_win_streak': np.mean(win_streaks) if win_streaks else 0,
            'avg_loss_streak': np.mean(loss_streaks) if loss_streaks else 0,
            'streak_series': pd.Series([l * (1 if v == 1 else -1) for v, l in streaks_list],
                                        name='Streak Length'),
        }

    def autocorrelation(self, lags: int = 10) -> pd.Series:
        """PnL autocorrelation at different lags. Tests serial dependence.

        If significant autocorrelation exists, trade outcomes are not independent.
        """
        self._require_trades()
        pnl = self._pnl
        return pd.Series(
            [pnl.autocorr(lag=i) for i in range(1, lags + 1)],
            index=range(1, lags + 1),
            name='Autocorrelation'
        )

    def runs_test(self) -> dict:
        """Wald-Wolfowitz runs test for randomness of W/L sequence.

        Returns dict with: n_runs, expected_runs, z_score, p_value.
        A low p_value (<0.05) suggests the sequence is NOT random.
        """
        self._require_trades()
        from scipy import stats as scipy_stats

        outcomes = (self._pnl > 0).astype(int).values
        n = len(outcomes)
        n1 = outcomes.sum()  # wins
        n0 = n - n1          # losses

        if n1 == 0 or n0 == 0:
            return {'n_runs': 0, 'expected_runs': 0, 'z_score': 0, 'p_value': 1.0}

        # Count runs
        runs = 1
        for i in range(1, n):
            if outcomes[i] != outcomes[i - 1]:
                runs += 1

        # Expected runs and variance
        expected = 1 + (2 * n1 * n0) / n
        var = (2 * n1 * n0 * (2 * n1 * n0 - n)) / (n * n * (n - 1))

        if var <= 0:
            return {'n_runs': runs, 'expected_runs': expected, 'z_score': 0, 'p_value': 1.0}

        z = (runs - expected) / np.sqrt(var)
        p = 2 * (1 - scipy_stats.norm.cdf(abs(z)))

        return {
            'n_runs': runs,
            'expected_runs': round(expected, 1),
            'z_score': round(z, 3),
            'p_value': round(p, 4),
        }

    # ── Monte Carlo ───────────────────────────────────────────────────────

    def monte_carlo(self, n: int = 1000, method: str = 'bootstrap') -> MonteCarloResult:
        """Run Monte Carlo simulation by resampling trades.

        Args:
            n: Number of simulations (default 1000).
            method: 'bootstrap' (resample with replacement) or 'shuffle' (permutation).

        Returns:
            MonteCarloResult with equity curves, drawdowns, and statistics.
        """
        self._require_trades()
        pnl = self._pnl.values
        n_trades = len(pnl)
        starting_eq = self.config.get('startingEquity', 100000)

        curves = np.zeros((n, n_trades))

        for i in range(n):
            if method == 'bootstrap':
                sample = np.random.choice(pnl, size=n_trades, replace=True)
            elif method == 'shuffle':
                sample = np.random.permutation(pnl)
            else:
                raise ValueError(f"Unknown method: {method}. Use 'bootstrap' or 'shuffle'.")
            curves[i] = starting_eq + np.cumsum(sample)

        return MonteCarloResult(curves=curves, starting_equity=starting_eq)

    # ── Optimization Analysis ─────────────────────────────────────────────

    def top_params(self, n: int = 10, by: str = 'totalPnl') -> pd.DataFrame:
        """Top N parameter combinations by a metric.

        Args:
            n: Number of top results (default 10).
            by: Metric to sort by (default 'totalPnl').
        """
        if self.all_results.empty:
            raise ValueError("No optimization results. Run an optimization first.")
        return self.all_results.sort_values(by, ascending=False).head(n).reset_index(drop=True)

    def param_sensitivity(self, param_name: str) -> pd.DataFrame:
        """How does changing a parameter affect metrics?

        Groups all_results by param value and shows mean metrics.
        """
        if self.all_results.empty:
            raise ValueError("No optimization results.")
        col = f'param_{param_name}'
        if col not in self.all_results.columns:
            raise ValueError(f"Parameter '{param_name}' not found. Available: "
                           f"{[c.replace('param_', '') for c in self.all_results.columns if c.startswith('param_')]}")
        metric_cols = [c for c in self.all_results.columns
                       if not c.startswith('param_') and c not in ('score', 'rank')]
        return self.all_results.groupby(col)[metric_cols].mean()

    def param_correlation(self) -> pd.DataFrame:
        """Correlation matrix between parameters and metrics."""
        if self.all_results.empty:
            raise ValueError("No optimization results.")
        numeric = self.all_results.select_dtypes(include=[np.number])
        return numeric.corr()

    def param_heatmap(self, x_param: str, y_param: str, metric: str = 'totalPnl') -> pd.DataFrame:
        """2D pivot table for two parameters.

        Args:
            x_param: Parameter for columns.
            y_param: Parameter for rows.
            metric: Metric to show in cells (default 'totalPnl').
        """
        if self.all_results.empty:
            raise ValueError("No optimization results.")
        x_col = f'param_{x_param}'
        y_col = f'param_{y_param}'
        if x_col not in self.all_results.columns:
            raise ValueError(f"Parameter '{x_param}' not found.")
        if y_col not in self.all_results.columns:
            raise ValueError(f"Parameter '{y_param}' not found.")
        return self.all_results.pivot_table(values=metric, index=y_col, columns=x_col,
                                            aggfunc='mean')

    # ── Plotting ──────────────────────────────────────────────────────────

    def plot_equity(self, by_trade: bool = True, **kwargs):
        """Plot equity curve.

        Args:
            by_trade: If True, x-axis is trade number. If False, x-axis is time.
        """
        import matplotlib.pyplot as plt

        self._require_trades()
        starting_eq = self.config.get('startingEquity', 100000)
        eq = starting_eq + self._pnl.cumsum()

        fig, ax = plt.subplots(figsize=(12, 5))

        if by_trade:
            ax.plot(range(len(eq)), eq, color='#73daca', linewidth=1.2)
            ax.set_xlabel('Trade #')
        else:
            if 'entryTime' in self.trades.columns:
                ax.plot(self.trades['entryTime'], eq, color='#73daca', linewidth=1.2)
                ax.set_xlabel('Date')
                fig.autofmt_xdate()
            else:
                ax.plot(range(len(eq)), eq, color='#73daca', linewidth=1.2)
                ax.set_xlabel('Trade #')

        ax.axhline(y=starting_eq, color='#63636e', linewidth=0.5, linestyle='--')
        ax.set_ylabel('Equity')
        ax.fill_between(range(len(eq)) if by_trade else self.trades.get('entryTime', range(len(eq))),
                        starting_eq, eq,
                        where=eq >= starting_eq, alpha=0.1, color='#73daca')
        ax.fill_between(range(len(eq)) if by_trade else self.trades.get('entryTime', range(len(eq))),
                        starting_eq, eq,
                        where=eq < starting_eq, alpha=0.1, color='#f7768e')

        self._style_ax(ax, fig, 'Equity Curve')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_drawdown(self):
        """Plot underwater (drawdown) chart."""
        import matplotlib.pyplot as plt

        self._require_trades()
        uw = self.underwater()

        fig, ax = plt.subplots(figsize=(12, 4))
        ax.fill_between(range(len(uw)), 0, uw, color='#f7768e', alpha=0.4)
        ax.plot(range(len(uw)), uw, color='#f7768e', linewidth=0.8)
        ax.set_xlabel('Trade #')
        ax.set_ylabel('Drawdown ($)')
        self._style_ax(ax, fig, 'Underwater Chart')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_monthly_heatmap(self):
        """Plot monthly returns as a colored heatmap."""
        import matplotlib.pyplot as plt
        from matplotlib.colors import TwoSlopeNorm

        self._require_trades()
        mr = self.monthly_returns()
        mr_plot = mr.drop(columns='Total', errors='ignore')

        fig, ax = plt.subplots(figsize=(12, max(3, len(mr_plot) * 0.6)))
        vmax = max(abs(mr_plot.min().min()), abs(mr_plot.max().max()))
        if vmax == 0:
            vmax = 1
        norm = TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)

        im = ax.imshow(mr_plot.values, cmap='RdYlGn', aspect='auto', norm=norm)
        ax.set_xticks(range(len(mr_plot.columns)))
        ax.set_xticklabels(mr_plot.columns)
        ax.set_yticks(range(len(mr_plot.index)))
        ax.set_yticklabels(mr_plot.index)

        # Add text values
        for i in range(len(mr_plot.index)):
            for j in range(len(mr_plot.columns)):
                val = mr_plot.values[i, j]
                if val != 0:
                    color = 'black' if abs(val) > vmax * 0.7 else '#f4f4f5'
                    ax.text(j, i, f'${val:.0f}', ha='center', va='center',
                            fontsize=8, color=color)

        fig.colorbar(im, ax=ax, shrink=0.8)
        self._style_ax(ax, fig, 'Monthly Returns')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_distribution(self, field: str = 'pnl', bins: int = 50):
        """Plot trade PnL distribution histogram with stats overlay.

        Args:
            field: Trade field to histogram (default 'pnl').
            bins: Number of bins.
        """
        import matplotlib.pyplot as plt

        self._require_trades()
        data = self.trades[field].dropna()

        fig, ax = plt.subplots(figsize=(10, 5))

        # Color by positive/negative
        pos = data[data > 0]
        neg = data[data <= 0]
        all_bins = np.linspace(data.min(), data.max(), bins + 1)

        ax.hist(neg, bins=all_bins, color='#f7768e', alpha=0.7, label=f'Loss ({len(neg)})')
        ax.hist(pos, bins=all_bins, color='#73daca', alpha=0.7, label=f'Win ({len(pos)})')

        # Stats overlay
        ax.axvline(data.mean(), color='#e0af68', linestyle='--', linewidth=1,
                   label=f'Mean: ${data.mean():.2f}')
        ax.axvline(data.median(), color='#7aa2f7', linestyle='--', linewidth=1,
                   label=f'Median: ${data.median():.2f}')

        ax.set_xlabel(field.upper())
        ax.set_ylabel('Count')
        self._style_ax(ax, fig, f'{field.upper()} Distribution')
        self._style_legend(ax)
        plt.tight_layout()
        plt.show()
        return fig

    def plot_mae_mfe(self):
        """Scatter plot: MAE vs MFE, colored by trade outcome (win/loss)."""
        import matplotlib.pyplot as plt

        self._require_trades()
        if 'mae' not in self.trades.columns or 'mfe' not in self.trades.columns:
            raise ValueError("Trades don't have MAE/MFE data.")

        t = self.trades
        wins = t[t['pnl'] > 0]
        losses = t[t['pnl'] <= 0]

        fig, ax = plt.subplots(figsize=(8, 8))
        ax.scatter(wins['mae'].abs(), wins['mfe'], c='#73daca', alpha=0.5,
                   s=15, label=f'Winners ({len(wins)})', edgecolors='none')
        ax.scatter(losses['mae'].abs(), losses['mfe'], c='#f7768e', alpha=0.5,
                   s=15, label=f'Losers ({len(losses)})', edgecolors='none')

        # Diagonal line (break-even)
        lim = max(t['mae'].abs().max(), t['mfe'].max()) * 1.1
        ax.plot([0, lim], [0, lim], color='#63636e', linestyle='--', linewidth=0.5)

        # Optimal SL/TP lines
        sl = self.optimal_stop_loss(95)
        tp = self.optimal_take_profit(75)
        ax.axvline(sl, color='#f7768e', linestyle=':', alpha=0.6, label=f'95th SL: ${sl:.2f}')
        ax.axhline(tp, color='#73daca', linestyle=':', alpha=0.6, label=f'75th TP: ${tp:.2f}')

        ax.set_xlabel('|MAE| (Adverse Excursion)')
        ax.set_ylabel('MFE (Favorable Excursion)')
        self._style_ax(ax, fig, 'MAE vs MFE')
        self._style_legend(ax)
        plt.tight_layout()
        plt.show()
        return fig

    def plot_mae_distribution(self):
        """MAE distribution histogram with percentile lines."""
        import matplotlib.pyplot as plt

        self._require_trades()
        mae = self.trades['mae'].abs().dropna()

        fig, ax = plt.subplots(figsize=(10, 5))
        ax.hist(mae, bins=50, color='#f7768e', alpha=0.7)

        for p in [50, 75, 90, 95]:
            val = np.percentile(mae, p)
            ax.axvline(val, color='#e0af68', linestyle='--', linewidth=1,
                       label=f'{p}th: ${val:.2f}')

        ax.set_xlabel('|MAE|')
        ax.set_ylabel('Count')
        self._style_ax(ax, fig, 'MAE Distribution')
        self._style_legend(ax)
        plt.tight_layout()
        plt.show()
        return fig

    def plot_mfe_distribution(self):
        """MFE distribution histogram with percentile lines."""
        import matplotlib.pyplot as plt

        self._require_trades()
        mfe = self.trades['mfe'].dropna()

        fig, ax = plt.subplots(figsize=(10, 5))
        ax.hist(mfe, bins=50, color='#73daca', alpha=0.7)

        for p in [25, 50, 75, 90]:
            val = np.percentile(mfe, p)
            ax.axvline(val, color='#e0af68', linestyle='--', linewidth=1,
                       label=f'{p}th: ${val:.2f}')

        ax.set_xlabel('MFE')
        ax.set_ylabel('Count')
        self._style_ax(ax, fig, 'MFE Distribution')
        self._style_legend(ax)
        plt.tight_layout()
        plt.show()
        return fig

    def plot_by_hour(self):
        """PnL by hour of day bar chart."""
        import matplotlib.pyplot as plt

        self._require_trades()
        hourly = self.by_hour()

        fig, ax = plt.subplots(figsize=(10, 5))
        colors = ['#73daca' if v > 0 else '#f7768e' for v in hourly['Total']]
        ax.bar(hourly.index, hourly['Total'], color=colors, alpha=0.8)
        ax.set_xlabel('Hour (ET)')
        ax.set_ylabel('Total PnL')
        ax.set_xticks(hourly.index)
        self._style_ax(ax, fig, 'PnL by Hour of Day')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_by_weekday(self):
        """PnL by day of week bar chart."""
        import matplotlib.pyplot as plt

        self._require_trades()
        daily = self.by_weekday()

        fig, ax = plt.subplots(figsize=(8, 5))
        colors = ['#73daca' if v > 0 else '#f7768e' for v in daily['Total']]
        ax.bar(range(len(daily)), daily['Total'], color=colors, alpha=0.8)
        ax.set_xticks(range(len(daily)))
        ax.set_xticklabels(daily.index, rotation=45)
        ax.set_ylabel('Total PnL')
        self._style_ax(ax, fig, 'PnL by Day of Week')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_streaks(self):
        """Win/loss streak histogram."""
        import matplotlib.pyplot as plt

        self._require_trades()
        s = self.streaks()
        streaks_s = s['streak_series']

        fig, ax = plt.subplots(figsize=(10, 5))
        colors = ['#73daca' if v > 0 else '#f7768e' for v in streaks_s]
        ax.bar(range(len(streaks_s)), streaks_s, color=colors, alpha=0.8)
        ax.set_xlabel('Streak #')
        ax.set_ylabel('Length (+ = wins, - = losses)')
        ax.axhline(y=0, color='#63636e', linewidth=0.5)
        self._style_ax(ax, fig, 'Win/Loss Streaks')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_trade_pnl(self):
        """Sequential trade PnL bar chart."""
        import matplotlib.pyplot as plt

        self._require_trades()
        pnl = self._pnl

        fig, ax = plt.subplots(figsize=(12, 5))
        colors = ['#73daca' if v > 0 else '#f7768e' for v in pnl]
        ax.bar(range(len(pnl)), pnl, color=colors, alpha=0.8, width=1.0)
        ax.set_xlabel('Trade #')
        ax.set_ylabel('PnL')
        ax.axhline(y=0, color='#63636e', linewidth=0.5)
        self._style_ax(ax, fig, 'Trade PnL')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_rolling(self, metric: str = 'sharpe', window: int = 20):
        """Plot a rolling metric.

        Args:
            metric: One of 'sharpe', 'win_rate', 'pnl', 'expectancy'.
            window: Rolling window size (trades).
        """
        import matplotlib.pyplot as plt

        methods = {
            'sharpe': self.rolling_sharpe,
            'win_rate': self.rolling_win_rate,
            'pnl': self.rolling_pnl,
            'expectancy': self.rolling_expectancy,
        }
        if metric not in methods:
            raise ValueError(f"Unknown metric: {metric}. Use: {list(methods.keys())}")

        series = methods[metric](window)

        fig, ax = plt.subplots(figsize=(12, 5))
        ax.plot(range(len(series)), series, color='#7aa2f7', linewidth=1.0)
        ax.axhline(y=series.mean(), color='#e0af68', linestyle='--', linewidth=0.5,
                   label=f'Mean: {series.mean():.2f}')
        ax.set_xlabel('Trade #')
        ax.set_ylabel(series.name)
        self._style_ax(ax, fig, f'Rolling {metric.replace("_", " ").title()} (window={window})')
        self._style_legend(ax)
        plt.tight_layout()
        plt.show()
        return fig

    def plot_returns_vs_risk(self):
        """Scatter: daily return vs daily max drawdown."""
        import matplotlib.pyplot as plt

        self._require_trades()
        daily = self.daily_returns()

        fig, ax = plt.subplots(figsize=(8, 6))
        ax.scatter(daily['Total PnL'], daily['Trades'], c='#7aa2f7', alpha=0.6,
                   s=20, edgecolors='none')
        ax.set_xlabel('Daily PnL')
        ax.set_ylabel('# Trades')
        self._style_ax(ax, fig, 'Daily Returns vs Activity')
        plt.tight_layout()
        plt.show()
        return fig

    def plot_param_sensitivity(self, param: str, metric: str = 'totalPnl'):
        """Plot how a parameter affects a metric.

        Args:
            param: Parameter name (without 'param_' prefix).
            metric: Metric to plot (default 'totalPnl').
        """
        import matplotlib.pyplot as plt

        sens = self.param_sensitivity(param)

        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(sens.index, sens[metric], color='#7aa2f7', marker='o', markersize=4)
        ax.set_xlabel(param)
        ax.set_ylabel(metric)
        self._style_ax(ax, fig, f'Parameter Sensitivity: {param} → {metric}')
        plt.tight_layout()
        plt.show()
        return fig

    # ── Raw Data Access ───────────────────────────────────────────────────

    def load_ticks(self, date: Optional[str] = None) -> pd.DataFrame:
        """Load raw tick data from the source parquet file.

        Requires pyarrow to be installed.

        Args:
            date: Optional date string 'YYYY-MM-DD' to filter to a single day.

        Returns:
            DataFrame with tick data (timestamp, bidPrice, askPrice, etc.).
        """
        if not self.ticks_path:
            raise ValueError("No ticks path available in config.")
        if not os.path.exists(self.ticks_path):
            raise FileNotFoundError(f"Ticks file not found: {self.ticks_path}")

        df = pd.read_parquet(self.ticks_path)

        if date and 'timestamp' in df.columns:
            ts_col = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
            try:
                ts_et = ts_col.dt.tz_convert('US/Eastern')
                target = pd.Timestamp(date, tz='US/Eastern')
                mask = ts_et.dt.date == target.date()
            except Exception:
                target = pd.Timestamp(date, tz='UTC')
                mask = ts_col.dt.date == target.date()
            df = df[mask]

        return df

    def to_csv(self, path: str) -> None:
        """Export trades to CSV file.

        Args:
            path: Output file path.
        """
        self._require_trades()
        self.trades.to_csv(path, index=False)
        print(f"Exported {len(self.trades)} trades to {path}")

    def to_dict(self) -> dict:
        """Export everything as plain Python dicts/lists."""
        return {
            'trades': self.trades.to_dict(orient='records') if not self.trades.empty else [],
            'equity': self.equity.to_dict(orient='records') if not self.equity.empty else [],
            'stats': self.stats,
            'config': self.config,
            'all_results': self.all_results.to_dict(orient='records') if not self.all_results.empty else [],
        }

    # ── SL/TP Simulation (using MAE/MFE — no re-run needed) ──────────────

    def _simulate_pnl_array(self, sl: float = None, tp: float = None) -> np.ndarray:
        """Fast PnL simulation using MAE/MFE. Returns numpy array of simulated PnL.

        When both SL and TP would trigger on the same trade, uses the original
        trade outcome as a tiebreaker (winner → TP hit first, loser → SL hit first).

        Note: Simulation is most accurate for trades that exited via signal (not SL/TP).
        Trades that already hit SL/TP have censored MAE/MFE — the real excursion
        could have been larger. Use on signal-exit trades for best accuracy, or when
        simulating tighter SL/TP than the original.
        """
        mae_abs = self.trades['mae'].abs().values
        mfe = self.trades['mfe'].values
        pnl = self.trades['pnl'].values.copy()

        if sl is not None and tp is not None:
            sl_hit = mae_abs >= sl
            tp_hit = mfe >= tp
            sl_only = sl_hit & ~tp_hit
            tp_only = tp_hit & ~sl_hit
            both_winner = sl_hit & tp_hit & (pnl > 0)
            both_loser = sl_hit & tp_hit & (pnl <= 0)

            pnl[sl_only] = -sl
            pnl[tp_only] = tp
            pnl[both_winner] = tp
            pnl[both_loser] = -sl
        elif sl is not None:
            pnl[mae_abs >= sl] = -sl
        elif tp is not None:
            pnl[mfe >= tp] = tp

        return pnl

    def _quick_metrics(self, pnl: np.ndarray = None) -> dict:
        """Compute standard metrics from a PnL array (fast, no DataFrame overhead)."""
        if pnl is None:
            pnl = self.trades['pnl'].values
        n = len(pnl)
        if n == 0:
            return {'total_pnl': 0, 'avg_pnl': 0, 'win_rate': 0,
                    'profit_factor': 0, 'sharpe': 0, 'max_dd': 0,
                    'trades': 0, 'expectancy': 0}

        wins = pnl[pnl > 0]
        losses = pnl[pnl <= 0]
        total = float(pnl.sum())
        avg = float(pnl.mean())
        wr = len(wins) / n * 100
        gp = float(wins.sum()) if len(wins) > 0 else 0.0
        gl = float(abs(losses.sum())) if len(losses) > 0 else 0.0
        pf = gp / gl if gl > 0 else float('inf')
        std = float(pnl.std())
        sharpe = avg / std if std > 0 else 0.0

        cum = np.cumsum(pnl)
        peak = np.maximum.accumulate(cum)
        max_dd = float((peak - cum).max())

        avg_w = float(wins.mean()) if len(wins) > 0 else 0.0
        avg_l = float(abs(losses.mean())) if len(losses) > 0 else 0.0
        exp = (len(wins) / n) * avg_w - (len(losses) / n) * avg_l

        return {
            'total_pnl': total, 'avg_pnl': avg, 'win_rate': wr,
            'profit_factor': pf, 'sharpe': sharpe, 'max_dd': max_dd,
            'trades': n, 'expectancy': exp,
        }

    def simulate_sl_tp(self, sl: float = None, tp: float = None) -> 'BacktestResults':
        """Simulate different SL/TP using MAE/MFE data. Returns new BacktestResults.

        Uses each trade's MAE (max adverse excursion) and MFE (max favorable
        excursion) to estimate what would have happened with different stop loss
        and take profit levels — instantly, without re-running the backtest.

        Args:
            sl: Stop loss in $ (e.g., 30.0). None = no SL override.
            tp: Take profit in $ (e.g., 15.0). None = no TP override.

        Returns:
            New BacktestResults with simulated PnL, equity, and exit reasons.

        Examples:
            r.simulate_sl_tp(sl=30, tp=15).summary()
            r.simulate_sl_tp(sl=r.optimal_stop_loss(95)).plot_equity()
        """
        self._require_trades()
        if sl is None and tp is None:
            return self
        if 'mae' not in self.trades.columns or 'mfe' not in self.trades.columns:
            raise ValueError("Need MAE/MFE columns for SL/TP simulation. "
                             "Run a backtest with SL/TP tracking enabled.")

        t = self.trades.copy()
        mae_abs = t['mae'].abs()
        mfe = t['mfe']

        # Compute simulated PnL
        sim_pnl = self._simulate_pnl_array(sl=sl, tp=tp)
        t['pnl'] = sim_pnl

        # Update exit reasons
        if 'exitReason' in t.columns:
            exit_reasons = t['exitReason'].copy()
            if sl is not None and tp is not None:
                sl_hit = mae_abs >= sl
                tp_hit = mfe >= tp
                sl_only = sl_hit & ~tp_hit
                tp_only = tp_hit & ~sl_hit
                both_winner = sl_hit & tp_hit & (self.trades['pnl'] > 0)
                both_loser = sl_hit & tp_hit & (self.trades['pnl'] <= 0)
                exit_reasons[sl_only | both_loser] = 'sl_hit'
                exit_reasons[tp_only | both_winner] = 'tp_hit'
            elif sl is not None:
                exit_reasons[mae_abs >= sl] = 'sl_hit'
            elif tp is not None:
                exit_reasons[mfe >= tp] = 'tp_hit'
            t['exitReason'] = exit_reasons

        # Update pnlPercent if present
        if 'pnlPercent' in t.columns and 'entryPrice' in t.columns:
            t['pnlPercent'] = (t['pnl'] / t['entryPrice']) * 100

        # Rebuild equity curve from simulated PnL
        starting_eq = self.config.get('startingEquity', 10000)
        eq_values = starting_eq + np.cumsum(sim_pnl)
        time_col = t['entryTime'] if 'entryTime' in t.columns else pd.RangeIndex(len(t))
        sim_equity = pd.DataFrame({
            'timestamp': time_col,
            'equity': eq_values,
        })
        peak = sim_equity['equity'].cummax()
        sim_equity['drawdown'] = peak - sim_equity['equity']
        sim_equity['drawdown_pct'] = (sim_equity['drawdown'] / peak * 100).fillna(0)

        return BacktestResults(
            trades=t.reset_index(drop=True),
            equity=sim_equity,
            stats={},
            config=self.config,
            all_results=self.all_results,
            ticks_path=self.ticks_path,
        )

    def sweep_sl(self, start: float, stop: float, step: float,
                 tp: float = None) -> pd.DataFrame:
        """Test multiple stop loss values. Returns metrics for each SL.

        Args:
            start: Start of SL range (e.g., 10).
            stop: End of SL range (e.g., 100).
            step: Step size (e.g., 5).
            tp: Fixed take profit to use alongside (None = no TP).

        Returns:
            DataFrame indexed by SL with columns: total_pnl, win_rate, profit_factor, etc.

        Example:
            r.sweep_sl(10, 100, 5)
            r.sweep_sl(10, 100, 5, tp=20)
        """
        self._require_trades()
        rows = []
        for sl in np.arange(start, stop + step / 2, step):
            pnl = self._simulate_pnl_array(sl=float(sl), tp=tp)
            m = self._quick_metrics(pnl)
            m['sl'] = float(sl)
            rows.append(m)
        df = pd.DataFrame(rows)
        if 'sl' in df.columns:
            df = df.set_index('sl')
        return df

    def sweep_tp(self, start: float, stop: float, step: float,
                 sl: float = None) -> pd.DataFrame:
        """Test multiple take profit values. Returns metrics for each TP.

        Args:
            start: Start of TP range (e.g., 5).
            stop: End of TP range (e.g., 50).
            step: Step size (e.g., 5).
            sl: Fixed stop loss to use alongside (None = no SL).

        Returns:
            DataFrame indexed by TP with columns: total_pnl, win_rate, profit_factor, etc.

        Example:
            r.sweep_tp(5, 50, 5)
            r.sweep_tp(5, 50, 5, sl=30)
        """
        self._require_trades()
        rows = []
        for tp in np.arange(start, stop + step / 2, step):
            pnl = self._simulate_pnl_array(sl=sl, tp=float(tp))
            m = self._quick_metrics(pnl)
            m['tp'] = float(tp)
            rows.append(m)
        df = pd.DataFrame(rows)
        if 'tp' in df.columns:
            df = df.set_index('tp')
        return df

    def optimize_sl_tp(self, sl_range: tuple, tp_range: tuple) -> pd.DataFrame:
        """Grid search over SL/TP combinations using MAE/MFE simulation.

        Args:
            sl_range: (start, stop, step) for stop loss values.
            tp_range: (start, stop, step) for take profit values.

        Returns:
            DataFrame with columns: sl, tp, total_pnl, win_rate, profit_factor, etc.

        Example:
            grid = r.optimize_sl_tp(sl_range=(10, 100, 5), tp_range=(5, 50, 5))
            grid.sort_values('total_pnl', ascending=False).head(10)
        """
        self._require_trades()
        sl_values = np.arange(sl_range[0], sl_range[1] + sl_range[2] / 2, sl_range[2])
        tp_values = np.arange(tp_range[0], tp_range[1] + tp_range[2] / 2, tp_range[2])

        rows = []
        for sl in sl_values:
            for tp in tp_values:
                pnl = self._simulate_pnl_array(sl=float(sl), tp=float(tp))
                m = self._quick_metrics(pnl)
                m['sl'] = float(sl)
                m['tp'] = float(tp)
                rows.append(m)

        return pd.DataFrame(rows)

    def plot_sl_optimization(self, sl_range: tuple, tp: float = None,
                             metric: str = 'total_pnl'):
        """Plot a metric vs stop loss value.

        Args:
            sl_range: (start, stop, step) for stop loss values.
            tp: Fixed TP to use (None = no TP).
            metric: Column to plot (total_pnl, win_rate, profit_factor, sharpe, etc.).

        Example:
            r.plot_sl_optimization((10, 100, 5))
            r.plot_sl_optimization((10, 100, 5), tp=20, metric='sharpe')
        """
        import matplotlib.pyplot as plt

        sweep = self.sweep_sl(sl_range[0], sl_range[1], sl_range[2], tp=tp)
        fig, ax = plt.subplots(figsize=(12, 5))

        colors = ['#73daca' if v >= 0 else '#f7768e' for v in sweep[metric]]
        ax.bar(sweep.index, sweep[metric], color=colors, width=sl_range[2] * 0.8,
               edgecolor='none', alpha=0.85)

        # Highlight best
        best_idx = sweep[metric].idxmax()
        best_val = sweep[metric].max()
        ax.axvline(best_idx, color='#7aa2f7', linestyle='--', alpha=0.7, linewidth=1)
        ax.annotate(f'Best: SL=${best_idx:.1f}\n{metric}={best_val:.2f}',
                    xy=(best_idx, best_val), fontsize=9, color='#7aa2f7',
                    xytext=(10, 10), textcoords='offset points')

        tp_str = f', TP=${tp:.1f}' if tp is not None else ''
        self._style_ax(ax, fig, f'Stop Loss Optimization — {metric}{tp_str}')
        ax.set_xlabel('Stop Loss ($)')
        ax.set_ylabel(metric.replace('_', ' ').title())
        ax.axhline(0, color='#2a2a35', linewidth=0.5)

        plt.tight_layout()
        plt.show()
        return fig

    def plot_tp_optimization(self, tp_range: tuple, sl: float = None,
                             metric: str = 'total_pnl'):
        """Plot a metric vs take profit value.

        Args:
            tp_range: (start, stop, step) for take profit values.
            sl: Fixed SL to use (None = no SL).
            metric: Column to plot.

        Example:
            r.plot_tp_optimization((5, 50, 5))
            r.plot_tp_optimization((5, 50, 5), sl=30, metric='profit_factor')
        """
        import matplotlib.pyplot as plt

        sweep = self.sweep_tp(tp_range[0], tp_range[1], tp_range[2], sl=sl)
        fig, ax = plt.subplots(figsize=(12, 5))

        colors = ['#73daca' if v >= 0 else '#f7768e' for v in sweep[metric]]
        ax.bar(sweep.index, sweep[metric], color=colors, width=tp_range[2] * 0.8,
               edgecolor='none', alpha=0.85)

        best_idx = sweep[metric].idxmax()
        best_val = sweep[metric].max()
        ax.axvline(best_idx, color='#7aa2f7', linestyle='--', alpha=0.7, linewidth=1)
        ax.annotate(f'Best: TP=${best_idx:.1f}\n{metric}={best_val:.2f}',
                    xy=(best_idx, best_val), fontsize=9, color='#7aa2f7',
                    xytext=(10, 10), textcoords='offset points')

        sl_str = f', SL=${sl:.1f}' if sl is not None else ''
        self._style_ax(ax, fig, f'Take Profit Optimization — {metric}{sl_str}')
        ax.set_xlabel('Take Profit ($)')
        ax.set_ylabel(metric.replace('_', ' ').title())
        ax.axhline(0, color='#2a2a35', linewidth=0.5)

        plt.tight_layout()
        plt.show()
        return fig

    def plot_sl_tp_heatmap(self, sl_range: tuple, tp_range: tuple,
                           metric: str = 'total_pnl'):
        """Heatmap of a metric across SL x TP combinations.

        Args:
            sl_range: (start, stop, step) for stop loss.
            tp_range: (start, stop, step) for take profit.
            metric: Metric to display (total_pnl, win_rate, sharpe, etc.).

        Example:
            r.plot_sl_tp_heatmap(sl_range=(10, 100, 5), tp_range=(5, 50, 5))
            r.plot_sl_tp_heatmap((10, 80, 10), (5, 40, 5), metric='sharpe')
        """
        import matplotlib.pyplot as plt
        from matplotlib.colors import TwoSlopeNorm

        grid = self.optimize_sl_tp(sl_range, tp_range)
        pivot = grid.pivot_table(values=metric, index='tp', columns='sl')
        pivot = pivot.sort_index(ascending=False)  # TP high at top

        fig, ax = plt.subplots(figsize=(12, 8))

        # Diverging colormap centered at 0 (or median for non-PnL metrics)
        vmin, vmax = pivot.min().min(), pivot.max().max()
        if vmin < 0 < vmax:
            norm = TwoSlopeNorm(vmin=vmin, vcenter=0, vmax=vmax)
        else:
            norm = None

        im = ax.imshow(pivot.values, aspect='auto', cmap='RdYlGn', norm=norm,
                        interpolation='nearest')

        # Labels
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels([f'${v:.0f}' for v in pivot.columns], fontsize=8)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels([f'${v:.0f}' for v in pivot.index], fontsize=8)
        ax.set_xlabel('Stop Loss ($)')
        ax.set_ylabel('Take Profit ($)')

        # Annotate cells
        for i in range(len(pivot.index)):
            for j in range(len(pivot.columns)):
                val = pivot.values[i, j]
                text_color = '#08080b' if abs(val) > (vmax - vmin) * 0.3 else '#f4f4f5'
                if metric in ('total_pnl', 'avg_pnl', 'max_dd', 'expectancy'):
                    label = f'${val:.0f}'
                elif metric == 'win_rate':
                    label = f'{val:.0f}%'
                else:
                    label = f'{val:.2f}'
                ax.text(j, i, label, ha='center', va='center',
                        fontsize=7, color=text_color)

        # Find and mark the best cell
        best_flat = np.argmax(pivot.values) if metric != 'max_dd' else np.argmin(pivot.values)
        best_i, best_j = divmod(best_flat, len(pivot.columns))
        ax.add_patch(plt.Rectangle((best_j - 0.5, best_i - 0.5), 1, 1,
                                    fill=False, edgecolor='#7aa2f7', linewidth=2.5))

        cbar = fig.colorbar(im, ax=ax, shrink=0.8)
        cbar.ax.tick_params(colors='#a1a1aa')
        cbar.outline.set_edgecolor('#1f1f26')

        self._style_ax(ax, fig, f'SL/TP Optimization — {metric.replace("_", " ").title()}')
        plt.tight_layout()
        plt.show()
        return fig

    # ── Bridge (communicate with QC app for re-runs) ─────────────────────

    def rerun(self, tags: list = None, export: bool = True) -> 'BacktestResults':
        """Re-run backtest through the Rust engine with a tag filter.

        Requires the QC app to be running with signal bundles preserved
        (run an optimization first, then click Analyze).

        Args:
            tags: List of tags to filter by (e.g., ['morning', 'high_vol']).
                  Empty list or None = no tag filter.
            export: Whether to export results to analysis dir (default True).

        Returns:
            New BacktestResults with re-run results.

        Example:
            filtered = r.rerun(tags=['morning'])
            filtered.summary()
        """
        bridge = _get_bridge_info()
        if bridge is None:
            raise ConnectionError(
                "Cannot connect to QC app. Make sure the app is running "
                "and you've run an optimization first."
            )
        import urllib.request
        url = f"http://127.0.0.1:{bridge['port']}/rerun"
        payload = json.dumps({'tags': tags or [], 'export': export}).encode()
        req = urllib.request.Request(url, data=payload,
                                     headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode())
        except Exception as e:
            raise ConnectionError(f"Bridge call failed: {e}")

        if 'error' in result:
            raise RuntimeError(result['error'])

        if export and 'analysisDir' in result:
            return load(result['analysisDir'])
        return self

    def run_backtest(self, strategy: str = None, params: dict = None,
                     data_file: str = None) -> 'BacktestResults':
        """Run a new backtest through the QC app's Rust engine.

        Requires the QC app to be running. Triggers a full backtest execution
        with the specified strategy and parameters.

        Args:
            strategy: Strategy name or file path. None = use current strategy.
            params: Parameter overrides (e.g., {'stop_loss_usd': 30, 'take_profit_usd': 15}).
            data_file: Path to parquet data file. None = use current data.

        Returns:
            New BacktestResults with the backtest output.

        Example:
            r2 = r.run_backtest(params={'stop_loss_usd': 30, 'take_profit_usd': 15})
            r2.summary()
            r2.plot_equity()
        """
        bridge = _get_bridge_info()
        if bridge is None:
            raise ConnectionError(
                "Cannot connect to QC app. Make sure the app is running."
            )
        import urllib.request
        url = f"http://127.0.0.1:{bridge['port']}/backtest"
        payload = json.dumps({
            'strategy': strategy,
            'params': params or {},
            'dataFile': data_file,
        }).encode()
        req = urllib.request.Request(url, data=payload,
                                     headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                result = json.loads(resp.read().decode())
        except Exception as e:
            raise ConnectionError(f"Bridge call failed: {e}")

        if 'error' in result:
            raise RuntimeError(result['error'])

        if 'analysisDir' in result:
            return load(result['analysisDir'])
        raise RuntimeError("No analysis directory returned from backtest.")

    @staticmethod
    def bridge_status() -> dict:
        """Check if the QC app bridge is available.

        Returns:
            Dict with 'connected' (bool), 'port' (int or None), and status info.
        """
        bridge = _get_bridge_info()
        if bridge is None:
            return {'connected': False, 'port': None, 'message': 'Bridge not found'}
        import urllib.request
        try:
            url = f"http://127.0.0.1:{bridge['port']}/status"
            with urllib.request.urlopen(url, timeout=2) as resp:
                data = json.loads(resp.read().decode())
            return {'connected': True, 'port': bridge['port'], **data}
        except Exception:
            return {'connected': False, 'port': bridge['port'],
                    'message': 'Bridge file exists but server not responding'}


# ─── Bridge Discovery ─────────────────────────────────────────────────────────

def _get_bridge_info() -> Optional[dict]:
    """Read bridge.json to find the QC app's HTTP bridge port."""
    bridge_file = _get_analysis_dir() / 'bridge.json'
    if not bridge_file.exists():
        return None
    try:
        with open(bridge_file, 'r') as f:
            return json.load(f)
    except Exception:
        return None


# ─── Utilities ────────────────────────────────────────────────────────────────

def _format_duration(ms: float) -> str:
    """Format milliseconds to human-readable duration."""
    if ms == float('inf'):
        return '∞'
    seconds = ms / 1000
    if seconds < 60:
        return f"{seconds:.0f}s"
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.0f}m"
    hours = minutes / 60
    if hours < 24:
        return f"{hours:.1f}h"
    days = hours / 24
    return f"{days:.1f}d"
