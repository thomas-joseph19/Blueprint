WELCOME TO YOUR DATA FOLDER!

Quant Charts reads data from this folder for charting and backtesting!

Drag and drop data from this folder to your chart and analyzer tab to get started!

Visit Databento or (legally) ask a friend that (legally) is allowed to distribute Futures data (legally) and he might just give you data 
(if he can leagally do it)

https://databento.com/catalog/cme/GLBX.MDP3/futures/MNQ



SUPPORTED (chart) FORMATS

  .parquet    Recommended, fastest loading, smallest file size
  .csv        Supported, auto-converted to parquet on first load


SUPPORTED DATA TYPES

  TBBO
    Columns: timestamp, bidPrice, askPrice, bidSize, askSize
    Best for: precise backtesting with realistic bid/ask fills

  OHLC 
    Columns: timestamp, open, high, low, close, volume
    Best for: faster backtesting, traditional chart analysis


HOW TO IMPORT

  Click the data button in the toolbar (or drag files onto the app)
  Select your dbn.zst files from databento!! Everything should work fine. Custom CSV ones should (hopefully) work too.
  It'll auto-detect the format and create a meta-data cache so its quick.
  Your data appears in the chart's data dropdown (if it doesnt refresh maybe?)


why?

  Parquet files are SUPER fast and load 10-100x faster than CSV 
  TBBO data is just really good for general analysis as it enables tick-level charts and bid/ask fill sim
  Large datasets should work fine (please)
  Metadata is cached in .parquet.json sidecar files for instant reload. Makes it pretty fast loading


THANK YOU for using Quant Charts!!!! 
THERE WILL BE A TON OF UPDATES TO COME STAY TUNED GUYS!

█░░ █ █▀▄▀█ █▄▄ █▀█
█▄▄ █ █░▀░█ █▄█ █▄█


