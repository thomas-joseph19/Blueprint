WELCOME TO YOUR STRATEGIES FOLDER!

Every .py file here with a @strategy decorator automatically shows up in the Strategy dropdown on the chart.
No config files, no registration, no nonsense. Just save your file and its live.


THE CUSTOM CODE I TRIED MY BEST TO MAKE IT AS SIMPLE AND TRUE TO .PY AS POSSIBLE!

**I HIGHLY HIGHLY SUGGEST USING THE AI IN THE SYSTEM, THE GEMINI IS FREE!**

HOW IT WORKS

  Create a .py file (or use temp_1.py / temp_2.py as a starting point)
  Slap the @strategy decorator on your class
  Define parameters with input.int(), input.float(), etc. They become real sliders in the UI!
  Write your calculate() method, it gets a DataFrame, you return signals
  Save and validate (validating will do a dry run to test if there are any errors!)


SIGNAL FORMAT

  Your calculate() returns a dict with boolean arrays:

    return {
        'entry_long':  ...,
        'exit_long':   ...,
        'entry_short': ...,
        'exit_short':  ...,
    }


What YOU have access to:

  Imports:    strategy, input, ta, cross_above, cross_below, Timeframe
  Data:       df['close'], df['open'], df['high'], df['low'], df['volume']
  Indicators: ta.ema(), ta.sma(), ta.rsi(), ta.atr(), ta.macd(), ta.stoch()
  Plotting:   plot(), hline(), set_bar_color(), wick_color()
  Filtering:  define_tag(), filter backtest trades by conditions (preventive!!)


tips

  temp_1.py is the bare minimum, start here if youre new
  temp_2.py shows EVERYTHING (plotting, tags, bar coloring, RSI + ATR filters, source selection)
  Use Timeframe.M1 for 1-minute bars, Timeframe.TICK for raw tick data
  The backtester runs your strategy through a Rust engine so its actually fast
  Parameters become real sliders/inputs in the settings panel which is pretty cool honestly


THANK YOU for using Quant Charts!!!!
THERE WILL BE A TON OF UPDATES TO COME STAY TUNED GUYS!

█▀█ █░█ ▄▀█ █▄░█ ▀█▀   █▀▀ █░█ ▄▀█ █▀█ ▀█▀ █▀
▀▀█ █▄█ █▀█ █░▀█ ░█░   █▄▄ █▀█ █▀█ █▀▄ ░█░ ▄█
