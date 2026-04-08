WELCOME TO YOUR NOTEBOOKS FOLDER!

This is your research lab! Write Python, analyze data, review backtests, make charts all interactive.

I really wanted a proper notebook environment built into the app so you dont have to context switch
between vsc and the trading platform. Hopefully this feels good to use! (I want the notebooks to be PERFECT so if there are any suggestions let me know)


SUPPORTED FORMATS
  .py       Python scripts opens in the built-in editor with a terminal
  .ipynb    Jupyter notebooks cell-based execution


HOW TO USE
  Right-click in the file explorer > New Notebook (or New File for .py)
  Write Python in code cells, explanations in markdown cells
  Ctrl+Enter runs current cell, Shift+Enter runs and advances
  Plots render inline, matplotlib works great
  Notebooks auto-save as you work (hopefully reliably lol)


loading backtest results

  After running a backtest you can pull results right into a notebook:

    from quant_charts import load_latest

    results = load_latest()
    print(results.stats)          # performance metrics
    print(results.trades)         # trade-by-trade DataFrame
    print(results.equity_curve)   # equity over time

  Full pandas DataFrames slice, filter, plot however you want!


MATH & LATEX SUPPORT

  Markdown cells support LaTeX math equations! Use this for documenting
  your research, strategy theory, or just showing off.

  Inline math:    $\alpha = 0.05$  or  $R = \frac{P}{L}$
  Block equations:

    $$
    \text{Sharpe} = \frac{E[R] - R_f}{\sigma_R}
    $$

    $$
    \text{Kelly} = \frac{p}{a} - \frac{q}{b}
    $$

    $$
    \sigma = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (x_i - \bar{x})^2}
    $$

  Works with Greek letters, fractions, summations, integrals, matrices..
  basically anything LaTeX can do. Really useful for documenting the math
  behind your strategies.


getting started

  Check out getting_started.ipynb!! It walks through every major feature
  with runnable code examples. Highly recommend running through it once.


Available .py lib:

  numpy, pandas, matplotlib, scipy, and obviously qc
  If you need something else pip install from the terminal should work!

Thank you :-)
