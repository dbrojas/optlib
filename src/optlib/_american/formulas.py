"""The value of American calls with b < r, with the approximations of Bjerksund and Stensland

THEORY.md describes the formulas.
"""

import math

import numpy as np
from scipy.special import log_ndtr, ndtr

from optlib._normal import cbnd


# -----------
# American Call Option (Bjerksund Stensland 1993 approximation), for b < r
# The 2002 model has superseded this one. It is used for testing, and where the 2002 model overflows.
def bjerksund_stensland_1993(fs, x, t, r, b, v):
    beta, b_infinity, b_zero = exercise_boundary(x, r, b, v)

    # h1 > 0 would put the exercise boundary below its value at expiration
    h1 = np.minimum(0, -(b * t + 2 * v * np.sqrt(t)) * (b_zero / (b_infinity - b_zero)))
    i = b_zero + (b_infinity - b_zero) * (1 - np.exp(h1))

    # alpha = (i - x) * i ** (-beta), and fs ** beta, overflow for the large beta that a low volatility
    # gives, although their product does not. So keep the logarithm of the power
    alpha = i - x
    log_power = -beta * np.log(i)

    value = (alpha * (fs / i) ** beta
             - alpha * _phi(fs, t, beta, i, i, r, b, v, log_power)
             + _phi(fs, t, 1, i, i, r, b, v)
             - _phi(fs, t, 1, x, i, r, b, v)
             - x * _phi(fs, t, 0, i, i, r, b, v)
             + x * _phi(fs, t, 0, x, i, r, b, v))

    # Check for immediate exercise
    return np.where(fs >= i, fs - x, value)


# -----------
# American Call Option (Bjerksund Stensland 2002 approximation), for b < r
# The result is not finite if the terms are too large to represent

# The part of the time to expiration that is in the first of the two periods
FIRST_PERIOD = 0.5 * (math.sqrt(5) - 1)


def bjerksund_stensland_2002(fs, x, t, r, b, v):
    # -----------
    # Create preliminary calculations
    t1 = FIRST_PERIOD * t
    t2 = t

    beta, b_infinity, b_zero = exercise_boundary(x, r, b, v)

    h1 = -(b * t1 + 2 * v * np.sqrt(t1)) * ((x ** 2) / ((b_infinity - b_zero) * b_zero))
    h2 = -(b * t2 + 2 * v * np.sqrt(t2)) * ((x ** 2) / ((b_infinity - b_zero) * b_zero))

    i1 = b_zero + (b_infinity - b_zero) * (1 - np.exp(h1))
    i2 = b_zero + (b_infinity - b_zero) * (1 - np.exp(h2))

    # As in the 1993 model, keep the logarithm of the power in alpha = (i - x) * i ** (-beta)
    alpha1, log_power1 = i1 - x, -beta * np.log(i1)
    alpha2, log_power2 = i2 - x, -beta * np.log(i2)

    # Several terms of the main calculation differ in a single input. Calculate them together, to share the other steps
    phi1_i2, phi1_i1 = _phi(fs, t1, 1, np.stack((i2, i1)), i2, r, b, v)
    phi0_i2, phi0_i1 = _phi(fs, t1, 0, np.stack((i2, i1)), i2, r, b, v)
    psi1_i1, psi1_x = _psi(fs, t2, 1, np.stack((i1, x)), i2, i1, FIRST_PERIOD, r, b, v)
    psi0_i1, psi0_x = _psi(fs, t2, 0, np.stack((i1, x)), i2, i1, FIRST_PERIOD, r, b, v)

    # Perform the main calculation
    value = (alpha2 * (fs / i2) ** beta
             - alpha2 * _phi(fs, t1, beta, i2, i2, r, b, v, log_power2)
             + phi1_i2
             - phi1_i1
             - x * phi0_i2
             + x * phi0_i1
             + alpha1 * _phi(fs, t1, beta, i1, i2, r, b, v, log_power1)
             - alpha1 * _psi(fs, t2, beta, i1, i2, i1, FIRST_PERIOD, r, b, v, log_power1)
             + psi1_i1
             - psi1_x
             - x * psi0_i1
             + x * psi0_x)

    # check for immediate exercise
    return np.where((fs >= i2) & np.isfinite(i2), fs - x, value)


