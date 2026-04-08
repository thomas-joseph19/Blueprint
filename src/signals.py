from typing import List, Optional, Tuple, Dict
from dataclasses import dataclass
from datetime import datetime
import numpy as np
from src.core import Candle, IndicatorEngine

@dataclass
class Setup:
    timestamp: datetime
    type: str # 'LONG' or 'SHORT'
    sweep_extreme: float
    anchor_high_low: Tuple[float, float]
    confluences: List[str]
    score: float = 0.0

class SMTDetector:
    """Detects NQ/ES divergence at key levels."""
    @staticmethod
    def detect(nq_candle: Candle, es_candle: Candle, prev_nq: Candle, prev_es: Candle) -> bool:
        # Bearish SMT: NQ makes HH, ES makes LH
        nq_hh = nq_candle.high > prev_nq.high
        es_lh = es_candle.high < prev_es.high
        if nq_hh and es_lh: return True
        
        # Bullish SMT: NQ makes LL, ES makes HL
        nq_ll = nq_candle.low < prev_nq.low
        es_hl = es_candle.low > prev_es.low
        if nq_ll and es_hl: return True
        
        return False

class ConfluenceEngine:
    """Calculates setup probability based on Dimension 4 scoring matrix."""
    
    @staticmethod
    def score_setup(setup: Setup, smt_present: bool, htf_bias: str) -> float:
        score = 0.0
        
        # 1. SMT (+2.0)
        if smt_present: score += 2.0
        
        # 2. HTF Alignment (+1.0)
        if setup.type == htf_bias: score += 1.0
        
        # 3. Sweep Magnitude & Type (+1.5 for institutional)
        # Placeholder for simplified M1 scoring
        score += 1.5 
        
        return score

class OTECalculator:
    """Optimal Trade Entry (0.62 - 0.79 Fib)."""
    @staticmethod
    def get_levels(low: float, high: float, setup_type: str) -> Dict[str, float]:
        diff = high - low
        if setup_type == "LONG":
            return {
                "entry": low + diff * 0.705, # Midpoint of OTE
                "ote_low": low + diff * 0.62,
                "ote_high": low + diff * 0.79,
                "sl": low - (diff * 0.05) # 5% buffer below sweep
            }
        else:
            return {
                "entry": high - diff * 0.705,
                "ote_low": high - diff * 0.79,
                "ote_high": high - diff * 0.62,
                "sl": high + (diff * 0.05)
            }
