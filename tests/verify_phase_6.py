from src.analytics import AnalyticsEngine
from src.execution import Position, TradeSide, TradeStatus
from datetime import datetime

def test_metrics_calculation():
    # 2 Mock Trades: 1 Win ($1000), 1 Loss ($500)
    # Win: Entry 15000, TP1 15020 (1 contract), TP2 15050 (1 contract)
    # Total Points: 20 + 50 = 70 points * $20 = $1400 gross.
    # Commissions: 2 contracts * $5 = $10. Net $1390.
    
    # Loss: Entry 15000, SL 14980 (2 contracts)
    # Total Points: -20 * 2 = -40 points * $20 = -$800 gross.
    # Commissions: 2 contracts * $5 = $10. Net -$810.
    
    # Net PnL = 1390 - 810 = 580.
    # Win Rate = 50%.
    
    t1 = Position(TradeSide.LONG, 15000, 14980, 15020, 15050)
    for u in t1.units: 
        u.status = "CLOSED"
        u.exit_price = u.target_price
    
    t2 = Position(TradeSide.LONG, 15000, 14980, 15020, 15050)
    for u in t2.units: 
        u.status = "CLOSED"
        u.exit_price = 14980 # Full SL
        
    metrics = AnalyticsEngine.calculate_metrics([t1, t2])
    print(f"Metrics: {metrics}")
    
    assert metrics["Total PnL"] == 580.0, f"Incorrect Total PnL: {metrics['Total PnL']}"
    assert metrics["Win Rate"] == "50.00%", f"Incorrect Win Rate: {metrics['Win Rate']}"
    assert metrics["Num Trades"] == 2
    print("Phase 6 Analytics Verification: PASSED")

if __name__ == "__main__":
    test_metrics_calculation()
