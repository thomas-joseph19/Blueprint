# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

from quant_charts import (
    indicator, input, plot, fill, close, high, low,
    ta, above, below, between, define_tag, DataMode
)

@indicator("ATR Deviation Bands", overlay=True, data_mode=DataMode.OHLC)
class ATRDeviationBands:
    ma_period = input.int(20, "MA Period", min=1, max=500)
    ma_type = input.string("SMA", "MA Type", options=["SMA", "EMA", "WMA"])
    atr_period = input.int(14, "ATR Period", min=1, max=100)
    mult_1 = input.float(1.0, "Deviation 1 Multiplier", min=0.1, max=10.0, step=0.1)
    mult_2 = input.float(2.0, "Deviation 2 Multiplier", min=0.1, max=10.0, step=0.1)
    mult_3 = input.float(3.0, "Deviation 3 Multiplier", min=0.1, max=10.0, step=0.1)

    ma_color = input.color("#2962FF", "MA Color")
    band_1_color = input.color("#26A69A", "Band 1 Color")
    band_2_color = input.color("#FFA726", "Band 2 Color")
    band_3_color = input.color("#EF5350", "Band 3 Color")

    def calculate(self, df):
        if self.ma_type == "SMA":
            ma = ta.sma(close, self.ma_period)
        elif self.ma_type == "EMA":
            ma = ta.ema(close, self.ma_period)
        else:
            ma = ta.wma(close, self.ma_period)

        atr = ta.atr(high, low, close, self.atr_period)

        upper_1 = ma + (atr * self.mult_1)
        upper_2 = ma + (atr * self.mult_2)
        upper_3 = ma + (atr * self.mult_3)

        lower_1 = ma - (atr * self.mult_1)
        lower_2 = ma - (atr * self.mult_2)
        lower_3 = ma - (atr * self.mult_3)

        plot(ma, "MA", color=self.ma_color, linewidth=2)

        plot(upper_1, "Upper 1", color=self.band_1_color, linewidth=1)
        plot(upper_2, "Upper 2", color=self.band_2_color, linewidth=1)
        plot(upper_3, "Upper 3", color=self.band_3_color, linewidth=1)

        plot(lower_1, "Lower 1", color=self.band_1_color, linewidth=1)
        plot(lower_2, "Lower 2", color=self.band_2_color, linewidth=1)
        plot(lower_3, "Lower 3", color=self.band_3_color, linewidth=1)

        fill("Upper 1", "MA", color=self.band_1_color, opacity=5)
        fill("Upper 2", "Upper 1", color=self.band_2_color, opacity=5)
        fill("Upper 3", "Upper 2", color=self.band_3_color, opacity=5)
        fill("MA", "Lower 1", color=self.band_1_color, opacity=5)
        fill("Lower 1", "Lower 2", color=self.band_2_color, opacity=5)
        fill("Lower 2", "Lower 3", color=self.band_3_color, opacity=5)

        define_tag("extreme_high", f"Price > +{self.mult_3} ATR", color="#DC2626")
        define_tag("high_zone", f"Price between +{self.mult_2} and +{self.mult_3} ATR", color="#F97316")
        define_tag("above_normal", f"Price between +{self.mult_1} and +{self.mult_2} ATR", color="#FBBF24")
        define_tag("normal_zone", f"Price within +/-{self.mult_1} ATR of MA", color="#22C55E")
        define_tag("below_normal", f"Price between -{self.mult_1} and -{self.mult_2} ATR", color="#3B82F6")
        define_tag("low_zone", f"Price between -{self.mult_2} and -{self.mult_3} ATR", color="#8B5CF6")
        define_tag("extreme_low", f"Price < -{self.mult_3} ATR", color="#EC4899")
        define_tag("above_ma", "Price above MA", color="#16A34A")
        define_tag("below_ma", "Price below MA", color="#DC2626")

        return {
            "extreme_high": above(close, upper_3),
            "high_zone": between(close, upper_2, upper_3),
            "above_normal": between(close, upper_1, upper_2),
            "normal_zone": between(close, lower_1, upper_1),
            "below_normal": between(close, lower_2, lower_1),
            "low_zone": between(close, lower_3, lower_2),
            "extreme_low": below(close, lower_3),
            "above_ma": above(close, ma),
            "below_ma": below(close, ma),
        }
