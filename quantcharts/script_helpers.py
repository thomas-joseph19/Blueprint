"""
Script Helpers - Optional integrations for scripts

These helpers are OPTIONAL - scripts can be plain Python without importing anything.
Use these when you want to interact with the Quant Charts application.

Example:
    from quant_charts.script_helpers import get_chart_data, export_csv

    # Get current chart data
    df = get_chart_data()
    print(f"Loaded {len(df)} bars")

    # Analyze and export
    high_volume = df[df['volume'] > df['volume'].mean()]
    export_csv(high_volume, "high_volume_bars.csv")
"""

import pandas as pd
import json
import os
from typing import Optional, Dict, Any, List
from pathlib import Path


# ============================================================================
# CHART DATA ACCESS
# ============================================================================

def get_chart_data() -> pd.DataFrame:
    """
    Get the current chart's OHLCV data as a pandas DataFrame.

    Returns a DataFrame with columns:
        - time: Unix timestamp (ms)
        - open: Opening price
        - high: Highest price
        - low: Lowest price
        - close: Closing price
        - volume: Volume

    For tick data, also includes:
        - bidPrice, askPrice, midPrice, spread

    Example:
        df = get_chart_data()
        print(f"Date range: {df['time'].min()} to {df['time'].max()}")
        print(f"Average close: {df['close'].mean():.2f}")
    """
    # This will be injected by the execution environment
    try:
        import __chart_context__ as ctx
        return ctx.get_chart_data()
    except ImportError:
        # Fallback: return empty DataFrame if not in chart context
        print("[Warning] get_chart_data() called outside of chart context")
        return pd.DataFrame(columns=['time', 'open', 'high', 'low', 'close', 'volume'])


def get_symbol() -> str:
    """
    Get the current chart's symbol/ticker.

    Example:
        symbol = get_symbol()
        print(f"Analyzing {symbol}")
    """
    try:
        import __chart_context__ as ctx
        return ctx.get_symbol()
    except ImportError:
        return "UNKNOWN"


def get_timeframe() -> str:
    """
    Get the current chart's timeframe.

    Returns timeframe string like "1m", "5m", "1h", "1D", etc.

    Example:
        tf = get_timeframe()
        print(f"Timeframe: {tf}")
    """
    try:
        import __chart_context__ as ctx
        return ctx.get_timeframe()
    except ImportError:
        return "1D"


# ============================================================================
# DATA EXPORT
# ============================================================================

def get_data_folder() -> str:
    """
    Get the path to the workspace's data folder.

    Files exported here will appear in the Data section of the file explorer.
    """
    try:
        import __chart_context__ as ctx
        return ctx.get_data_folder()
    except ImportError:
        return os.path.expanduser("~/quant-charts-data")


def export_csv(df: pd.DataFrame, filename: str, subfolder: str = "converted") -> str:
    """
    Export a DataFrame to CSV in the data folder.

    Args:
        df: DataFrame to export
        filename: Output filename (will add .csv if not present)
        subfolder: Subfolder within data folder (default: "converted")

    Returns:
        Full path to the exported file

    Example:
        df = get_chart_data()
        filtered = df[df['volume'] > 1000]
        path = export_csv(filtered, "high_volume.csv")
        print(f"Exported to: {path}")
    """
    if not filename.endswith('.csv'):
        filename += '.csv'

    data_folder = get_data_folder()
    output_dir = Path(data_folder) / subfolder
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename
    df.to_csv(output_path, index=False)

    print(f"Exported {len(df)} rows to {output_path}")
    return str(output_path)


def export_parquet(df: pd.DataFrame, filename: str, subfolder: str = "converted") -> str:
    """
    Export a DataFrame to Parquet format (fast, compressed).

    Args:
        df: DataFrame to export
        filename: Output filename (will add .parquet if not present)
        subfolder: Subfolder within data folder (default: "converted")

    Returns:
        Full path to the exported file

    Example:
        df = get_chart_data()
        path = export_parquet(df, "processed_data")
        print(f"Exported to: {path}")
    """
    if not filename.endswith('.parquet'):
        filename += '.parquet'

    data_folder = get_data_folder()
    output_dir = Path(data_folder) / subfolder
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename
    df.to_parquet(output_path, index=False)

    print(f"Exported {len(df)} rows to {output_path}")
    return str(output_path)


def export_json(data: Any, filename: str, subfolder: str = "converted") -> str:
    """
    Export data to JSON file.

    Args:
        data: Python object to export (dict, list, etc.)
        filename: Output filename (will add .json if not present)
        subfolder: Subfolder within data folder (default: "converted")

    Returns:
        Full path to the exported file
    """
    if not filename.endswith('.json'):
        filename += '.json'

    data_folder = get_data_folder()
    output_dir = Path(data_folder) / subfolder
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2, default=str)

    print(f"Exported to {output_path}")
    return str(output_path)


# ============================================================================
# INDICATOR ACCESS
# ============================================================================

def get_indicators() -> List[Dict[str, Any]]:
    """
    Get list of indicators currently running on the chart.

    Returns list of dicts with:
        - name: Indicator name
        - id: Unique instance ID
        - parameters: Current parameter values

    Example:
        for ind in get_indicators():
            print(f"{ind['name']}: {ind['parameters']}")
    """
    try:
        import __chart_context__ as ctx
        return ctx.get_indicators()
    except ImportError:
        return []


def get_indicator_values(indicator_name: str) -> Optional[pd.DataFrame]:
    """
    Get the output values from a specific indicator.

    Args:
        indicator_name: Name of the indicator (e.g., "SMA", "RSI")

    Returns:
        DataFrame with indicator series, or None if not found

    Example:
        sma_data = get_indicator_values("SMA")
        if sma_data is not None:
            print(f"SMA values: {sma_data.tail()}")
    """
    try:
        import __chart_context__ as ctx
        return ctx.get_indicator_values(indicator_name)
    except ImportError:
        return None


# ============================================================================
# CONVENIENCE IMPORTS (for use in scripts)
# ============================================================================

# Common data science imports - re-export for convenience
try:
    import numpy as np
    import matplotlib.pyplot as plt
except ImportError:
    pass


__all__ = [
    # Chart data
    "get_chart_data",
    "get_symbol",
    "get_timeframe",
    # Export
    "get_data_folder",
    "export_csv",
    "export_parquet",
    "export_json",
    # Indicators
    "get_indicators",
    "get_indicator_values",
]
