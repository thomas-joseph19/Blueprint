from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Tuple, TYPE_CHECKING
import pytz

if TYPE_CHECKING:
    from src.core import Candle

class LevelType(Enum):
    PDH = "PDH"  # Previous Day High
    PDL = "PDL"  # Previous Day Low
    ONH = "ONH"  # Overnight High
    ONL = "ONL"  # Overnight Low
    ASIA_H = "ASIA_HIGH"
    ASIA_L = "ASIA_LOW"
    EQH = "EQH"  # Equal Highs
    EQL = "EQL"  # Equal Lows

@dataclass
class LiquidityLevel:
    price: float
    type: LevelType
    timestamp_formed: datetime
    active: bool = True
    
class SessionTracker:
    """Institutional-grade session boundary detector (CME/ICT)."""
    TZ = pytz.timezone("America/New_York")
    
    @staticmethod
    def get_et(utc_dt: datetime) -> datetime:
        # Convert UTC to US/Eastern with DST awareness
        return utc_dt.replace(tzinfo=pytz.UTC).astimezone(SessionTracker.TZ)
        
    @staticmethod
    def is_session(utc_dt: datetime, session_name: str) -> bool:
        et = SessionTracker.get_et(utc_dt)
        h, m = et.hour, et.minute
        
        if session_name == "ASIA":
            # 18:00 (T-1) to 02:00
            return h >= 18 or h < 2
        elif session_name == "LONDON":
            # 02:00 to 08:00
            return 2 <= h < 8
        elif session_name == "NY_MORNING":
            # 08:30 to 12:00
            return (h == 8 and m >= 30) or (9 <= h < 12)
        elif session_name == "SILVER_BULLET":
            # 10:00 to 11:00
            return 10 <= h < 11
        return False

class LiquidityRegistry:
    """Tracks active institutional and session liquidity levels."""
    def __init__(self, eq_threshold: float = 0.50):
        self.eq_threshold = eq_threshold
        self.levels: List[LiquidityLevel] = []
        
    def add(self, level: LiquidityLevel):
        self.levels.append(level)
        
    def check_eq(self, price: float, level_type: LevelType) -> bool:
        """Identify if a new pivot is 'Equal' to an existing level within threshold."""
        for lvl in self.levels:
            if lvl.active and abs(lvl.price - price) <= self.eq_threshold:
                return True
        return False
        
    def update_v1(self, current_candle: 'Candle'):
        """Consumed/Broken logic (D-20)."""
        for lvl in self.levels[:]:
            if lvl.active:
                # Body Close Beyond = Broken
                if lvl.type in [LevelType.PDH, LevelType.ONH, LevelType.ASIA_H, LevelType.EQH]:
                    if current_candle.close > lvl.price:
                        lvl.active = False
                else: 
                    if current_candle.close < lvl.price:
                        lvl.active = False

class SweepDetector:
    """
    Identifies institutional manipulation (Sweeps).
    Wick-Through-Body-Reject: Candle High/Low > level, but Close <= level.
    """
    @staticmethod
    def detect(levels: List[LiquidityLevel], current_candle: 'Candle') -> List[Tuple[LiquidityLevel, float]]:
        sweeps: List[Tuple[LiquidityLevel, float]] = []
        for lvl in levels:
            if not lvl.active: continue
            
            # Bearish Sweep: price pokes through high but closes back inside.
            if lvl.type in [LevelType.PDH, LevelType.ONH, LevelType.ASIA_H, LevelType.EQH]:
                if current_candle.high > lvl.price and current_candle.close <= lvl.price:
                    # Sweep magnitude: how deep was the poke?
                    magnitude = current_candle.high - lvl.price
                    sweeps.append((lvl, magnitude))
            
            # Bullish Sweep: price pokes through low but closes back inside.
            else:
                if current_candle.low < lvl.price and current_candle.close >= lvl.price:
                    magnitude = lvl.price - current_candle.low
                    sweeps.append((lvl, magnitude))
        return sweeps
