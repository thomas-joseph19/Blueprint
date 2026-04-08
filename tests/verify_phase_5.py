from src.execution import Position, TradeSide, TradeStatus
from src.core import Candle
from datetime import datetime

def test_tp1_be_move():
    pos = Position(TradeSide.LONG, entry_price=15000, sl=14980, tp1=15020, tp2=15050, contracts=2)
    
    # Candle that hits TP1
    c1 = Candle(None, 15000, 15025, 14995, 15015, 0, "NQ")
    pos.update(c1)
    
    assert pos.status == TradeStatus.TP1_HIT, "Failed to hit TP1"
    assert pos.current_sl == 15000.25, f"Missing BE move: {pos.current_sl}"
    assert pos.units[0].status == "CLOSED", "Unit 1 should be closed"
    assert pos.units[1].status == "OPEN", "Unit 2 should be open"
    print("TP1 and BE Logic: PASSED")

def test_stop_collision():
    pos = Position(TradeSide.LONG, entry_price=15000, sl=14980, tp1=15020, tp2=15050, contracts=2)
    
    # Candle that hits BOTH SL and TP1 (Big range)
    # Price Order: Close should not matter; if Low < SL, it should trigger first in backtest
    c_coll = Candle(None, 15000, 15050, 14950, 15040, 0, "NQ")
    pos.update(c_coll)
    
    assert pos.status == TradeStatus.CLOSED, "Position should be closed"
    # Units should have exit price at 14980 (the stop)
    assert pos.units[0].exit_price == 14980, f"Error: Target hit before Stop in collision: {pos.units[0].exit_price}"
    print("Collision Priority (Stop > Target): PASSED")

if __name__ == "__main__":
    test_tp1_be_move()
    test_stop_collision()
