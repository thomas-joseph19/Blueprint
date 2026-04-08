# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

import numpy as np
from quant_charts import (
    indicator, input, plot, hline, close,
    ta, above, below, define_tag, DataMode, PlotType
)

@indicator("MACD", overlay=False, data_mode=DataMode.OHLC)
class MACD:
    fast = input.int(12, "Fast Period", min=2, max=50)
    slow = input.int(26, "Slow Period", min=5, max=100)
    signal_period = input.int(9, "Signal Period", min=2, max=50)
    macd_color = input.color("#7AA2F7", "MACD Color")
    signal_color = input.color("#F7768E", "Signal Color")
    hist_up_color = input.color("#26A69A", "Histogram Up Color")
    hist_dn_color = input.color("#EF5350", "Histogram Down Color")

    def calculate(self, df):
        macd_line, signal_line, histogram = ta.macd(close, self.fast, self.slow, self.signal_period)

        hist_vals = np.asarray(histogram if isinstance(histogram, np.ndarray) else histogram, dtype=np.float64)
        hist_pos = np.where(hist_vals >= 0, hist_vals, 0)
        hist_neg = np.where(hist_vals < 0, hist_vals, 0)

        plot(macd_line, "MACD", color=self.macd_color, linewidth=2)
        plot(signal_line, "Signal", color=self.signal_color, linewidth=1)
        plot(hist_pos, "Hist+", color=self.hist_up_color, plot_type=PlotType.HISTOGRAM)
        plot(hist_neg, "Hist-", color=self.hist_dn_color, plot_type=PlotType.HISTOGRAM)
        hline(0, "Zero", color="#63636e", linestyle="dashed")

        hist_prev = np.empty_like(hist_vals)
        hist_prev[0] = np.nan
        hist_prev[1:] = hist_vals[:-1]

        define_tag("macd_positive", "MACD above zero (bullish)", color="#22C55E")
        define_tag("macd_negative", "MACD below zero (bearish)", color="#EF4444")
        define_tag("macd_above_signal", "MACD above signal line", color="#73DACA")
        define_tag("macd_below_signal", "MACD below signal line", color="#F7768E")
        define_tag("momentum_increasing", "Histogram expanding", color="#16A34A")
        define_tag("momentum_decreasing", "Histogram contracting", color="#DC2626")

        return {
            "macd_positive": above(macd_line, 0),
            "macd_negative": below(macd_line, 0),
            "macd_above_signal": above(macd_line, signal_line),
            "macd_below_signal": below(macd_line, signal_line),
            "momentum_increasing": hist_vals > hist_prev,
            "momentum_decreasing": hist_vals < hist_prev,
        }
