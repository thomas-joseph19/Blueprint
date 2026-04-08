import plotly.graph_objects as go
from typing import List, Tuple, Dict, Any
from src.core import Candle
from src.execution import Position

class TradeVisualizer:
    """Institutional-grade Plotly trade audit (Dimension 8)."""
    
    @staticmethod
    def plot_trade(candles: List[Candle], trade: Position, trade_id: str, output_path: str = "output/trades"):
        # 1. Base Candlestick Trace
        fig = go.Figure(data=[go.Candlestick(
            x=[c.timestamp for c in candles],
            open=[c.open for c in candles],
            high=[c.high for c in candles],
            low=[c.low for c in candles],
            close=[c.close for c in candles],
            name="OHLC"
        )])
        
        # 2. Add Entry, SL, TP Lines
        fig.add_hline(y=trade.entry_price, line_dash="dash", line_color="blue", annotation_text="ENTRY")
        fig.add_hline(y=trade.initial_sl, line_dash="dot", line_color="red", annotation_text="STOP")
        fig.add_hline(y=trade.tp1, line_dash="dot", line_color="green", annotation_text="TP1")
        fig.add_hline(y=trade.tp2, line_dash="dot", line_color="darkgreen", annotation_text="TP2")
        
        # 3. Highlight Trade Execution Zone
        start_time = trade.units[0].exit_time or candles[0].timestamp
        end_time = trade.units[-1].exit_time or candles[-1].timestamp
        
        # 4. Styling
        fig.update_layout(
            title=f"Golden Model: Trade Audit #{trade_id} ({trade.side.value})",
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
            height=800
        )
        
        # 5. Output
        import os
        if not os.path.exists(output_path): os.makedirs(output_path)
        fig.write_html(f"{output_path}/trade_{trade_id}.html")
        return f"{output_path}/trade_{trade_id}.html"
