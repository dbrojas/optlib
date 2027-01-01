"""The import path of versions before 1.0, and the settings of the calculation

Import the functions from optlib instead. The names below stay available here for existing programs.

The names with an underscore are generalized versions of the models. They have a fixed interface, so that they can be
called directly for academic applications that use the cost-of-carry (b) notation:

    _gbs()                  A generalized European option model
    _american_option()      A generalized American option model
    _gbs_implied_vol()      A generalized European option implied vol calculator
    _american_implied_vol() A generalized American option implied vol calculator
"""

import os

from optlib._american import american, american_76
from optlib._american import american_option as _american_option
from optlib._asian import asian_76
from optlib._european import black_76, black_scholes, garman_kohlhagen, merton
from optlib._european import gbs as _gbs
from optlib._implied_volatility import amer_implied_vol, amer_implied_vol_76, euro_implied_vol, euro_implied_vol_76
from optlib._implied_volatility import american_implied_vol as _american_implied_vol
from optlib._implied_volatility import gbs_implied_vol as _gbs_implied_vol
from optlib._spread import SpreadGreeks, kirks_76, kirks_76_greeks
from optlib._validation import GBS_CalculationError, GBS_InputError

__all__ = [
    "MAX_THREADS",
    "GBS_CalculationError",
    "GBS_InputError",
    "SpreadGreeks",
    "_american_implied_vol",
    "_american_option",
    "_gbs",
    "_gbs_implied_vol",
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

# Large arrays are calculated with this many threads. Set it to 1 to use a single one, for example
# in a program that already runs several calculations at the same time
MAX_THREADS = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
