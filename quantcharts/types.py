"""
Type definitions for Quant Charts
"""

from enum import Enum


class Source(str, Enum):
    """
    Data source options for indicators.

    TBBO (Top of Book) fields - raw tick data:
        BID: Best bid price
        ASK: Best ask price
        MID: Mid price (bid + ask) / 2
        SPREAD: Spread (ask - bid)

    OHLC fields - native or computed from mid price for tick data:
        OPEN, HIGH, LOW, CLOSE: Standard OHLC prices
        VOLUME: Trading volume (if available)
        DELTA: Order flow delta (buys - sells)
        VWAP: Volume weighted average price
        HL2, HLC3, OHLC4: Composite price calculations
    """
    # TBBO tick data fields
    BID = "bidPrice"
    ASK = "askPrice"
    MID = "midPrice"
    SPREAD = "spread"

    # Standard OHLC fields (computed from midPrice for tick data, native for OHLC data)
    OPEN = "open"
    HIGH = "high"
    LOW = "low"
    CLOSE = "close"
    VOLUME = "volume"

    # Extended OHLC fields (order flow data)
    DELTA = "delta"  # Order flow delta (buys - sells)
    VWAP = "vwap"    # Volume weighted average price

    # Composite price calculations
    HL2 = "hl2"  # (high + low) / 2
    HLC3 = "hlc3"  # (high + low + close) / 3
    OHLC4 = "ohlc4"  # (open + high + low + close) / 4

    def __str__(self):
        return self.value


class DataMode(str, Enum):
    """
    Data mode - specifies what data types an indicator/strategy is compatible with.
    Also controls which timeframes the user can select in the UI.

    TICK: Requires tick data (bid/ask/spread fields).
          Timeframe is locked to tick in the UI — user cannot change it.
          Use when your logic specifically uses bid/ask prices or spread.

    OHLC: Requires OHLC bars (open/high/low/close varying).
          User can select OHLC timeframes in the UI, but not tick.
          Use when your logic needs real OHLC variation (e.g., ATR, Bollinger Bands).

    BOTH: Works with both tick and OHLC data (default).
          User can select any timeframe in the UI (tick or any OHLC interval).
          Most indicators/strategies should use this mode for maximum flexibility.
    """
    TICK = "tick"   # Tick only — timeframe locked in UI
    OHLC = "ohlc"   # OHLC only — user selects OHLC timeframe in UI
    BOTH = "both"   # Both — user selects any timeframe in UI (default)

    def __str__(self):
        return self.value


class Timeframe(str, Enum):
    """
    Timeframe enum for decorators and chart control.

    For strategies: Controls data aggregation. The default execution timeframe —
    users can override this in the UI when data_mode allows it.
      - TICK: Execute on raw tick data (no aggregation)
      - M1/M5/etc.: Aggregate tick data into OHLC bars at this interval

    For indicators: Controls visibility filtering on the chart.
      - TICK: Visible on all chart timeframes (default)
      - M1/M5/etc.: Only visible when the chart matches this timeframe

    Values: TICK, S1, S5, S10, S30, M1, M5, M15, M30, H1, H4

    Example:
        @strategy(name="MA Crossover", timeframe=Timeframe.M1, data_mode="both")
        @indicator("RSI", overlay=False, data_mode="both")
    """
    TICK = "tick"   # Raw tick data (no aggregation)
    S1 = "1s"       # 1 second bars
    S5 = "5s"       # 5 second bars
    S10 = "10s"     # 10 second bars
    S30 = "30s"     # 30 second bars
    M1 = "1m"       # 1 minute bars
    M5 = "5m"       # 5 minute bars
    M15 = "15m"     # 15 minute bars
    M30 = "30m"     # 30 minute bars
    H1 = "1h"       # 1 hour bars
    H4 = "4h"       # 4 hour bars

    def __str__(self):
        return self.value


class PlotType(str, Enum):
    """
    Plot visualization types
    """
    LINE = "line"
    HISTOGRAM = "histogram"
    AREA = "area"
    COLUMNS = "columns"
    CROSS = "cross"
    CIRCLES = "circles"
    STEPLINE = "stepline"

    def __str__(self):
        return self.value
