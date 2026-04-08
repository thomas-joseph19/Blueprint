from dataclasses import dataclass
from enum import Enum
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
import numpy as np
import pandas as pd
import os

if TYPE_CHECKING:
    from src.core import Candle

class SwingStatus(Enum):
    ACTIVE = "ACTIVE"
    SWEPT = "SWEPT"    # Wick violation
    BROKEN = "BROKEN"  # Body close violation
    PRUNED = "PRUNED"  # Older than 500 bars

@dataclass
class Swing:
    price: float
    timestamp: datetime
    index: int
    confirmed_at: datetime
    status: SwingStatus = SwingStatus.ACTIVE
    
    def is_high(self) -> bool:
        raise NotImplementedError

@dataclass
class SwingHigh(Swing):
    def is_high(self) -> bool: return True

@dataclass
class SwingLow(Swing):
    def is_high(self) -> bool: return False

class RollingSwingDetector:
    """
    Zero-bias swing detector using a 5-candle window (N=2 confirmation).
    A swing at index i-2 is confirmed at index i close.
    """
    def __init__(self, confirmation_window: int = 2):
        self.window = confirmation_window
        self.total_size = confirmation_window * 2 + 1
        
    def detect(self, candles: List['Candle'], current_idx: int) -> Optional[Swing]:
        """
        Check if candle at current_idx - window is a confirmed swing.
        Requires total_size candles for confirmation.
        """
        if current_idx < self.total_size - 1:
            return None
            
        # Get the 5-candle window [i-4, i-3, i-2, i-1, i]
        window_candles = candles[current_idx - (self.total_size - 1) : current_idx + 1]
        target = window_candles[self.window]
        
        # 1. Check for Swing High
        if all(target.high > c.high for c in window_candles if c != target):
            return SwingHigh(
                price=target.high,
                timestamp=target.timestamp,
                index=current_idx - self.window,
                confirmed_at=candles[current_idx].timestamp
            )
            
        if all(target.low < c.low for c in window_candles if c != target):
            return SwingLow(
                price=target.low,
                timestamp=target.timestamp,
                index=current_idx - self.window,
                confirmed_at=candles[current_idx].timestamp
            )
            
        return None

class SwingRegistry:
    """
    Maintains a 500-bar memory of active structural levels.
    Identifies Sweeps (wick) vs Breaks (body).
    """
    def __init__(self, memory_bars: int = 500):
        self.memory_bars = memory_bars
        self.active_highs: List[SwingHigh] = []
        self.active_lows: List[SwingLow] = []
        self.history: List[Swing] = [] 
        
    def add(self, swing: Swing):
        if isinstance(swing, SwingHigh):
            self.active_highs.append(swing)
        else:
            self.active_lows.append(swing)
        self.history.append(swing)
        
    def update(self, current_candle: 'Candle', current_idx: int):
        # 1. Pruning (D-13)
        self.active_highs = [s for s in self.active_highs if current_idx - s.index <= self.memory_bars]
        self.active_lows = [s for s in self.active_lows if current_idx - s.index <= self.memory_bars]
        
        # 2. Violation Check (Highs)
        for s in self.active_highs[:]:
            if current_candle.high > s.price:
                if current_candle.close < s.price:
                    s.status = SwingStatus.SWEPT
                else:
                    s.status = SwingStatus.BROKEN
                self.active_highs.remove(s)
                
        # 3. Violation Check (Lows)
        for s in self.active_lows[:]:
            if current_candle.low < s.price:
                if current_candle.close > s.price:
                    s.status = SwingStatus.SWEPT
                else:
                    s.status = SwingStatus.BROKEN
                self.active_lows.remove(s)

    def save(self, run_id: str, output_dir: str = "output"):
        if not os.path.exists(output_dir): os.makedirs(output_dir)
        df = pd.DataFrame([
            {
                "timestamp": s.timestamp,
                "price": s.price,
                "index": s.index,
                "type": "HIGH" if isinstance(s, SwingHigh) else "LOW",
                "status": s.status.value,
                "confirmed_at": s.confirmed_at
            } for s in self.history
        ])
        df.to_parquet(f"{output_dir}/swings_{run_id}.parquet")
