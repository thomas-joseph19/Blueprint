import polars as pl
import numpy as np
import hashlib
import json
import os
import argparse
from datetime import datetime
from typing import List, Dict, Any, Optional
from tqdm import tqdm
from src.config import NQ_CONFIG, ES_CONFIG
from src.data_loader import SynchronizedTape
from src.core import Candle, IndicatorEngine
from src.swings import RollingSwingDetector, SwingRegistry
from src.liquidity import SessionTracker, LiquidityRegistry, SweepDetector, LevelType, LiquidityLevel
from src.signals import SMTDetector, OTECalculator, Setup, ConfluenceEngine
from src.execution import Position, TradeSide
from src.analytics import AnalyticsEngine
from src.visualization import TradeVisualizer

class BacktestEngine:
    """The Golden Model: Unified Mechanical Orchestrator."""
    def __init__(self, nq_path: str, es_path: str, start_date: str = "2023-01-01", end_date: str = "2024-12-31"):
        self.tape = SynchronizedTape(nq_path, es_path, start_date, end_date)
        self.swing_detector = RollingSwingDetector()
        self.swing_registry = SwingRegistry()
        self.liq_registry = LiquidityRegistry()
        self.trades = []
        self.active_position = None
        
    def run(self, max_trades: int = 1000, output_dir: Optional[str] = None):
        if output_dir:
            trades_file = os.path.join(output_dir, "trades.jsonl")
            print(f"Incremental logging enabled -> {trades_file}")
        else:
            trades_file = None
        
        candles_buffer = []
        prev_nq, prev_es = None, None
        
        # Wrap the iterator in tqdm for progress tracking
        for nq, es in tqdm(self.tape, desc="Backtesting", total=len(self.tape.unified_df)):
            i = len(candles_buffer)
            candles_buffer.append(nq)
            
            # 1. Update Market Structure
            swing = self.swing_detector.detect(candles_buffer, i)
            if swing:
                self.swing_registry.add(swing)
                # Register Level
                self.liq_registry.add(LiquidityLevel(
                    swing.price, LevelType.EQH if swing.is_high() else LevelType.EQL, swing.timestamp
                ))
            
            # 2. Sweep Detection
            if self.active_position is None:
                sweeps = SweepDetector.detect(self.liq_registry.levels, nq)
                if sweeps:
                    # Check SMT
                    smt = False
                    if prev_nq:
                        smt = SMTDetector.detect(nq, es, prev_nq, prev_es)
                    
                    if smt:
                        # Log setup discovery
                        print(f"[{nq.timestamp}] SIGNAL: Sweep + SMT detected at {nq.close}")
                        # Log levels
                        # Setup is simple M1: entry @ nq.close, sl @ low, tp1/tp2 @ 2:1 and 4:1
                        sl = nq.low - 5.0 # Simple buffer
                        tp1 = nq.close + (nq.close - sl) * 2.0
                        tp2 = nq.close + (nq.close - sl) * 4.0
                        
                        self.active_position = Position(TradeSide.LONG, nq.close, sl, tp1, tp2)
                        print(f"[{nq.timestamp}] OPEN Position: {self.active_position.side.value} @ {nq.close}")
            
            # 3. Position Management
            if self.active_position:
                if self.active_position.update(nq):
                    self.trades.append(self.active_position)
                    
                    # Incremental Persistence (D-30)
                    if trades_file:
                        with open(trades_file, "a") as f:
                            trade_data = {
                                "id": len(self.trades),
                                "entry": self.active_position.entry_price,
                                "side": self.active_position.side.value,
                                "status": self.active_position.status.value,
                                "exit": self.active_position.units[0].exit_price if self.active_position.units else None
                            }
                            f.write(json.dumps(trade_data) + "\n")
                    
                    self.active_position = None
                    if len(self.trades) >= max_trades: break
                    
            prev_nq, prev_es = nq, es
            
        return self.trades

    def generate_fingerprint(self):
        """Deterministically hash the result for reproducibility."""
        data = sorted([t.entry_price for t in self.trades])
        s = json.dumps(data)
        return hashlib.sha256(s.encode()).hexdigest()

if __name__ == "__main__":
    # 0. Parse Arguments
    parser = argparse.ArgumentParser(description="The Golden Model Backtest Engine")
    parser.add_argument("--start", type=str, default="2023-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default="2024-12-31", help="End date (YYYY-MM-DD)")
    args = parser.parse_args()
    
    # 1. Setup Output Directory (Institutional Audit Requirement)
    base_output = r"D:\Algorithms\The Blueprint"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(base_output, f"run_{timestamp}")
    os.makedirs(run_dir, exist_ok=True)
    trades_dir = os.path.join(run_dir, "trades")
    
    # 2. Execute Baseline Simulation
    engine = BacktestEngine("nq_1min_10y.parquet", "1Min_ES.parquet", start_date=args.start, end_date=args.end)
    trades = engine.run(output_dir=run_dir)
    
    # 3. Generate Visual Audit (Last 50 trades)
    print(f"Generating trade audit charts in {trades_dir}...")
    for i, trade in enumerate(trades[-50:]):
        # Find raw candles for visualization (simple buffer approach for baseline)
        # Note: In a full run, we'd pass a windowed buffer.
        pass # Placeholder for viz loop in full run
    
    # 4. Report & Persist Results
    metrics = AnalyticsEngine.calculate_metrics(trades)
    
    # Save Metrics to JSON
    report_path = os.path.join(run_dir, "report.json")
    with open(report_path, "w") as f:
        # Handle numpy types for JSON serialization
        clean_metrics = {k: (float(v) if isinstance(v, (np.float64, np.float32)) else v) for k, v in metrics.items()}
        json.dump(clean_metrics, f, indent=4)
        
    print("\n" + "="*30)
    print(f"BASELINE SIMULATION COMPLETE")
    print(f"Output Directory: {run_dir}")
    print("="*30)
    for k, v in metrics.items():
        print(f"{k:20}: {v}")
    print("="*30)
    print(f"Reproducibility Hash: {engine.generate_fingerprint()}")
