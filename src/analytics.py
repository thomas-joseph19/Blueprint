import numpy as np
import pandas as pd
from typing import List, Dict, Any
from src.execution import Position, TradeStatus

class AnalyticsEngine:
    """Institutional-grade backtest reporting (Dimension 7)."""
    
    @staticmethod
    def calculate_metrics(trades: List[Position], initial_capital: float = 100000.0) -> Dict[str, Any]:
        if not trades: return {}
        
        # 1. Convert Position objects to a P&L list
        pnl_series = []
        for t in trades:
            trade_pnl = 0.0
            for u in t.units:
                if u.status == "CLOSED":
                    # Point value NQ=20, ES=50 (NQ used for execution)
                    pnl = (u.exit_price - t.entry_price) * 20.0 * u.contracts
                    # Commissions ($2.50 per side * 2 sides = $5.00 per contract)
                    commissions = u.contracts * 5.0
                    trade_pnl += (pnl - commissions)
            pnl_series.append(trade_pnl)
            
        pnl_arr = np.array(pnl_series)
        cumulative_pnl = np.cumsum(pnl_arr)
        equity_curve = initial_capital + cumulative_pnl
        
        # 2. Key Stats
        wins = pnl_arr[pnl_arr > 0]
        losses = pnl_arr[pnl_arr <= 0]
        
        winrate = len(wins) / len(pnl_arr) if len(pnl_arr) > 0 else 0
        total_pnl = np.sum(pnl_arr)
        avg_win = np.mean(wins) if len(wins) > 0 else 0
        avg_loss = np.mean(losses) if len(losses) > 0 else 0
        
        # 3. Drawdown
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        max_dd = np.max(drawdown)
        
        # 4. Institutional Ratios (Sharpe/Sortino)
        # Using simple return sequence for M1
        daily_returns = pnl_arr / initial_capital
        sharpe = np.mean(daily_returns) / np.std(daily_returns) * np.sqrt(252) if np.std(daily_returns) > 0 else 0
        
        # Sortino (Downside Deviation < 0)
        negative_returns = daily_returns[daily_returns < 0]
        downside_std = np.std(negative_returns) if len(negative_returns) > 0 else 0
        sortino = np.mean(daily_returns) / downside_std * np.sqrt(252) if downside_std > 0 else 0
        
        return {
            "Total PnL": total_pnl,
            "Win Rate": f"{winrate*100:.2f}%",
            "Sharpe Ratio": round(sharpe, 2),
            "Sortino Ratio": round(sortino, 2),
            "Max Drawdown": f"{max_dd*100:.2f}%",
            "Profit Factor": round(np.sum(wins) / abs(np.sum(losses)), 2) if len(losses) > 0 else float('inf'),
            "Num Trades": len(trades),
            "EV per Trade": round(total_pnl / len(trades), 2)
        }
