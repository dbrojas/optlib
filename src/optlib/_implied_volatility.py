"""Implied volatility of European and American options

This is calculated in two steps:
1. Approximation. This is a very fast approximation for implied volatility. It is used to estimate a starting point for
   the search.
2. Search. All rows take a step at the same time, until each of them reaches the price. For European options this is a
   Newton-Raphson search, that uses Vega. For American options Vega is slow to calculate, so this is a secant search,
   that uses the last two steps. Both stay inside bounds that contain the result, and that get closer.
"""

import math

import numpy as np

from optlib._american import american_value
from optlib._engine import Failure, run, subtract
from optlib._european import gbs_kernel
from optlib._validation import GBS_Limits, contract_checks


def euro_implied_vol(option_type, fs, x, t, r, q, cp):
    """Implied volatility calculator for European options.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        q (float or array): Dividend payment. Set q=0 for non-dividend paying options.
        cp (float or array): The price of the call or put observed in the market.

    Returns:
        value (float or array): Implied volatility.
    """
    return gbs_implied_vol(option_type, fs, x, t, r, subtract(r, q), cp, model="euro_implied_vol")


def euro_implied_vol_76(option_type, fs, x, t, r, cp):
    """Implied volatility calculator for European commodity options.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        cp (float or array): The price of the call or put observed in the market.

    Returns:
        value (float or array): Implied volatility.
    """
    return gbs_implied_vol(option_type, fs, x, t, r, 0, cp, model="euro_implied_vol_76")


def amer_implied_vol(option_type, fs, x, t, r, q, cp):
    """Implied volatility calculator for American options.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        q (float or array): Dividend payment. Set q=0 for non-dividend paying options.
        cp (float or array): The price of the call or put observed in the market.

    Returns:
        value (float or array): Implied volatility.
    """
    return american_implied_vol(option_type, fs, x, t, r, subtract(r, q), cp, model="amer_implied_vol")


def amer_implied_vol_76(option_type, fs, x, t, r, cp):
    """Implied volatility calculator for American commodity options.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        cp (float or array): The price of the call or put observed in the market.

    Returns:
        value (float or array): Implied volatility.
    """
    return american_implied_vol(option_type, fs, x, t, r, 0, cp, model="amer_implied_vol_76")


# ----------
# Inputs (not all functions use all inputs)
#      fs = forward/spot price
#      x = Strike
#      t = Time (in years)
#      r = risk free rate
#      b = cost of carry
#      cp = Call or Put price
#      precision = (optional) precision at stopping point
#      max_steps = (optional) maximum number of steps

# ----------
# Approximate Implied Volatility
#
# This function is used to choose a starting point for the search.
# Corrado & Miller (1996). At the money, this is the formula of Brenner & Subrahmanyam (1988) and Feinstein (1988)
def _approx_implied_vol(sign, fs, x, t, r, b, cp):
    fs_pv = fs * np.exp((b - r) * t)
    x_pv = x * np.exp(-r * t)

    payoff = sign * (fs_pv - x_pv)
    middle = cp - payoff / 2

    # far from the money, the number inside the square root can be negative
    root = np.sqrt(np.maximum(middle ** 2 - payoff ** 2 / math.pi, 0))
    return math.sqrt(2 * math.pi) / (fs_pv + x_pv) * (middle + root) / np.sqrt(t)


# ----------
# The lowest and highest price that some volatility can explain
#
# As volatility goes from zero to infinity, the value of an option goes from the lowest to the highest price that
# does not allow arbitrage.
def _price_bounds(sign, fs, x, t, r, b, american):
    fs_pv = fs * np.exp((b - r) * t)
    x_pv = x * np.exp(-r * t)

    low = np.maximum(sign * (fs_pv - x_pv), 0)
    high = np.where(sign > 0, fs_pv, x_pv)
    if american:
        low = np.maximum(low, sign * (fs - x))
        high = np.maximum(high, np.where(sign > 0, fs, x))
    return low, high


