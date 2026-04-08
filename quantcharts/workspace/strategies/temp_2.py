# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

import numpy as np
from quant_charts import (
    strategy, input, ta, cross_above, cross_below,
    plot, set_bar_color, define_tag, above, below,
    PlotType, Source, Timeframe, DataMode
)

@strategy(
    name="Template 2 (Advanced)",
    description="Full-featured template: EMA crossover + ATR filter + RSI confirmation",
    overlay=True,
    timeframe=Timeframe.M1,
    data_mode=DataMode.OHLC,
)
class Template2:
    # --- Moving Average Settings ---
    fast_period = input.int(9, "Fast EMA Period", min=2, max=50)
    slow_period = input.int(21, "Slow EMA Period", min=5, max=200)
    source = input.source(Source.CLOSE, "Price Source")

    # --- RSI Filter ---
    use_rsi_filter = input.bool(True, "Enable RSI Filter")
    rsi_period = input.int(14, "RSI Period", min=2, max=50)
    rsi_ob = input.int(70, "RSI Overbought", min=50, max=95)
    rsi_os = input.int(30, "RSI Oversold", min=5, max=50)

    # --- Volatility Filter ---
    use_atr_filter = input.bool(True, "Enable ATR Filter")
    atr_period = input.int(14, "ATR Period", min=2, max=50)

    # --- Visual Settings ---
    fast_color = input.color("#7AA2F7", "Fast MA Color")
    slow_color = input.color("#FF9E64", "Slow MA Color")

    def calculate(self, df):
        src = np.array(df[self.source])
        high = np.array(df['high'])
        low = np.array(df['low'])
        close = np.array(df['close'])

        # core moving averages
        fast_ma = ta.ema(src, self.fast_period)
        slow_ma = ta.ema(src, self.slow_period)

        # base crossover signals
        cross_up = cross_above(fast_ma, slow_ma)
        cross_dn = cross_below(fast_ma, slow_ma)

        entry_long = cross_up
        entry_short = cross_dn

        # RSI filter: only enter longs when RSI is not overbought, shorts when not oversold
        if self.use_rsi_filter:
            rsi = ta.rsi(close, self.rsi_period)
            entry_long = entry_long & below(rsi, self.rsi_ob)
            entry_short = entry_short & above(rsi, self.rsi_os)

        # ATR filter: only trade when volatility is above its own average
        if self.use_atr_filter:
            atr = ta.atr(high, low, close, self.atr_period)
            avg_atr = ta.sma(atr, self.atr_period * 2)
            high_vol = atr > avg_atr
            entry_long = entry_long & high_vol
            entry_short = entry_short & high_vol

        # --- Plotting ---
        plot(fast_ma, f"EMA({self.fast_period})", color=self.fast_color, linewidth=2)
        plot(slow_ma, f"EMA({self.slow_period})", color=self.slow_color, linewidth=2)

        # color bars by trend direction
        bullish = fast_ma > slow_ma
        bearish = fast_ma < slow_ma
        set_bar_color(bullish, "#22c55e")
        set_bar_color(bearish, "#ef4444")

        # --- Tags for backtest filtering ---
        define_tag("bullish_trend", "Fast MA above Slow MA", color="#22C55E")
        define_tag("bearish_trend", "Fast MA below Slow MA", color="#EF4444")

        return {
            'entry_long': entry_long,
            'exit_long': cross_dn,
            'entry_short': entry_short,
            'exit_short': cross_up,
            'bullish_trend': bullish,
            'bearish_trend': bearish,
        }
