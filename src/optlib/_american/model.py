"""American options

american_option() is the main function. The public functions only figure out the cost-of-carry term (b).
"""

import numpy as np

from optlib._american.derivatives import bjerksund_stensland_2002_derivatives
from optlib._american.formulas import bjerksund_stensland_1993, bjerksund_stensland_2002
from optlib._engine import run, subtract
from optlib._european import gbs_kernel, gbs_value
from optlib._validation import gbs_checks


# ---------------------------
# American Options
def american(option_type, fs, x, t, r, q, v):
    """Pricing function for American-style options.

    Price American-style options using the Bjerksund-Stensland (2002) closed-form
    approximation. The Greeks are the exact derivatives of that price.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        q (float or array): Dividend payment. Set q=0 for non-dividend paying options.
        v (float or array): Implied volatility.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return american_option(option_type, fs, x, t, r, subtract(r, q), v, model="american")


# ---------------------------
# Commodities
def american_76(option_type, fs, x, t, r, v):
    """Pricing function for American-style options on commodities.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        v (float or array): Implied volatility.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return american_option(option_type, fs, x, t, r, 0, v, model="american_76", fixed_carry=True)


# -----------
# Generalized American Option Pricer
#
# fixed_carry selects what rho means: False if b moves together with r (b = r - q), True if b is held constant
def american_option(option_type, fs, x, t, r, b, v, model="_american_option", fixed_carry=False):
    return run(model, _american_kernel, gbs_checks, option_type, (fs, x, t, r, b, v), fixed_carry=fixed_carry)


# The value and the Greeks
def _american_kernel(sign, fs, x, t, r, b, v, fixed_carry=False):
    # Start with the European option. This is the result if early exercise is never optimal
    result, _ = gbs_kernel(sign, fs, x, t, r, b, v, fixed_carry)
    early = np.flatnonzero(np.where(sign > 0, b < r, r > 0))
    if not early.size:
        return result, None
    option = [column[early] for column in (sign, fs, x, t, r, b, v)]
    sign, fs, x, t, r, b, v = option

    # Use the put-call transformation of american_value() for puts
    put = sign < 0
    call_fs, call_x = np.where(put, x, fs), np.where(put, fs, x)
    call_r, call_b = np.where(put, r - b, r), np.where(put, -b, b)
    value, d_s, d_ss, d_r, d_b, d_v = bjerksund_stensland_2002_derivatives(call_fs, call_x, t, call_r, call_b, v)

    # Multiplying fs and x by a number multiplies the value by the same number. So the derivatives with respect to fs
    # determine those with respect to x, which is the price of the underlying of a put
    delta = np.where(put, value - d_s, d_s) / fs
    gamma = (d_ss - d_s) / fs ** 2

    # The value only depends on r * t, b * t and v ** 2 * t. So the other derivatives determine the one of t
    theta = -(call_r * d_r + call_b * d_b + v * d_v / 2) / t

    # What r and b of the call do when r of the option changes, and b either stays the same or changes too
    if fixed_carry:
        rho = d_r
    else:
        rho = np.where(put, -d_b, d_r + d_b)

    american = [value, delta, gamma, theta, d_v, rho]
    overflow = np.flatnonzero(~np.isfinite(sum(american)))
    if overflow.size:
        differences = _american_differences(*[column[overflow] for column in option], fixed_carry)
        for output, values in zip(american, differences):
            output[overflow] = values

    # The approximation can break down in boundary conditions. The value is at least that of the European option
    better = american[0] > result[0][early]
    for output, values in zip(result, american):
        output[early[better]] = values[better]
    return result, None


# The value, and the Greeks as central differences of the value. This calculates nine values, so it is slow. It is only
# used at very low volatility, where the terms of the exact derivatives are too large to represent
def _american_differences(sign, fs, x, t, r, b, v, fixed_carry):
    # Step sizes. The one for fs stays well inside one standard deviation of the
    # price at expiration, otherwise it would step over the curvature of short options
    d_fs = fs * np.minimum(0.001, 0.02 * v * np.sqrt(t))
    d_t = t * 0.001
    d_v = v * 0.001
    d_r = 0.0001
    d_b = 0 if fixed_carry else d_r

    # Calculate all nine values that this needs in one step
    values = american_value(np.tile(sign, 9),
                             np.concatenate((fs, fs + d_fs, fs - d_fs, fs, fs, fs, fs, fs, fs)),
                             np.tile(x, 9),
                             np.concatenate((t, t, t, t + d_t, t - d_t, t, t, t, t)),
                             np.concatenate((r, r, r, r, r, r, r, r + d_r, r - d_r)),
                             np.concatenate((b, b, b, b, b, b, b, b + d_b, b - d_b)),
                             np.concatenate((v, v, v, v, v, v + d_v, v - d_v, v, v)))
    value, fs_up, fs_down, t_up, t_down, v_up, v_down, r_up, r_down = values.reshape(9, -1)

    return [value,
            (fs_up - fs_down) / (2 * d_fs),
            (fs_up - 2 * value + fs_down) / d_fs ** 2,
            (t_down - t_up) / (2 * d_t),
            (v_up - v_down) / (2 * d_v),
            (r_up - r_down) / (2 * d_r)]


# -----------
# Value of an American option
def american_value(sign, fs, x, t, r, b, v):
    # Using the put-call transformation: P(FS, X, T, r, b, V) = C(X, FS, T, r-b, -b, V)
    # This gives the value of the put only. The Greeks of the transformed call are not the Greeks of the put.
    put = sign < 0
    fs, x = np.where(put, x, fs), np.where(put, fs, x)
    r, b = np.where(put, r - b, r), np.where(put, -b, b)

    value = gbs_value(1, fs, x, t, r, b, v)

    # If b >= r, it is never optimal to exercise a call before maturity, so its value is the GBS value
    early = np.flatnonzero(b < r)
    if early.size:
        columns = [column[early] for column in (fs, x, t, r, b, v)]
        american = bjerksund_stensland_2002(*columns)

        # At very low volatility the terms of this model are too large to represent, and the result is not a number.
        # The two models differ little there, and the 1993 model can be calculated in logarithms.
        overflow = np.flatnonzero(~np.isfinite(american))
        if overflow.size:
            american[overflow] = bjerksund_stensland_1993(*[column[overflow] for column in columns])

        # in boundary conditions, these approximations can break down
        # Make sure option value is greater than or equal to European value
        value[early] = np.maximum(value[early], american)
    return value
