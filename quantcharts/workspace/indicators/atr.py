# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

from quant_charts import indicator, input, plot, define_tag, ta, high, low, close

@indicator("ATR (Ticks)", overlay=False)
class ATRTicks:
    period = input.int(14, "Period", min=2, max=100)
    tick_size = input.float(0.25, "Tick Size (points)", min=0.01, max=1.0, step=0.01)
    high_atr_threshold = input.int(60, "High ATR Threshold (Ticks)", min=1, max=500)
    low_atr_threshold = input.int(30, "Low ATR Threshold (Ticks)", min=1, max=500)

    def calculate(self, df):
        atr_points = ta.atr(high, low, close, self.period)
        atr_ticks = atr_points / self.tick_size

        plot(atr_ticks, "ATR (Ticks)", color="#EF5350")

        define_tag("high_atr", f"ATR >= {self.high_atr_threshold} Ticks", color="#EF5350")
        define_tag("low_atr", f"ATR <= {self.low_atr_threshold} Ticks", color="#26A69A")
        define_tag("medium_atr", f"{self.low_atr_threshold} < ATR < {self.high_atr_threshold} Ticks", color="#FFA726")

        return {
            "high_atr": atr_ticks >= self.high_atr_threshold,
            "low_atr": atr_ticks <= self.low_atr_threshold,
            "medium_atr": (atr_ticks > self.low_atr_threshold) & (atr_ticks < self.high_atr_threshold),
        }
