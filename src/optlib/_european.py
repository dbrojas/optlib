"""European options: the generalized Black Scholes (GBS) formula

The public functions primarily figure out the cost-of-carry term (b) and then call gbs().
"""

import numpy as np
from scipy.special import ndtr

from optlib._engine import run, subtract
from optlib._normal import norm_pdf
from optlib._validation import gbs_checks


# ---------------------------
# Black Scholes: stock Options (no dividend yield)
def black_scholes(option_type, fs, x, t, r, v):
    """ Generalized Black-Scholes formula for option pricing.

    In the traditional Black Scholes model, the option is based on common stock - an
    instrument that is traded at its present value. The stock price does not get present
    valued – it starts at its present value (a ‘spot price’) and drifts upwards over
    time at the risk free rate.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        v (float or array): Implied volatility of underlying asset.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return gbs(option_type, fs, x, t, r, r, v, model="black_scholes")


# ---------------------------
# Merton Model: Stocks Index, stocks with a continuous dividend yields
def merton(option_type, fs, x, t, r, q, v):
    """Pricing stock options with continuous dividend yields.

    The Merton model is a variation of the Black Scholes model for assets that pay
    dividends to shareholders. Dividends reduce the value of the option because the
    option owner does not own the right to dividends until the option is exercised.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        q (float or array): Continuous yield of the underlying security.
        v (float or array): Implied volatility of underlying asset.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return gbs(option_type, fs, x, t, r, subtract(r, q), v, model="merton")


# ---------------------------
# Commodities
def black_76(option_type, fs, x, t, r, v):
    """Commodity option pricing.

    The Black 76 model is for an option where the underlying commodity is traded
    based on a future price rather than a spot price. Instead of dealing with a
    spot price that drifts upwards at the risk free rate, this model deals with
    a forward price that needs to be present valued.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        v (float or array): Implied volatility of underlying asset.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return gbs(option_type, fs, x, t, r, 0, v, model="black_76", fixed_carry=True)


# ---------------------------
# FX Options
def garman_kohlhagen(option_type, fs, x, t, r, rf, v):
    """Foreign Exchange (FX) option pricing.

    The Garman Kohlhagen model is used to value foreign exchange (FX) options. In the
    Garman Kohlhagen model, each currency in the currency pair is discounted based on
    its own interest rate.

    Args:
        option_type (str or array): Type of the option. "p" for put and "c" for call options.
        fs (float or array): Price of underlying asset.
        x (float or array): Strike price.
        t (float or array): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float or array): Risk free rate.
        rf (float or array): Risk free rate of the foreign currency.
        v (float or array): Implied volatility of underlying asset.

    Returns:
        value (float or array): Price of the option.
        delta (float or array): First derivative of value with respect to price of underlying.
        gamma (float or array): Second derivative of value w.r.t price of underlying.
        theta (float or array): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float or array): First derivative of value w.r.t. implied volatility.
        rho (float or array): First derivative of value w.r.t. risk free rates.
    """
    return gbs(option_type, fs, x, t, r, subtract(r, rf), v, model="garman_kohlhagen")


# Inputs: option_type = "p" or "c", fs = price of underlying, x = strike, t = time to expiration, r = risk free rate
#         b = cost of carry, v = implied volatility
# Outputs: value, delta, gamma, theta, vega, rho
#
# rho assumes that the cost of carry moves together with r, as it does when b = r - q.
# Models that hold b fixed (options on futures) set fixed_carry
def gbs(option_type, fs, x, t, r, b, v, model="_gbs", fixed_carry=False):
    return run(model, gbs_kernel, gbs_checks, option_type, (fs, x, t, r, b, v), fixed_carry=fixed_carry)


def gbs_kernel(sign, fs, x, t, r, b, v, fixed_carry=False):
    # -----------
    # Create preliminary calculations
    vsqrt_t = v * np.sqrt(t)
    d1 = (np.log(fs / x) + (b + (v * v) / 2) * t) / vsqrt_t
    d2 = d1 - vsqrt_t

    carry = np.exp((b - r) * t)
    fs_pv = fs * carry
    x_pv = x * np.exp(-r * t)

    # The formulas for calls and puts differ only in signs
    n_d1 = ndtr(sign * d1)
    n_d2 = ndtr(sign * d2)
    density = norm_pdf(d1)

    value = sign * (fs_pv * n_d1 - x_pv * n_d2)
    delta = sign * carry * n_d1
    gamma = carry * density / (fs * vsqrt_t)
    theta = -(fs_pv * v * density) / (2 * np.sqrt(t)) - sign * ((b - r) * fs_pv * n_d1 + r * x_pv * n_d2)
    vega = fs_pv * np.sqrt(t) * density
    # With a fixed cost of carry, r only discounts the payoff
    rho = -t * value if fixed_carry else sign * x_pv * t * n_d2

    return [value, delta, gamma, theta, vega, rho], None


# Only the value of an European option
def gbs_value(sign, fs, x, t, r, b, v):
    vsqrt_t = v * np.sqrt(t)
    d1 = (np.log(fs / x) + (b + (v * v) / 2) * t) / vsqrt_t
    return sign * (fs * np.exp((b - r) * t) * ndtr(sign * d1) - x * np.exp(-r * t) * ndtr(sign * (d1 - vsqrt_t)))
