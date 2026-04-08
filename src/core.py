from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from datetime import datetime
import numpy as np

@dataclass(frozen=True)
class Candle:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    symbol: str

class IndicatorEngine:
    """Pure-math indicator engine with Zero-Bias (Shifted Vector Pattern)."""
    
    @staticmethod
    def calculate_atr(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
        """
        Standard Wilder's ATR using True Range and Wilder's Smoothing.
        Includes D-05 Zero-Bias: returns shifted [t-1] values for t entry.
        """
        # Calculate True Range (TR)
        tr1 = highs[1:] - lows[1:]
        tr2 = np.abs(highs[1:] - closes[:-1])
        tr3 = np.abs(lows[1:] - closes[:-1])
        
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        # Prepend initial TR as just High-Low for indexing alignment
        tr = np.concatenate([[highs[0] - lows[0]], tr])
        
        # Wilder's Smoothing
        atr = np.zeros_like(tr)
        atr[period-1] = np.mean(tr[:period])
        
        for i in range(period, len(tr)):
            atr[i] = (atr[i-1] * (period - 1) + tr[i]) / period
            
        # D-05: SHIFTED VECTOR PATTERN
        # Non-circular shift: Index[i] is knowledge available AT THE OPEN of Candle[i].
        # Price at i is unknown at t=i open.
        shifted = np.zeros_like(atr)
        shifted[1:] = atr[:-1]
        return shifted

    @staticmethod
    def detect_gap(c1: Candle, c2: Candle, c3: Candle) -> Tuple[bool, str, Optional[Tuple[float, float]]]:
        """
        Identifies a Fair Value Gap (FVG) between Candle 1 and Candle 3.
        Returns: (is_gap, gap_type, gap_range)
        """
        # Bullish FVG: Low of candle 3 > High of candle 1
        if c3.low > c1.high:
            return True, "BULLISH", (c1.high, c3.low)
        
        # Bearish FVG: High of candle 3 < Low of candle 1
        if c3.high < c1.low:
            return True, "BEARISH", (c3.high, c1.low)
            
        return False, "NONE", None

    @staticmethod
    def detect_bpr(fvg1_range: Tuple[float, float], fvg2_range: Tuple[float, float]) -> Tuple[bool, Optional[Tuple[float, float]]]:
        low = max(fvg1_range[0], fvg2_range[0])
        high = min(fvg1_range[1], fvg2_range[1])
        if low < high:
            return True, (low, high)
        return False, None

    @staticmethod
    def is_inverted(fvg_range: Tuple[float, float], candle: 'Candle', fvg_type: str) -> bool:
        low, high = fvg_range
        if fvg_type == 'BEARISH' and candle.close > high:
            return True
        if fvg_type == 'BULLISH' and candle.close < low:
            return True
        return False
