# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

"""
{FILENAME}
Created: {TIMESTAMP}

{DESCRIPTION}
"""

from quant_charts import strategy, input, indicators, cross_above, cross_below, Timeframe


@strategy(
    name="{NAME}",
    description="Enter description here",
    overlay=True,  # Set False for separate pane
    timeframe=Timeframe.M1,  # Aggregation timeframe (TICK for raw data)
    data_mode="both",  # "tick"=tick only, "ohlc"=OHLC only, "both"=user picks in UI
)
class {CLASS_NAME}:
    """
    Your trading strategy class

    Available DataFrame columns:
    - df['timestamp']: Unix timestamp (nanoseconds)
    - df['open']: Opening price
    - df['high']: High price
    - df['low']: Low price
    - df['close']: Closing price
    - df['volume']: Volume (if available)
    """

    # Define your parameters here
    fast_period = input.int(
        default=10,
        label="Fast Period",
        min=1,
        max=100,
        tooltip="Fast moving average period"
    )

    slow_period = input.int(
        default=20,
        label="Slow Period",
        min=1,
        max=200,
        tooltip="Slow moving average period"
    )

    def calculate(self, df):
        """
        Calculate strategy signals

        Args:
            df: pandas DataFrame with OHLCV data

        Returns:
            Dict with entry/exit boolean series for signals
        """
        # Example: Moving average crossover strategy using indicators
        fast_ma = indicators.sma(period=self.fast_period, color="#2962FF")
        slow_ma = indicators.sma(period=self.slow_period, color="#FF6D00")

        # Generate signals using cross functions
        return {
            'entry_long': cross_above(fast_ma, slow_ma),
            'exit_long': cross_below(fast_ma, slow_ma),
            'entry_short': cross_below(fast_ma, slow_ma),
            'exit_short': cross_above(fast_ma, slow_ma),
        }
