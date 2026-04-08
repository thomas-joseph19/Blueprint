from src.liquidity import SessionTracker, LiquidityLevel, LevelType, SweepDetector
from src.core import Candle
from datetime import datetime
import pytz

def test_session_dst():
    # Jan 1st - Standard Time (EST)
    utc_jan = datetime(2024, 1, 1, 15, 0, tzinfo=pytz.UTC) # 10:00 AM EST
    assert SessionTracker.is_session(utc_jan, "SILVER_BULLET") == True
    
    # July 1st - Daylight Time (EDT)
    utc_july = datetime(2024, 7, 1, 14, 0, tzinfo=pytz.UTC) # 10:00 AM EDT
    assert SessionTracker.is_session(utc_july, "SILVER_BULLET") == True
    print("Session DST Tracking: PASSED")

def test_sweep_logic():
    pdh = LiquidityLevel(price=15000.0, type=LevelType.PDH, timestamp_formed=datetime.now())
    
    # Case A: Wick Sweep (High 15005, Close 14999)
    candle_a = Candle(
        timestamp=datetime.now(), open=14990, high=15005, low=14980, close=14999,
        volume=100, symbol="NQ"
    )
    sweeps = SweepDetector.detect([pdh], candle_a)
    assert len(sweeps) == 1, "Failed to detect wick sweep"
    assert sweeps[0][1] == 5.0, f"Incorrect magnitude: {sweeps[0][1]}"
    
    # Case B: Body Close Above (Should NOT be a sweep)
    candle_b = Candle(
        timestamp=datetime.now(), open=14990, high=15005, low=14980, close=15001,
        volume=100, symbol="NQ"
    )
    sweeps_b = SweepDetector.detect([pdh], candle_b)
    assert len(sweeps_b) == 0, "Body close should not be detected as a sweep"
    
    print("Sweep Extraction Logic: PASSED")

if __name__ == "__main__":
    test_session_dst()
    test_sweep_logic()
