"""Options on the difference between two prices"""

import math
from collections import namedtuple

import numpy as np

from optlib._engine import run
from optlib._european import gbs_kernel, gbs_value
from optlib._validation import GBS_Limits


# ---------------------------
# Spread Option formula
def kirks_76(option_type, f1, f2, x, t, r, v1, v2, corr):
    """Spread option calculation (Kirk's Approximation).

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        f1 (float or array): Price of first underlying asset.
        f2 (float or array): Price of second underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        v1 (float or array): Implied volatility of the first asset.
        v2 (float or array): Implied volatility of the second asset.
        corr (float or array): The correlation between the price of asset 1 and the price of asset 2.

    Returns:
        value (float or array): Price of the option.
        delta, gamma, theta, vega, rho (float or array): Always NaN, because a spread option has a delta, gamma and vega
            for each asset. Use kirks_76_greeks() to get them.
    """
    # The Greeks of the ratio are not those of the spread. Return NaN, since 0 would mean that there is no risk
    value, = run("kirks_76", _kirks_kernel, _kirks_checks, option_type, (f1, f2, x, t, r, v1, v2, corr), outputs=1)
    nan = value * math.nan
    return value, nan, nan, nan, nan, nan


# The volatility of f1 / (f2 + x) in the approximation of Kirk
def _kirks_volatility(f2, x, v1, v2, corr):
    f_temp = f2 / (f2 + x)
    return np.sqrt((v1 ** 2) + ((v2 * f_temp) ** 2) - (2 * corr * v1 * v2 * f_temp))


def _kirks_checks(f1, f2, x, t, r, v1, v2, corr):
    return [("F2 + X", f2 + x, 1e-300, math.inf),
            ("Correlation (corr)", corr, -1, 1),
            ("F1 / (F2 + X)", f1 / (f2 + x), GBS_Limits.MIN_FS, GBS_Limits.MAX_FS),
            ("Time (T)", t, GBS_Limits.MIN_T, GBS_Limits.MAX_T),
            ("Risk Free Rate (r)", r, GBS_Limits.MIN_r, GBS_Limits.MAX_r),
            ("Implied Volatility of F1 / (F2 + X)", _kirks_volatility(f2, x, v1, v2, corr), GBS_Limits.MIN_V,
             GBS_Limits.MAX_V)]


def _kirks_kernel(sign, f1, f2, x, t, r, v1, v2, corr):
    # The modifications to the GBS formula to handle spread options
    value = gbs_value(sign, f1 / (f2 + x), 1.0, t, r, 0, _kirks_volatility(f2, x, v1, v2, corr))
    return [value * (f2 + x)], None


SpreadGreeks = namedtuple("SpreadGreeks", [
    "value", "delta_f1", "delta_f2", "gamma_f1", "gamma_f2", "gamma_cross", "theta", "vega_v1", "vega_v2", "rho",
    "corr_sensitivity"], module="optlib.gbs")  # where programs can import it from


# ---------------------------
# Spread Option Greeks
def kirks_76_greeks(option_type, f1, f2, x, t, r, v1, v2, corr):
    """Value and Greeks of a spread option (Kirk's Approximation).

    These are the exact derivatives of the value that kirks_76() returns.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        f1 (float or array): Price of first underlying asset.
        f2 (float or array): Price of second underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        v1 (float or array): Implied volatility of the first asset.
        v2 (float or array): Implied volatility of the second asset.
        corr (float or array): The correlation between the price of asset 1 and the price of asset 2.

    Returns:
        A named tuple with
        value (float or array): Price of the option.
        delta_f1 (float or array): First derivative of value w.r.t. price of the first asset.
        delta_f2 (float or array): First derivative of value w.r.t. price of the second asset.
        gamma_f1 (float or array): Second derivative of value w.r.t. price of the first asset.
        gamma_f2 (float or array): Second derivative of value w.r.t. price of the second asset.
        gamma_cross (float or array): Derivative of delta_f1 w.r.t. price of the second asset, and of delta_f2
            w.r.t. the first.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega_v1 (float or array): First derivative of value w.r.t. implied volatility of the first asset.
        vega_v2 (float or array): First derivative of value w.r.t. implied volatility of the second asset.
        rho (float or array): First derivative of value w.r.t. risk free rates.
        corr_sensitivity (float or array): First derivative of value w.r.t. the correlation.
    """
    return SpreadGreeks(*run("kirks_76_greeks", _kirks_greeks_kernel, _kirks_checks, option_type,
                              (f1, f2, x, t, r, v1, v2, corr), outputs=len(SpreadGreeks._fields)))


def _kirks_greeks_kernel(sign, f1, f2, x, t, r, v1, v2, corr):
    # The model is Black 76 for asset 1, with a strike k and a volatility v that both depend on asset 2:
    #     k = f2 + x,  v = sqrt(v1^2 - 2 * corr * v1 * v2 * w + v2^2 * w^2),  w = f2 / k
    # So get the derivatives of Black 76, and then apply the chain rule
    k = f2 + x
    w = f2 / k
    v = _kirks_volatility(f2, x, v1, v2, corr)

    (value, delta, gamma, theta, vega, gbs_rho), _ = gbs_kernel(sign, f1, k, t, r, 0, v)
    d1 = (np.log(f1 / k) + v * v / 2 * t) / (v * np.sqrt(t))
    d2 = d1 - v * np.sqrt(t)

    # Derivatives of Black 76 that gbs() does not return. The rho of gbs() contains the one w.r.t. the strike
    value_k = -gbs_rho / (t * k)
    value_fk = -gamma * f1 / k
    value_kk = gamma * (f1 / k) ** 2
    value_fv = -vega * d2 / (f1 * v * np.sqrt(t))
    value_kv = vega * d1 / (k * v * np.sqrt(t))
    value_vv = vega * d1 * d2 / v

    # Derivatives of v, first w.r.t. w and then w.r.t. f2
    v_w = (v2 ** 2 * w - corr * v1 * v2) / v
    v_ww = (v2 ** 2 - v_w ** 2) / v
    w_f2 = x / k ** 2
    v_f2 = v_w * w_f2
    v_f2f2 = v_ww * w_f2 ** 2 - v_w * 2 * w_f2 / k

    return [value,
            delta,
            value_k + vega * v_f2,
            gamma,
            value_kk + 2 * value_kv * v_f2 + value_vv * v_f2 ** 2 + vega * v_f2f2,
            value_fk + value_fv * v_f2,
            theta,
            vega * (v1 - corr * v2 * w) / v,
            vega * (v2 * w - corr * v1) * w / v,
            -t * value,
            -vega * v1 * v2 * w / v], None
