from enum import Enum
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from src.core import Candle

class TradeSide(Enum):
    LONG = "LONG"
    SHORT = "SHORT"

class TradeStatus(Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    TP1_HIT = "TP1_HIT"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"

@dataclass
class TradeUnit:
    contracts: int
    target_price: float
    stop_price: float
    status: str = "OPEN" # 'OPEN', 'CLOSED'
    exit_price: Optional[float] = None
    exit_time: Optional[Optional[datetime]] = None

class Position:
    """Manages a multi-unit trade with TP1 and TP2 targets."""
    def __init__(self, side: TradeSide, entry_price: float, sl: float, tp1: float, tp2: float, contracts: int = 2):
        self.side = side
        self.entry_price = entry_price
        self.initial_sl = sl
        self.current_sl = sl
        self.tp1 = tp1
        self.tp2 = tp2
        self.contracts = contracts
        self.units = [
            TradeUnit(contracts // 2, tp1, sl),
            TradeUnit(contracts // 2, tp2, sl)
        ]
        self.status = TradeStatus.PENDING
        self.pnl = 0.0

    def update(self, candle: 'Candle') -> bool:
        """Update position state based on 1-min OHLCv."""
        if self.status == TradeStatus.CLOSED: return False
        
        # 1. Check STOP LOSS (Conservative: Hit before TP if both in same candle)
        if self.side == TradeSide.LONG:
            if candle.low < self.current_sl:
                self._close_all(self.current_sl, candle.timestamp, "STOP")
                return True
        else:
            if candle.high > self.current_sl:
                self._close_all(self.current_sl, candle.timestamp, "STOP")
                return True
                
        # 2. Check TARGETS (TP1/TP2)
        target_hit = False
        for unit in self.units:
            if unit.status == "OPEN":
                if self.side == TradeSide.LONG:
                    if candle.high > unit.target_price: # Touch is Fill (through + 1 tick roughly)
                        unit.status = "CLOSED"
                        unit.exit_price = unit.target_price
                        unit.exit_time = candle.timestamp
                        target_hit = True
                else:
                    if candle.low < unit.target_price:
                        unit.status = "CLOSED"
                        unit.exit_price = unit.target_price
                        unit.exit_time = candle.timestamp
                        target_hit = True
        
        # 3. Post-TP1 Logics (BE Move)
        if target_hit and all(u.status == "CLOSED" for u in self.units[:1]):
            if self.status != TradeStatus.TP1_HIT:
                self.status = TradeStatus.TP1_HIT
                # Move remaining units to Breakeven + 1 tick (D-22)
                self.current_sl = self.entry_price + (0.25 if self.side == TradeSide.LONG else -0.25)
        
        # 4. Final Close logic
        if all(u.status == "CLOSED" for u in self.units):
            self.status = TradeStatus.CLOSED
            return True
            
        return False

    def move_stop_to(self, new_sl: float):
        """Moves stop loss forward (Structural Trailing)."""
        if self.side == TradeSide.LONG:
            if new_sl > self.current_sl:
                self.current_sl = new_sl
        else:
            if new_sl < self.current_sl:
                self.current_sl = new_sl

    def _close_all(self, price: float, time: datetime, reason: str):
        for unit in self.units:
            if unit.status == "OPEN":
                unit.status = "CLOSED"
                unit.exit_price = price
                unit.exit_time = time
        self.status = TradeStatus.CLOSED
