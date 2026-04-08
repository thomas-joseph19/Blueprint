from src.core import IndicatorEngine, Candle
from src.signals import SMTDetector, OTECalculator
from datetime import datetime

def test_bpr_detection():
    # Gap 1: 15110 to 15120
    # Gap 2: 15115 to 15125
    # BPR: 15115 to 15120
    is_bpr, bpr_range = IndicatorEngine.detect_bpr((15110, 15120), (15115, 15125))
    assert is_bpr == True, "Failed to detect overlapping BPR"
    assert bpr_range == (15115, 15120), f"Incorrect BPR range: {bpr_range}"
    print("BPR Intersection Logic: PASSED")

def test_smt_divergence():
    # Bearish SMT
    nq_p = Candle(None, 0, 15000, 0, 0, 0, "NQ")
    nq_c = Candle(None, 0, 15005, 0, 0, 0, "NQ") # HH
    
    es_p = Candle(None, 0, 4500, 0, 0, 0, "ES")
    es_c = Candle(None, 0, 4499, 0, 0, 0, "ES") # LH (Divergence!)
    
    assert SMTDetector.detect(nq_c, es_c, nq_p, es_p) == True, "Failed to detect bearish SMT"
    print("SMT Divergence: PASSED")

def test_ote_anchoring():
    # Long Setup: Low 15000, High 15100, Diff 100
    levels = OTECalculator.get_levels(15000, 15100, "LONG")
    assert levels["entry"] == 15070.5, f"Incorrect OTE entry: {levels['entry']}"
    assert levels["ote_low"] == 15062.0
    print("OTE Retracement Anchoring: PASSED")

if __name__ == "__main__":
    test_bpr_detection()
    test_smt_divergence()
    test_ote_anchoring()