# ----------
# Find the Implied Volatility of an European (GBS) Option given a price
def gbs_implied_vol(option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100, model="_gbs_implied_vol"):
    return _implied_vol(model, False, option_type, fs, x, t, r, b, cp, precision, max_steps)


# ----------
# Find the Implied Volatility of an American Option given a price
def american_implied_vol(option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100,
                          model="_american_implied_vol"):
    return _implied_vol(model, True, option_type, fs, x, t, r, b, cp, precision, max_steps)


def _implied_vol(model, american, option_type, fs, x, t, r, b, cp, precision, max_steps):
    def no_volatility(option_type, fs, x, t, r, b, cp):
        low, high = _price_bounds(1 if option_type == "c" else -1, fs, x, t, r, b, american)
        return "No implied volatility for an option price of {0}. The price must be between {1} and {2}".format(
            cp, low, high)

    def not_converged(option_type, fs, x, t, r, b, cp):
        return "Implied Vol did not converge to a price of {0} in {1} steps. Required Precision={2}".format(
            cp, max_steps, precision)

    failures = (Failure("with NaN for the option price", no_volatility),
                Failure("with a price that no volatility explains", no_volatility),
                Failure("that did not converge", not_converged))
    return run(model, _implied_vol_kernel, contract_checks, option_type, (fs, x, t, r, b, cp), outputs=1,
                failures=failures, american=american, precision=precision, max_steps=max_steps)[0]


def _implied_vol_kernel(sign, fs, x, t, r, b, cp, american, precision, max_steps):
    # The numbers are positions in failures, starting at 1. Rows are not converged until they are
    low, high = _price_bounds(sign, fs, x, t, r, b, american)
    # A price within the search precision of the lowest one fits a whole range of volatilities
    failed = np.where(np.isnan(cp), 1, np.where((low + precision < cp) & (cp < high), 3, 2))
    result = np.full(cp.shape, np.nan)

    rows = np.flatnonzero(failed == 3)
    sign, fs, x, t, r, b, cp = [column[rows] for column in (sign, fs, x, t, r, b, cp)]

    # Estimate starting Vol, making sure it is allowable range
    v = np.clip(_approx_implied_vol(sign, fs, x, t, r, b, cp), GBS_Limits.MIN_V, GBS_Limits.MAX_V)
    v_low = np.full(v.shape, GBS_Limits.MIN_V)
    v_high = np.full(v.shape, GBS_Limits.MAX_V)
    last_v = last_difference = None

    for step in range(max_steps + 1):
        if american:
            difference = american_value(sign, fs, x, t, r, b, v) - cp
            if step == 0:
                # Vega of the European option is close enough for the first step
                slope = gbs_kernel(sign, fs, x, t, r, b, v)[0][4]
            else:
                slope = (difference - last_difference) / (v - last_v)
        else:
            value, _, _, _, slope, _ = gbs_kernel(sign, fs, x, t, r, b, v)[0]
            difference = value - cp

        converged = np.abs(difference) <= precision
        result[rows[converged]] = v[converged]
        failed[rows[converged]] = 0

        # Continue with the other rows, unless there is no volatility left between the bounds
        active = np.flatnonzero(~converged & (v_high - v_low > 1e-12))
        if not active.size:
            break

        v_low = np.where(difference < 0, v, v_low)
        v_high = np.where(difference < 0, v_high, v)

        # Take the middle if the step goes out of bounds, and every fourth time, to make sure that the bounds get closer
        next_v = v - difference / slope
        in_bounds = (next_v > v_low) & (next_v < v_high)
        next_v = np.where(in_bounds & (step % 4 != 3), next_v, (v_low + v_high) / 2)

        rows, sign, fs, x, t, r, b, cp, v_low, v_high, last_v, last_difference, v = [
            column[active] for column in (rows, sign, fs, x, t, r, b, cp, v_low, v_high, v, difference, next_v)]

    return [result], failed
