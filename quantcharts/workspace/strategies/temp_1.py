# DISCLAIMER: This software is for educational and informational purposes only and does not constitute
# financial advice, investment advice, or trading advice. Past performance is not indicative of future
# results. Trading futures and other financial instruments involves substantial risk of loss. You are
# solely responsible for your own trading decisions. Quant Charts LLC assumes no liability for any
# losses incurred. All rights reserved. (c) Quant Charts LLC

from quant_charts import strategy, input, ta, cross_above, cross_below, Timeframe


@strategy(name="Template 1", overlay=True, timeframe=Timeframe.M1)
class Template1:
    fast_period = input.int(9, "Fast EMA", min=2, max=50)
    slow_period = input.int(21, "Slow EMA", min=5, max=100)

    def calculate(self, df):
        fast = ta.ema(df['close'], self.fast_period)
        slow = ta.ema(df['close'], self.slow_period)

        return {
            'entry_long': cross_above(fast, slow),
            'exit_long': cross_below(fast, slow),
            'entry_short': cross_below(fast, slow),
            'exit_short': cross_above(fast, slow),
        }
