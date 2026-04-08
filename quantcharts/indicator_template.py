# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

"""
{FILENAME}
Created: {TIMESTAMP}

{DESCRIPTION}

================================================================================
HOW TO CREATE AN INDICATOR - A BEGINNER'S GUIDE
================================================================================

This template shows you how to create indicators for Quant Charts.
It's designed to be super easy - if you know basic Python, you're ready!

STEP 1: Import what you need
STEP 2: Add the @indicator decorator
STEP 3: Define parameters as class attributes
STEP 4: Write your calculation in calculate(self, df)
STEP 5: Plot the result

Let's go through each step below...
"""

# =============================================================================
# STEP 1: IMPORT WHAT YOU NEED
# =============================================================================
# These are the building blocks for your indicator.
#
# - indicator: The decorator that makes your class into an indicator
# - input: Create adjustable parameters (period, color, etc.)
# - plot: Draw lines on the chart
# - close: Access closing prices (this is a pandas Series!)
# - hline: Draw horizontal reference lines (optional)
# - fill: Fill area between two lines (optional)

from quant_charts import indicator, input, plot, close


# =============================================================================
# STEP 2: ADD THE @indicator DECORATOR
# =============================================================================
# The decorator tells Quant Charts this is an indicator.
#
# Parameters:
#   - First arg: The name shown in the UI (e.g., "SMA", "RSI")
#   - overlay=True: Draw ON the price chart (like moving averages)
#   - overlay=False: Draw in a SEPARATE pane (like RSI, MACD)
#
# Example for an oscillator that needs its own pane:
#   @indicator("RSI", overlay=False)

@indicator("{NAME}", overlay=True, data_mode="both")  # data_mode: "tick", "ohlc", or "both"
class {CLASS_NAME}:
    # =========================================================================
    # STEP 3: DEFINE PARAMETERS
    # =========================================================================
    # Each parameter becomes a slider/input in the settings panel.
    # Users can adjust these without editing your code!
    #
    # Format: name = input.type(default, "Label", options...)
    #
    # Available types:
    #   input.int()    - Whole numbers (periods, lookbacks)
    #   input.float()  - Decimals (multipliers, thresholds)
    #   input.bool()   - True/False toggle
    #   input.color()  - Color picker
    #   input.string() - Text or dropdown menu

    period = input.int(20, "Period", min=1, max=500)
    color = input.color("#2962FF", "Line Color")

    def calculate(self, df):
        """
        {NAME} Indicator

        This is your indicator's description.
        Write a brief explanation of what it does.
        """

        # =====================================================================
        # STEP 4: WRITE YOUR CALCULATION
        # =====================================================================
        # The 'close' variable is a pandas Series containing all closing prices.
        # Use 'self.period' and 'self.color' to access your parameters.
        #
        # You can use ANY pandas operations on it:
        #
        #   close.rolling(20).mean()     - Simple moving average
        #   close.ewm(span=20).mean()    - Exponential moving average
        #   close.diff()                  - Price change from previous bar
        #   close.pct_change()            - Percentage change
        #   close.rolling(20).std()       - Standard deviation (volatility)
        #   close.shift(1)                - Previous bar's value
        #   close > close.shift(1)        - True if price went up
        #
        # Example: Simple Moving Average
        result = close.rolling(self.period).mean()

        # =====================================================================
        # STEP 5: PLOT THE RESULT
        # =====================================================================
        # Use plot() to draw your indicator on the chart.
        #
        # Parameters:
        #   - series: Your calculated data (pandas Series)
        #   - name: Label shown in the legend
        #   - color: Hex color (e.g., "#2962FF" is blue)
        #   - linewidth: Line thickness (1-5, default is 2)

        plot(result, f"{NAME}({self.period})", color=self.color, linewidth=2)


# =============================================================================
# THAT'S IT! Your indicator is ready.
# =============================================================================
# Save this file and it will automatically appear in your indicator list.
# The period and color can be adjusted in the settings panel.


