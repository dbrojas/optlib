"""Prices financial options with closed-form formulas.

The names in __all__ are the public interface. The files that start with an underscore can change in any version. The
settings of the calculation are in optlib.gbs.
"""

from optlib import gbs as gbs
from optlib._american import american, american_76
from optlib._asian import asian_76
from optlib._european import black_76, black_scholes, garman_kohlhagen, merton
from optlib._implied_volatility import amer_implied_vol, amer_implied_vol_76, euro_implied_vol, euro_implied_vol_76
from optlib._spread import SpreadGreeks, kirks_76, kirks_76_greeks
from optlib._validation import GBS_CalculationError, GBS_InputError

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
