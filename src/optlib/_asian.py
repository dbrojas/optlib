"""Options on an average price"""

import numpy as np

from optlib._engine import run
from optlib._european import gbs_kernel
from optlib._validation import GBS_Limits, gbs_checks


# ---------------------------
# Average Price option on commodities
def asian_76(option_type, fs, x, t, t_a, r, v):
    """Pricing function for average price options on commodities.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        t_a (float or array): The time to the start of the averaging period (measured in years).
        r (float or array): Risk free rate.
        v (float or array): Implied volatility of underlying asset.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year. Both t and t_a get smaller.
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return run("asian_76", _asian_kernel, _asian_checks, option_type, (fs, x, t, t_a, r, v))


def _asian_checks(fs, x, t, t_a, r, v):
    return gbs_checks(fs, x, t, r, np.zeros_like(r), v) + [("Averaging Time (TA)", t_a, GBS_Limits.MIN_TA, t)]


def _asian_kernel(sign, fs, x, t, t_a, r, v):
    # Approximation to value Asian options on commodities
    b = 0

    # Approximate the volatility. The textbook formula is v_a = sqrt(log(m) / t) with
    #     m = 2 * (exp(v^2 * t) - exp(v^2 * t_a) * (1 + v^2 * (t - t_a))) / (v^4 * (t - t_a)^2)
    # With d = v^2 * (t - t_a), this is the same as
    #     log(m) = v^2 * t_a + log(2 * (exp(d) - 1 - d) / d^2)
    # The last logarithm is that of a growth factor, which loses all precision for a small d. Use its power series
    # there: 1 + 2d/3! + 2d^2/4! + ... Without an averaging period d = 0, and v_a = v
    d = (v ** 2) * (t - t_a)
    small = np.minimum(d, 1)
    growth_minus_1 = 0
    growth_slope = 0  # derivative of the growth factor w.r.t. d
    coefficient = 1
    power = 1
    for n in range(1, 21):
        coefficient /= n + 2
        growth_slope = growth_slope + n * coefficient * power
        power = power * small
        growth_minus_1 = growth_minus_1 + coefficient * power

    growth = np.where(d < 1, 1 + growth_minus_1, 2 * (np.expm1(d) - d) / d ** 2)
    growth_slope = np.where(d < 1, growth_slope, 2 * (np.expm1(d) / d ** 2 - growth / d))
    log_growth = np.where(d < 1, np.log1p(growth_minus_1), np.log(growth))
    v_a = np.sqrt(((v ** 2) * t_a + log_growth) / t)

    # Have the GBS function do the calculation. Averaging can take v_a below the limit for v
    (value, delta, gamma, theta, vega, rho), _ = gbs_kernel(sign, fs, x, t, r, b, v_a, fixed_carry=True)

    # These are the theta and vega for a constant v_a, but v_a depends on v, and on time.
    # As time passes, t and t_a get smaller together, so that t - t_a and d stay the same
    theta = theta - vega * (v ** 2 - v_a ** 2) / (2 * v_a * t)
    vega = vega * v * (t_a + (t - t_a) * growth_slope / growth) / (v_a * t)

    return [value, delta, gamma, theta, vega, rho], None
