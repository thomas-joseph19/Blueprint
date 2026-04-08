from src.swings import RollingSwingDetector, SwingRegistry, SwingHigh, SwingLow, SwingStatus
from src.core import Candle
from datetime import datetime, timedelta

def test_swing_detection_and_sweep():
    detector = RollingSwingDetector(confirmation_window=2)
    registry = SwingRegistry(memory_bars=10)
    
    # Create 6 candles to trigger a swing high at index 2 (confirmed at index 4)
    # Prices: [10, 11, 15, 11, 10, 12]
    prices = [10, 11, 15, 11, 10, 12]
    candles = []
    base_time = datetime(2024, 1, 1, 9, 30)
    
    for i, p in enumerate(prices):
        c = Candle(
            timestamp=base_time + timedelta(minutes=i),
            open=p, high=p, low=p, close=p, volume=100, symbol="NQ"
        )
        candles.append(c)
        
        # Detect
        swing = detector.detect(candles, i)
        if swing:
            print(f"Index {i}: Confirmed {type(swing).__name__} at price {swing.price} (formed at index {swing.index})")
            registry.add(swing)
            
        # Update registry violations
        registry.update(c, i)
        
    # At index 4, the swing high at index 2 (price 15) should be confirmed.
    # At index 5, nothing new. But we haven't swept 15 yet.
    
    found_high = next((s for s in registry.history if isinstance(s, SwingHigh)), None)
    assert found_high is not None, "Failed to detect Swing High"
    assert found_high.index == 2, f"Expected swing at index 2, got {found_high.index}"
    assert found_high.status == SwingStatus.ACTIVE, "Swing should be ACTIVE"
    
    # Now add a candle that sweeps 15
    sweep_candle = Candle(
        timestamp=base_time + timedelta(minutes=6),
        open=16, high=16, low=14, close=14, volume=100, symbol="NQ"
    )
    registry.update(sweep_candle, 6)
    
    assert found_high.status == SwingStatus.SWEPT, f"Swing should be SWEPT, got {found_high.status}"
    print("Phase 2 Verification: Swing Detection & Sweep Logic PASSED")

if __name__ == "__main__":
    test_swing_detection_and_sweep()