# =============================================================================
# BONUS: MORE EXAMPLES
# =============================================================================
#
# --- Example: RSI with tags (overbought/oversold) ---
# from quant_charts import indicator, input, plot, hline, close, define_tag
#
# @indicator("RSI", overlay=False)
# class RSI:
#     period = input.int(14, "Period", min=2, max=100)
#     overbought = input.int(70, "Overbought", min=50, max=100)
#     oversold = input.int(30, "Oversold", min=0, max=50)
#
#     def calculate(self, df):
#         delta = close.diff()
#         gain = delta.where(delta > 0, 0).rolling(self.period).mean()
#         loss = (-delta.where(delta < 0, 0)).rolling(self.period).mean()
#         rs = gain / loss
#         rsi_value = 100 - (100 / (1 + rs))
#
#         plot(rsi_value, "RSI", color="#9C27B0")
#         hline(self.overbought, "Overbought", color="#EF5350", linestyle="dashed")
#         hline(self.oversold, "Oversold", color="#26A69A", linestyle="dashed")
#
#         define_tag("overbought", f"RSI > {self.overbought}", color="#DC2626")
#         define_tag("oversold", f"RSI < {self.oversold}", color="#16A34A")
#
#         return {
#             "overbought": rsi_value > self.overbought,
#             "oversold": rsi_value < self.oversold,
#         }
#
#
# --- Example: Bollinger Bands with fill ---
# from quant_charts import indicator, input, plot, fill, close
#
# @indicator("Bollinger Bands", overlay=True)
# class BollingerBands:
#     period = input.int(20, "Period")
#     std_dev = input.float(2.0, "Std Dev", min=0.5, max=5.0)
#     color = input.color("#2962FF", "Color")
#
#     def calculate(self, df):
#         middle = close.rolling(self.period).mean()
#         std = close.rolling(self.period).std()
#         upper = middle + (std * self.std_dev)
#         lower = middle - (std * self.std_dev)
#
#         plot(middle, "Middle", color=self.color)
#         plot(upper, "Upper", color=self.color, linewidth=1)
#         plot(lower, "Lower", color=self.color, linewidth=1)
#         fill("Upper", "Lower", color=self.color, opacity=10)
#
#
# --- Example: Two-line crossover (Fast/Slow MA) ---
# from quant_charts import indicator, input, plot, close
#
# @indicator("MA Crossover", overlay=True)
# class MACrossover:
#     fast = input.int(10, "Fast Period", min=1, max=100)
#     slow = input.int(20, "Slow Period", min=1, max=200)
#
#     def calculate(self, df):
#         fast_ma = close.rolling(self.fast).mean()
#         slow_ma = close.rolling(self.slow).mean()
#
#         plot(fast_ma, f"Fast({self.fast})", color="#26A69A")
#         plot(slow_ma, f"Slow({self.slow})", color="#EF5350")


# =============================================================================
# QUICK REFERENCE CHEAT SHEET
# =============================================================================
#
# PRICE DATA (all are pandas Series):
#   close      - Closing prices
#   open       - Opening prices
#   high       - Highest prices
#   low        - Lowest prices
#   volume     - Trading volume
#   hl2        - (High + Low) / 2
#   hlc3       - (High + Low + Close) / 3
#   ohlc4      - (Open + High + Low + Close) / 4
#
# INPUT TYPES:
#   input.int(default, "Label", min=X, max=Y, step=Z)
#   input.float(default, "Label", min=X, max=Y, step=Z)
#   input.bool(default, "Label")
#   input.color("#RRGGBB", "Label")
#   input.string("default", "Label", options=["A", "B", "C"])
#   input.source(Source.CLOSE, "Label")
#   input.timeframe("tick", "Label")
#
# PLOTTING:
#   plot(series, "Name", color="#HEX", linewidth=2)
#   hline(value, "Name", color="#HEX", linestyle="dashed")
#   fill("Series1 Name", "Series2 Name", color="#HEX", opacity=20)
#
# COMMON COLORS:
#   #2962FF - Blue (default)
#   #26A69A - Green (bullish)
#   #EF5350 - Red (bearish)
#   #FF9800 - Orange
#   #9C27B0 - Purple
#   #787B86 - Gray
#
# PANDAS OPERATIONS (use on close, open, high, low, volume):
#   .rolling(N).mean()  - Simple moving average over N bars
#   .ewm(span=N).mean() - Exponential moving average
#   .rolling(N).std()   - Standard deviation
#   .rolling(N).max()   - Highest value in N bars
#   .rolling(N).min()   - Lowest value in N bars
#   .diff()             - Change from previous bar
#   .pct_change()       - Percentage change
#   .shift(1)           - Previous bar's value
#   .abs()              - Absolute value
