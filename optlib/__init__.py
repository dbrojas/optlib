"""Prices financial options with closed-form formulas.

The names in __all__ are the public interface. The settings of the calculation are in optlib.gbs.
"""

from optlib.gbs import (
    GBS_CalculationError,
    GBS_InputError,
    SpreadGreeks,
    amer_implied_vol,
    amer_implied_vol_76,
    american,
    american_76,
    asian_76,
    black_76,
    black_scholes,
    euro_implied_vol,
    euro_implied_vol_76,
    garman_kohlhagen,
    kirks_76,
    kirks_76_greeks,
    merton,
)

__all__ = [
    "GBS_CalculationError",
    "GBS_InputError",
    "SpreadGreeks",
    "amer_implied_vol",
    "amer_implied_vol_76",
    "american",
    "american_76",
    "asian_76",
    "black_76",
    "black_scholes",
    "euro_implied_vol",
    "euro_implied_vol_76",
    "garman_kohlhagen",
    "kirks_76",
    "kirks_76_greeks",
    "merton",
]
