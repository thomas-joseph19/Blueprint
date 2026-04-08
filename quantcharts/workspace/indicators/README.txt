WELCOME TO YOUR INDICATORS FOLDER!

Every .py file here with an @indicator decorator shows up in the Indicator pill bar on the chart.
Toggle them on/off, adjust parameters in real time, and use tags to filter backtest trades!


HOW IT WORKS

  Create a .py file (or tweak the included ones!)
  Add @indicator overlay=True draws on the price chart, overlay=False gets its own pane below
  Define parameters with input.int(), input.float(), input.color(), etc
  Write your calculate() method
  Use plot() to draw lines, hline() for levels, fill() for shaded areas
  Save. Indicator appears instantly. (should be instant at least)


INCLUDED TEMPLATES

  atr.py                 ATR in ticks with high/medium/low volatility tags
  atr_deviation_bands.py ATR-based deviation bands (kinda like Keltner channels but better imo)
  macd.py                MACD with histogram and momentum direction tags

(just a side note, i've made some really cool strategies that use atr_band filtering so really cool stuff)

plotting

  plot(series, name, color, linewidth)         Draw a line
  hline(value, name, color, linestyle)         Horizontal level
  fill(name1, name2, color, opacity)           Shade between two plots
  plotshape(condition, name)                   Markers on chart


TAGS AND FILTERING! (this is the whole reason I made QC!)

  Define conditions like:

    define_tag("overbought", "RSI > 70", color="#DC2626")
    return { "overbought": rsi > 70 }

  Then in the backtester you can filter trades to only show entries where that tag was true.
  This is PREVENTIVE filtering trades that wouldnt have been taken get removed entirely,
  not just hidden. Way more accurate than post-hoc filtering. Spent a lot of time on this one.
  and wayy to many bugs so if it breaks please tell me.

Price Data you can use:

  close, open, high, low, volume    Standard OHLCV
  hl2, hlc3, ohlc4                  Composite prices
  delta, vwap                       Extended data (if you have it in your dataset, check by hovering over the parquet file)


Let me know if you have any suggestions

WHAT I SUGGEST you do, is make like 10 really random or common strategies, then add them to a backtest and see if the tags work at all.
