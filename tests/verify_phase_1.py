import numpy as np
from src.core import IndicatorEngine
from src.data_loader import SynchronizedTape
import src.config as config

def test_atr_lookahead():
    # Mock data [Low, High, Close]
    highs = np.array([100, 110, 120, 130])
    lows = np.array([90, 100, 110, 120])
    closes = np.array([95, 105, 115, 125])
    
    # Calculate ATR (period 2)
    atr = IndicatorEngine.calculate_atr(highs, lows, closes, period=2)
    
    # The first result (at index 0) should be 0 due to shift and window
    # The second result (at index 1) should be 0 (shift of initial mean calculation)
    print(f"Shifted ATR series: {atr}")
    assert atr[0] == 0, "Lookahead Error: Index 0 must be 0"
    print("Zero-Bias Verification: PASSED")

def test_synchronized_tape():
    print("Testing Tape Synchronization for ES/NQ...")
    tape = SynchronizedTape("nq_1min_10y.parquet", "1Min_ES.parquet")
    it = iter(tape)
    nq1, es1 = next(it)
    nq2, es2 = next(it)
    
    print(f"Candle 1: NQ_{nq1.timestamp} | ES_{es1.timestamp}")
    print(f"Candle 2: NQ_{nq2.timestamp} | ES_{es2.timestamp}")
    
    assert nq1.timestamp == es1.timestamp, "Synchronization Error: Timestamp mismatch"
    assert nq2.timestamp == es2.timestamp, "Synchronization Error: Timestamp mismatch"
    print("Tape Synchronization: PASSED")

if __name__ == "__main__":
    test_atr_lookahead()
    test_synchronized_tape()
