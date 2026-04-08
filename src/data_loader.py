import polars as pl
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterator, Tuple, Optional
import os

@dataclass(frozen=True)
class Candle:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    symbol: str

class PolarsLoader:
    def __init__(self, nq_path: str, es_path: str):
        self.nq_path = nq_path
        self.es_path = es_path
        
    def scan_instrument(self, symbol: str, start_date: str = "2014-01-02") -> pl.LazyFrame:
        path = self.nq_path if symbol == "NQ" else self.es_path
        
        # Scan lazily to handle 10y+ data efficiently
        df = pl.scan_parquet(path)
        
        # Normalize ES Columns (Date -> timestamp, and case-insensitivity)
        if symbol == "ES":
            df = df.select([
                pl.col("Date").alias("timestamp"),
                pl.col("Open").alias("open"),
                pl.col("High").alias("high"),
                pl.col("Low").alias("low"),
                pl.col("Close").alias("close"),
                pl.col("Volume").alias("volume")
            ])
            
        # Filter by start date (D-04 Alignment)
        start_ts = datetime.strptime(start_date, "%Y-%m-%d")
        df = df.filter(pl.col("timestamp") >= start_ts)
        
        return df.sort("timestamp")

class SynchronizedTape:
    def __init__(self, nq_path: str, es_path: str, start_date: str = "2023-01-01", end_date: str = "2024-12-31"):
        loader = PolarsLoader(nq_path, es_path)
        
        # Determine the earliest date needed for indicators (e.g., ATR-14)
        # We start 14 days early to ensure indicators and PDH/PDL are primed (D-15)
        prime_date = (datetime.strptime(start_date, "%Y-%m-%d") - timedelta(days=14)).strftime("%Y-%m-%d")
        
        # Join NQ and ES on timestamp to ensure synchronized minutes
        nq_df = loader.scan_instrument("NQ", prime_date)
        es_df = loader.scan_instrument("ES", prime_date)
        
        # Final filtering window
        end_ts = datetime.strptime(end_date, "%Y-%m-%d")
        
        # Perform inner join with explicit precision casting (D-16)
        # Forces both to microseconds to ensure exact matches
        nq_df = nq_df.with_columns(pl.col("timestamp").cast(pl.Datetime("us")))
        es_df_sync = es_df.select([
            pl.col("timestamp").cast(pl.Datetime("us")),
            pl.col("open").alias("es_open"),
            pl.col("high").alias("es_high"),
            pl.col("low").alias("es_low"),
            pl.col("close").alias("es_close")
        ])

        self.unified_df = nq_df.join(
            es_df_sync,
            on="timestamp",
            how="inner"
        ).filter(pl.col("timestamp") <= end_ts).collect()
        
        print(f"Tape Initialized: {len(self.unified_df)} synchronized candles loaded.")
        if len(self.unified_df) == 0:
            print("WARNING: Zero candles loaded. Check if ES/NQ data files overlap in time.")
    
    def __iter__(self) -> Iterator[Tuple[Candle, Candle]]:
        for row in self.unified_df.iter_rows(named=True):
            nq_candle = Candle(
                timestamp=row["timestamp"],
                open=row["open"],
                high=row["high"],
                low=row["low"],
                close=row["close"],
                volume=row["volume"],
                symbol="NQ"
            )
            es_candle = Candle(
                timestamp=row["timestamp"],
                open=row["es_open"],
                high=row["es_high"],
                low=row["es_low"],
                close=row["es_close"],
                volume=0, # ES volume not used for logic yet
                symbol="ES"
            )
            yield nq_candle, es_candle

if __name__ == "__main__":
    # Quick verification
    tape = SynchronizedTape("nq_1min_10y.parquet", "1Min_ES.parquet")
    for i, (nq, es) in enumerate(tape):
        print(f"{nq.timestamp} | NQ: {nq.close} | ES: {es.close}")
        if i > 5: break