# ---------------------------
# American Option Intermediate Calculations

# -----------
# Beta, and the prices that trigger early exercise with infinite (b_infinity) and with no (b_zero) time to expiration
def exercise_boundary(x, r, b, v):
    v2 = v ** 2
    # forcing the inside of the sqrt to be a positive number
    beta = (0.5 - b / v2) + np.sqrt(np.abs(((b / v2 - 0.5) ** 2) + 2 * r / v2))
    b_infinity = (beta / (beta - 1)) * x
    b_zero = np.maximum(x, (r / (r - b)) * x)
    return beta, b_infinity, b_zero


# -----------
# The Psi() function used by _Bjerksund_Stensland_2002 model
# first_period is t1 / t2. It is a single number, because all rows have the same one.
# The result is multiplied by exp(log_scale)
def _psi(fs, t2, gamma, h, i2, i1, first_period, r, b, v, log_scale=0):
    t1 = first_period * t2
    vsqrt_t1 = v * np.sqrt(t1)
    vsqrt_t2 = v * np.sqrt(t2)

    bgamma_t1 = (b + (gamma - 0.5) * (v ** 2)) * t1
    bgamma_t2 = (b + (gamma - 0.5) * (v ** 2)) * t2

    log_fs, log_h, log_i1, log_i2 = np.log(fs), np.log(h), np.log(i1), np.log(i2)

    d1 = (log_fs - log_i1 + bgamma_t1) / vsqrt_t1
    d3 = (log_fs - log_i1 - bgamma_t1) / vsqrt_t1

    d2 = (2 * log_i2 - log_fs - log_i1 + bgamma_t1) / vsqrt_t1
    d4 = (2 * log_i2 - log_fs - log_i1 - bgamma_t1) / vsqrt_t1

    e1 = (log_fs - log_h + bgamma_t2) / vsqrt_t2
    e2 = (2 * log_i2 - log_fs - log_h + bgamma_t2) / vsqrt_t2
    e3 = (2 * log_i1 - log_fs - log_h + bgamma_t2) / vsqrt_t2
    e4 = (log_fs + 2 * log_i1 - log_h - 2 * log_i2 + bgamma_t2) / vsqrt_t2

    tau = math.sqrt(first_period)
    lambda1 = (-r + gamma * b + 0.5 * gamma * (gamma - 1) * (v ** 2))
    kappa = (2 * b) / (v ** 2) + (2 * gamma - 1)

    return np.exp(log_scale + lambda1 * t2 + gamma * log_fs) * (
        cbnd(-d1, -e1, tau)
        - np.exp(kappa * (log_i2 - log_fs)) * cbnd(-d2, -e2, tau)
        - np.exp(kappa * (log_i1 - log_fs)) * cbnd(-d3, -e3, -tau)
        + np.exp(kappa * (log_i1 - log_i2)) * cbnd(-d4, -e4, -tau))


# -----------
# The Phi() function used by _Bjerksund_Stensland_2002 model and the _Bjerksund_Stensland_1993 model
# The result is multiplied by exp(log_scale)
def _phi(fs, t, gamma, h, i, r, b, v, log_scale=0):
    log_fs, log_h, log_i = np.log(fs), np.log(h), np.log(i)

    d1 = -(log_fs - log_h + (b + (gamma - 0.5) * (v ** 2)) * t) / (v * np.sqrt(t))
    d2 = d1 - 2 * (log_i - log_fs) / (v * np.sqrt(t))

    lambda1 = (-r + gamma * b + 0.5 * gamma * (gamma - 1) * (v ** 2))
    kappa = (2 * b) / (v ** 2) + (2 * gamma - 1)

    log_factor = log_scale + lambda1 * t + gamma * log_fs
    log_ratio = kappa * (log_i - log_fs)
    phi = np.exp(log_factor) * (ndtr(d1) - np.exp(log_ratio) * ndtr(d2))

    # At very low volatility, the factors are too large to represent, but the numbers that they are multiplied with are
    # as small. Logarithms avoid that, but are slower
    overflow = ~np.isfinite(phi)
    if np.any(overflow):
        phi = np.where(overflow,
                       np.exp(log_factor + log_ndtr(d1)) - np.exp(log_factor + log_ratio + log_ndtr(d2)), phi)
    return phi
