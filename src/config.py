from dataclasses import dataclass

@dataclass(frozen=True)
class InstrumentConfig:
    symbol: str
    tick_size: float
    tick_value: float
    point_value: float  # tick_value * (1.0 / tick_size)

@dataclass(frozen=True)
class StrategyThresholds:
    min_confluence_score: float = 4.0
    swing_lookback: int = 500
    displacement_window: int = 10
    retrace_expiry_mins: int = 60
    confirmation_delay: int = 2

# NQ Specifics
NQ_CONFIG = InstrumentConfig(
    symbol="NQ",
    tick_size=0.25,
    tick_value=5.0,
    point_value=20.0
)

# ES Specifics
ES_CONFIG = InstrumentConfig(
    symbol="ES",
    tick_size=0.25,
    tick_value=12.5,
    point_value=50.0
)

# Global Configuration
FEES_CONFIG = {
    "commission_per_side": 2.50,
    "slippage_ticks": 1
}

CME_HOURS = {
    "open": "18:00:00",  # ET
    "close": "17:00:00", # ET
    "maintenance_hour": "17:00:00-18:00:00"
}
