#!/usr/bin/env python
# coding: utf-8

# File Contains: Python code containing closed-form solutions for the valuation of European Options,
# American Options, Asian Options, Spread Options, Heat Rate Options, and Implied Volatility
#
# This document demonstrates a Python implementation of some option models described in books written by Davis
# Edwards: "Energy Trading and Investing", "Risk Management in Trading", "Energy Investing Demystified".

# import necessary libaries
import math
from collections import namedtuple

from scipy.special import log_ndtr, ndtr, owens_t


# This class contains the limits on inputs for GBS models
# It is not intended to be part of this module's public interface
class _GBS_Limits:
    # An GBS model will return an error if an out-of-bound input is input
    MAX32 = 2147483248.0

    MIN_T = 1.0 / 1000.0  # requires some time left before expiration
    MIN_X = 0.01
    MIN_FS = 0.01

    # Volatility smaller than 0.5% causes American Options calculations
    # to fail (Number to large errors).
    # GBS() should be OK with any positive number. Since vols less
    # than 0.5% are expected to be extremely rare, and most likely bad inputs,
    # _gbs() is assigned this limit too
    MIN_V = 0.005

    MAX_T = 100
    MAX_X = MAX32
    MAX_FS = MAX32

    # Asian Option limits
    # maximum TA is time to expiration for the option
    MIN_TA = 0

    # This model will work with higher values for b, r, and V. However, such values are extremely uncommon.
    # To catch some common errors, interest rates and volatility is capped to 200%
    # This reason for 2 (200%) is mostly to cause the library to throw an exceptions
    # if a value like 15% is entered as 15 rather than 0.15)
    MIN_b = -1
    MIN_r = -1

    MAX_b = 1
    MAX_r = 2
    MAX_V = 2


# This class defines the Exception that gets thrown when invalid input is placed into the GBS function
class GBS_InputError(Exception):
    def __init__(self, mismatch):
        Exception.__init__(self, mismatch)


# This class defines the Exception that gets thrown when there is a calculation error
class GBS_CalculationError(Exception):
    def __init__(self, mismatch):
        Exception.__init__(self, mismatch)


# ------------------------
# ## Model Implementation
# These functions encapsulate a generic version of the pricing formulas. They are primarily intended to be called by the
# other functions within this libary. The following functions will have a fixed interface so that they can be called
# directly for academic applicaitons that use the cost-of-carry (b) notation:
#
#     _gbs()                  A generalized European option model
#     _american_option()      A generalized American option model
#     _gbs_implied_vol()      A generalized European option implied vol calculator
#     _american_implied_vol() A generalized American option implied vol calculator
#
# The other functions in this libary are called by the four main functions and are not expected to be interface safe (the
# implementation and interface may change over time).

# ### Implementation: European Options
# These functions implement the generalized Black Scholes (GBS) formula for European options. The main function is _gbs().

# ------------------------------
# Density of the standard normal distribution
def _norm_pdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


# ------------------------------
# This function verifies that the Call/Put indicator is correctly entered
def _test_option_type(option_type):
    if (option_type != "c") and (option_type != "p"):
        raise GBS_InputError("Invalid Input option_type ({0}). Acceptable value are: c, p".format(option_type))


# ------------------------------
# This function makes sure inputs are OK
# It throws an exception if there is a failure
def _test_range(name, value, low, high):
    # "not (low <= value <= high)" also rejects NaN, which fails every comparison
    if not (low <= value <= high):
        raise GBS_InputError(
            "Invalid Input {0} = {1}. Acceptable range for inputs is {2} to {3}".format(name, value, low, high))


def _gbs_test_inputs(option_type, fs, x, t, r, b, v):
    _test_option_type(option_type)
    _test_range("Strike Price (X)", x, _GBS_Limits.MIN_X, _GBS_Limits.MAX_X)
    _test_range("Forward/Spot Price (FS)", fs, _GBS_Limits.MIN_FS, _GBS_Limits.MAX_FS)
    _test_range("Time (T)", t, _GBS_Limits.MIN_T, _GBS_Limits.MAX_T)
    _test_range("Cost of Carry (b)", b, _GBS_Limits.MIN_b, _GBS_Limits.MAX_b)
    _test_range("Risk Free Rate (r)", r, _GBS_Limits.MIN_r, _GBS_Limits.MAX_r)
    _test_range("Implied Volatility (V)", v, _GBS_Limits.MIN_V, _GBS_Limits.MAX_V)


# The primary function for calculating Generalized Black Scholes option prices and Greeks
# It is not intended to be part of this module's public interface

# Inputs: option_type = "p" or "c", fs = price of underlying, x = strike, t = time to expiration, r = risk free rate
#         b = cost of carry, v = implied volatility
# Outputs: value, delta, gamma, theta, vega, rho
#
# rho assumes that the cost of carry moves together with r, as it does when b = r - q.
# Models that hold b fixed (options on futures) use _with_fixed_carry_rho().
def _gbs(option_type, fs, x, t, r, b, v):
    _gbs_test_inputs(option_type, fs, x, t, r, b, v)
    return _gbs_unchecked(option_type, fs, x, t, r, b, v)


# _gbs() without the limits on inputs, for values that this library derived itself from checked inputs
def _gbs_unchecked(option_type, fs, x, t, r, b, v):
    # -----------
    # Create preliminary calculations
    t__sqrt = math.sqrt(t)
    d1 = (math.log(fs / x) + (b + (v * v) / 2) * t) / (v * t__sqrt)
    d2 = d1 - v * t__sqrt

    fs_pv = fs * math.exp((b - r) * t)
    x_pv = x * math.exp(-r * t)

    # The formulas for calls and puts differ only in signs
    sign = 1 if option_type == "c" else -1
    n_d1 = ndtr(sign * d1)
    n_d2 = ndtr(sign * d2)

    value = sign * (fs_pv * n_d1 - x_pv * n_d2)
    delta = sign * math.exp((b - r) * t) * n_d1
    gamma = math.exp((b - r) * t) * _norm_pdf(d1) / (fs * v * t__sqrt)
    theta = -(fs_pv * v * _norm_pdf(d1)) / (2 * t__sqrt) - sign * ((b - r) * fs_pv * n_d1 + r * x_pv * n_d2)
    vega = fs_pv * t__sqrt * _norm_pdf(d1)
    rho = sign * x_pv * t * n_d2

    return value, delta, gamma, theta, vega, rho


# With a fixed cost of carry, r only discounts the payoff of an European option, so rho is -t * value
def _with_fixed_carry_rho(gbs_output, t):
    value, delta, gamma, theta, vega, _ = gbs_output
    return value, delta, gamma, theta, vega, -t * value


# ### Implementation: American Options
# This section contains the code necessary to price American options. The main function is _american_option().
# The other functions are called from the main function.

# -----------
# Generalized American Option Pricer
# This is a wrapper to check inputs and route to the current "best" American option model
#
# fixed_carry selects what rho means: False if b moves together with r (b = r - q), True if b is held constant
def _american_option(option_type, fs, x, t, r, b, v, fixed_carry=False):
    _gbs_test_inputs(option_type, fs, x, t, r, b, v)

    # If early exercise is never optimal, this is an European option
    if (option_type == "c" and b >= r) or (option_type == "p" and r <= 0):
        output = _gbs_unchecked(option_type, fs, x, t, r, b, v)
        return _with_fixed_carry_rho(output, t) if fixed_carry else output

    return _american_with_greeks(_american_price, option_type, fs, x, t, r, b, v, fixed_carry)


# -----------
# Value of an American option, without Greeks and without checking inputs
def _american_price(option_type, fs, x, t, r, b, v):
    if option_type == "c":
        return _bjerksund_stensland_2002_price(fs, x, t, r, b, v)

    # Using the put-call transformation: P(FS, X, T, r, b, V) = C(X, FS, T, r-b, -b, V)
    #
    # This gives the value of the put only. The Greeks of the transformed call are not the Greeks of the put.
    return _bjerksund_stensland_2002_price(x, fs, t, r - b, -b, v)


# -----------
# Add Greeks to an American option model, using central differences of its value
def _american_with_greeks(price_fn, option_type, fs, x, t, r, b, v, fixed_carry=False):
    def price(fs=fs, t=t, r=r, b=b, v=v):
        return price_fn(option_type, fs, x, t, r, b, v)

    value = price()

    # Step sizes. The one for fs stays well inside one standard deviation of the
    # price at expiration, otherwise it would step over the curvature of short options
    d_fs = fs * min(0.001, 0.02 * v * math.sqrt(t))
    d_t = t * 0.001
    d_v = v * 0.001
    d_r = 0.0001

    up, down = price(fs=fs + d_fs), price(fs=fs - d_fs)
    delta = (up - down) / (2 * d_fs)
    gamma = (up - 2 * value + down) / d_fs ** 2
    theta = -(price(t=t + d_t) - price(t=t - d_t)) / (2 * d_t)
    vega = (price(v=v + d_v) - price(v=v - d_v)) / (2 * d_v)

    if fixed_carry:
        rho = (price(r=r + d_r) - price(r=r - d_r)) / (2 * d_r)
    else:
        rho = (price(r=r + d_r, b=b + d_r) - price(r=r - d_r, b=b - d_r)) / (2 * d_r)

    return value, delta, gamma, theta, vega, rho


# -----------
# American Call Option (Bjerksund Stensland 1993 approximation)
# The 2002 model has superseded this one. It is used for testing, and where the 2002 model overflows.
def _bjerksund_stensland_1993(fs, x, t, r, b, v):
    _gbs_test_inputs("c", fs, x, t, r, b, v)
    return _american_with_greeks(
        lambda option_type, *args: _bjerksund_stensland_1993_price(*args), "c", fs, x, t, r, b, v)


def _bjerksund_stensland_1993_price(fs, x, t, r, b, v):
    e_value = _gbs_unchecked("c", fs, x, t, r, b, v)[0]

    # if b >= r, it is never optimal to exercise before maturity
    # so we can return the GBS value
    if b >= r:
        return e_value

    # Intermediate Calculations
    beta, b_infinity, b_zero = _exercise_boundary(x, r, b, v)

    # h1 > 0 would put the exercise boundary below its value at expiration
    h1 = min(0, -(b * t + 2 * v * math.sqrt(t)) * (b_zero / (b_infinity - b_zero)))
    i = b_zero + (b_infinity - b_zero) * (1 - math.exp(h1))

    # Check for immediate exercise
    if fs >= i:
        return max(fs - x, e_value)

    # alpha = (i - x) * i ** (-beta), and fs ** beta, overflow for the large beta that a low volatility
    # gives, although their product does not. Combine them, using logarithms for the terms with phi.
    value = ((i - x) * (fs / i) ** beta
             + _phi(fs, t, 1, i, i, r, b, v)
             - _phi(fs, t, 1, x, i, r, b, v)
             - x * _phi(fs, t, 0, i, i, r, b, v)
             + x * _phi(fs, t, 0, x, i, r, b, v))
    if i > x:
        log_alpha = math.log(i - x) - beta * math.log(i)
        value -= _phi(fs, t, beta, i, i, r, b, v, log_scale=log_alpha)

    # The approximation can break down in boundary conditions
    # make sure the value is at least equal to the European value
    return max(value, e_value)


# -----------
# American Call Option (Bjerksund Stensland 2002 approximation)
def _bjerksund_stensland_2002(fs, x, t, r, b, v):
    return _american_option("c", fs, x, t, r, b, v)


def _bjerksund_stensland_2002_price(fs, x, t, r, b, v):
    # NumPy numbers overflow to infinity with a warning, Python floats raise the OverflowError that is handled below
    fs, x, t, r, b, v = map(float, (fs, x, t, r, b, v))

    # If b >= r, it is never optimal to exercise before maturity
    # so we can return the GBS value
    e_value = _gbs_unchecked("c", fs, x, t, r, b, v)[0]
    if b >= r:
        return e_value

    # At very low volatility the terms of this model are too large to represent.
    # The two models differ little there, and the 1993 model can be calculated in logarithms.
    try:
        value = _bjerksund_stensland_2002_formula(fs, x, t, r, b, v)
    except OverflowError:
        value = math.nan
    if not math.isfinite(value):
        return _bjerksund_stensland_1993_price(fs, x, t, r, b, v)

    # in boundary conditions, this approximation can break down
    # Make sure option value is greater than or equal to European value
    return max(value, e_value)


def _bjerksund_stensland_2002_formula(fs, x, t, r, b, v):
    # -----------
    # Create preliminary calculations
    t1 = 0.5 * (math.sqrt(5) - 1) * t
    t2 = t

    beta, b_infinity, b_zero = _exercise_boundary(x, r, b, v)

    h1 = -(b * t1 + 2 * v * math.sqrt(t1)) * ((x ** 2) / ((b_infinity - b_zero) * b_zero))
    h2 = -(b * t2 + 2 * v * math.sqrt(t2)) * ((x ** 2) / ((b_infinity - b_zero) * b_zero))

    i1 = b_zero + (b_infinity - b_zero) * (1 - math.exp(h1))
    i2 = b_zero + (b_infinity - b_zero) * (1 - math.exp(h2))

    # check for immediate exercise
    if fs >= i2:
        return fs - x

    alpha1 = (i1 - x) * (i1 ** (-beta))
    alpha2 = (i2 - x) * (i2 ** (-beta))

    # Perform the main calculation
    return (alpha2 * (fs ** beta)
            - alpha2 * _phi(fs, t1, beta, i2, i2, r, b, v)
            + _phi(fs, t1, 1, i2, i2, r, b, v)
            - _phi(fs, t1, 1, i1, i2, r, b, v)
            - x * _phi(fs, t1, 0, i2, i2, r, b, v)
            + x * _phi(fs, t1, 0, i1, i2, r, b, v)
            + alpha1 * _phi(fs, t1, beta, i1, i2, r, b, v)
            - alpha1 * _psi(fs, t2, beta, i1, i2, i1, t1, r, b, v)
            + _psi(fs, t2, 1, i1, i2, i1, t1, r, b, v)
            - _psi(fs, t2, 1, x, i2, i1, t1, r, b, v)
            - x * _psi(fs, t2, 0, i1, i2, i1, t1, r, b, v)
            + x * _psi(fs, t2, 0, x, i2, i1, t1, r, b, v))


# ---------------------------
# American Option Intermediate Calculations

# -----------
# Beta, and the prices that trigger early exercise with infinite (b_infinity) and with no (b_zero) time to expiration
def _exercise_boundary(x, r, b, v):
    v2 = v ** 2
    # forcing the inside of the sqrt to be a positive number
    beta = (0.5 - b / v2) + math.sqrt(abs(((b / v2 - 0.5) ** 2) + 2 * r / v2))
    b_infinity = (beta / (beta - 1)) * x
    b_zero = max(x, (r / (r - b)) * x)
    return beta, b_infinity, b_zero


# -----------
# The Psi() function used by _Bjerksund_Stensland_2002 model
def _psi(fs, t2, gamma, h, i2, i1, t1, r, b, v):
    vsqrt_t1 = v * math.sqrt(t1)
    vsqrt_t2 = v * math.sqrt(t2)

    bgamma_t1 = (b + (gamma - 0.5) * (v ** 2)) * t1
    bgamma_t2 = (b + (gamma - 0.5) * (v ** 2)) * t2

    d1 = (math.log(fs / i1) + bgamma_t1) / vsqrt_t1
    d3 = (math.log(fs / i1) - bgamma_t1) / vsqrt_t1

    d2 = (math.log((i2 ** 2) / (fs * i1)) + bgamma_t1) / vsqrt_t1
    d4 = (math.log((i2 ** 2) / (fs * i1)) - bgamma_t1) / vsqrt_t1

    e1 = (math.log(fs / h) + bgamma_t2) / vsqrt_t2
    e2 = (math.log((i2 ** 2) / (fs * h)) + bgamma_t2) / vsqrt_t2
    e3 = (math.log((i1 ** 2) / (fs * h)) + bgamma_t2) / vsqrt_t2
    e4 = (math.log((fs * (i1 ** 2)) / (h * (i2 ** 2))) + bgamma_t2) / vsqrt_t2

    tau = math.sqrt(t1 / t2)
    lambda1 = (-r + gamma * b + 0.5 * gamma * (gamma - 1) * (v ** 2))
    kappa = (2 * b) / (v ** 2) + (2 * gamma - 1)

    psi = math.exp(lambda1 * t2) * (fs ** gamma) * (_cbnd(-d1, -e1, tau)
                                                    - ((i2 / fs) ** kappa) * _cbnd(-d2, -e2, tau)
                                                    - ((i1 / fs) ** kappa) * _cbnd(-d3, -e3, -tau)
                                                    + ((i1 / i2) ** kappa) * _cbnd(-d4, -e4, -tau))
    return psi


# -----------
# The Phi() function used by _Bjerksund_Stensland_2002 model and the _Bjerksund_Stensland_1993 model
# The result is multiplied by exp(log_scale). Working in logarithms keeps large factors that cancel from overflowing.
def _phi(fs, t, gamma, h, i, r, b, v, log_scale=0):
    d1 = -(math.log(fs / h) + (b + (gamma - 0.5) * (v ** 2)) * t) / (v * math.sqrt(t))
    d2 = d1 - 2 * math.log(i / fs) / (v * math.sqrt(t))

    lambda1 = (-r + gamma * b + 0.5 * gamma * (gamma - 1) * (v ** 2))
    kappa = (2 * b) / (v ** 2) + (2 * gamma - 1)

    log_factor = log_scale + lambda1 * t + gamma * math.log(fs)
    return (math.exp(log_factor + log_ndtr(d1))
            - math.exp(log_factor + kappa * math.log(i / fs) + log_ndtr(d2)))


# -----------
# Cumulative Bivariate Normal Distribution
# Primarily called by Psi() function, part of the _Bjerksund_Stensland_2002 model
#
# Owen (1956) reduces the bivariate distribution to the T function that SciPy provides:
#     P(A < a, B < b) = (N(a) + N(b)) / 2 - T(a, (b - rho * a) / (a * s)) - T(b, (a - rho * b) / (b * s)) - d
# with s = sqrt(1 - rho^2) and d = 1/2 if a and b have opposite signs, otherwise 0. Requires -1 < rho < 1.
def _cbnd(a, b, rho):
    if a == 0 and b == 0:
        return 0.25 + math.asin(rho) / (2 * math.pi)

    s = math.sqrt((1 - rho) * (1 + rho))

    def t(h, k):
        # T(h, +/-infinity) in the limit h -> 0
        if h == 0:
            return math.copysign(0.25, k)
        return owens_t(h, (k - rho * h) / (h * s))

    same_sign = a * b > 0 or (a * b == 0 and a + b >= 0)
    return 0.5 * (ndtr(a) + ndtr(b)) - t(a, b) - t(b, a) - (0 if same_sign else 0.5)


# ### Implementation: Implied Vol
# This section implements implied volatility calculations. It contains 3 main models:
# 1. **At-the-Money approximation.** This is a very fast approximation for implied volatility. It is used
#    to estimate a starting point for the search functions.
# 2. **Newton-Raphson Search.** This is a fast implied volatility search that can be used when there is a
#    reliable estimate of Vega (i.e., European options)
# 3. **Bisection Search.** An implied volatility search (not quite as fast as a Newton search) that can be
#    used where there is no reliable Vega estimate (i.e., American options).
#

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
# This function is used to choose a starting point for the
# search functions (Newton and bisection searches).
# Corrado & Miller (1996). At the money, this is the formula of Brenner & Subrahmanyam (1988) and Feinstein (1988)
def _approx_implied_vol(option_type, fs, x, t, r, b, cp):
    _test_option_type(option_type)

    ebrt = math.exp((b - r) * t)
    ert = math.exp(-r * t)

    a = math.sqrt(2 * math.pi) / (fs * ebrt + x * ert)

    if option_type == "c":
        payoff = fs * ebrt - x * ert
    else:
        payoff = x * ert - fs * ebrt

    b = cp - payoff / 2
    c = (payoff ** 2) / math.pi

    # far from the money, b ** 2 - c can be negative
    v = (a * (b + math.sqrt(max(b ** 2 - c, 0)))) / math.sqrt(t)

    return v


# ----------
# Make sure that some volatility can explain the price of the option
#
# As volatility goes from zero to infinity, the value of an option goes from the lowest to the highest price that
# does not allow arbitrage. A price within the search precision of the lowest one fits a whole range of volatilities.
def _test_implied_vol_inputs(option_type, fs, x, t, r, b, cp, precision, american):
    # There is no volatility to check yet, so pass one that is valid
    _gbs_test_inputs(option_type, fs, x, t, r, b, _GBS_Limits.MIN_V)

    fs_pv = fs * math.exp((b - r) * t)
    x_pv = x * math.exp(-r * t)

    if option_type == "c":
        low, high = fs_pv - x_pv, fs_pv
        exercise, exercise_high = fs - x, fs
    else:
        low, high = x_pv - fs_pv, x_pv
        exercise, exercise_high = x - fs, x

    low = max(low, 0)
    if american:
        low = max(low, exercise)
        high = max(high, exercise_high)

    if not (low + precision < cp < high):
        raise GBS_CalculationError(
            "No implied volatility for an option price of {0}. The price must be between {1} and {2}".format(
                cp, low, high))


# ----------
# Find the Implied Volatility of an European (GBS) Option given a price
# using Newton-Raphson method for greater speed since Vega is available
def _gbs_implied_vol(option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100):
    _test_implied_vol_inputs(option_type, fs, x, t, r, b, cp, precision, american=False)
    return _newton_implied_vol(_gbs_unchecked, option_type, x, fs, t, b, r, cp, precision, max_steps)


# ----------
# Find the Implied Volatility of an American Option given a price
# Using bisection method since Vega is slow to calculate for Americans
def _american_implied_vol(option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100):
    _test_implied_vol_inputs(option_type, fs, x, t, r, b, cp, precision, american=True)
    return _bisection_implied_vol(_american_price, option_type, fs, x, t, r, b, cp, precision, max_steps)


# ----------
# Calculate Implied Volatility with a Newton Raphson search
# val_fn returns the value and the Greeks, like _gbs()
def _newton_implied_vol(val_fn, option_type, x, fs, t, b, r, cp, precision=.00001, max_steps=100):
    # Estimate starting Vol, making sure it is allowable range
    v = _approx_implied_vol(option_type, fs, x, t, r, b, cp)
    v = max(_GBS_Limits.MIN_V, v)
    v = min(_GBS_Limits.MAX_V, v)

    # Calculate the value at the estimated vol
    value, delta, gamma, theta, vega, rho = val_fn(option_type, fs, x, t, r, b, v)
    min_diff = abs(cp - value)

    # Newton-Raphson Search
    countr = 0
    while precision <= abs(cp - value) <= min_diff and countr < max_steps and vega > 0:

        v = v - (value - cp) / vega
        if (v > _GBS_Limits.MAX_V) or (v < _GBS_Limits.MIN_V):
            # Volatility out of bounds
            break

        value, delta, gamma, theta, vega, rho = val_fn(option_type, fs, x, t, r, b, v)
        min_diff = min(abs(cp - value), min_diff)

        # keep track of how many loops
        countr += 1

    # check if function converged and return a value
    if abs(cp - value) < precision and _GBS_Limits.MIN_V <= v <= _GBS_Limits.MAX_V:
        # the search function converged
        return v
    else:
        # if the search function didn't converge, try a bisection search
        return _bisection_implied_vol(lambda *args: val_fn(*args)[0], option_type, fs, x, t, r, b, cp, precision,
                                      max_steps)


# ----------
# Find the Implied Volatility using a Bisection search
# price_fn returns the value only, like _american_price()
def _bisection_implied_vol(price_fn, option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100):
    def price(v):
        return price_fn(option_type, fs, x, t, r, b, v)

    # Start at the approximation, making sure it is in the allowable range
    v_mid = _approx_implied_vol(option_type, fs, x, t, r, b, cp)
    v_mid = max(_GBS_Limits.MIN_V, v_mid)
    v_mid = min(_GBS_Limits.MAX_V, v_mid)

    # Estimate Upper and Lower bounds on volatility
    # The approximation is meant for options at the money. The result is usually within +/- 50% of it,
    # but not always, so extend the bounds to the entire allowed vol space if the price is outside of them
    v_low = max(_GBS_Limits.MIN_V, v_mid * .5)
    v_high = min(_GBS_Limits.MAX_V, v_mid * 1.5)
    cp_low = price(v_low)
    cp_high = price(v_high)
    if cp < cp_low:
        v_high, cp_high = v_low, cp_low
        v_low = _GBS_Limits.MIN_V
        cp_low = price(v_low)
        v_mid = (v_low + v_high) / 2
    elif cp > cp_high:
        v_low, cp_low = v_high, cp_high
        v_high = _GBS_Limits.MAX_V
        cp_high = price(v_high)
        v_mid = (v_low + v_high) / 2

    cp_mid = price(v_mid)
    current_step = 0

    # Narrow the bounds until correct price is found
    while (abs(cp - cp_mid) > precision) and (current_step < max_steps):
        current_step += 1

        if cp_mid < cp:
            v_low, cp_low = v_mid, cp_mid
        else:
            v_high, cp_high = v_mid, cp_mid

        # Interpolation is fast, but can leave one of the bounds in place and hardly move.
        # Taking the middle in turns makes sure that the search area gets smaller
        if current_step % 2 == 1 and cp_low < cp < cp_high:
            v_mid = v_low + (cp - cp_low) * (v_high - v_low) / (cp_high - cp_low)
        else:
            v_mid = (v_low + v_high) / 2

        cp_mid = price(v_mid)

    # return output
    diff = abs(cp - cp_mid)
    if diff <= precision:
        return v_mid
    else:
        raise GBS_CalculationError(
            "Implied Vol did not converge. Best Guess={0}, Price diff={1}, Required Precision={2}".format(v_mid, diff,
                                                                                                          precision))


# --------------------
# ### Public Interface for valuation functions
# This section encapsulates the functions that user will call to value certain options. These function primarily
# figure out the cost-of-carry term (b) and then call the generic version of the function (like _GBS() or _American).
# All of these functions return an array containg the premium and the greeks.

# This is the public interface for European Options
# Each call does a little bit of processing and then calls the calculations located in the _gbs module

# ---------------------------
# Black Scholes: stock Options (no dividend yield)
def black_scholes(option_type, fs, x, t, r, v):
    """ Generalized Black-Scholes formula for option pricing.

    In the traditional Black Scholes model, the option is based on common stock - an
    instrument that is traded at its present value. The stock price does not get present
    valued – it starts at its present value (a ‘spot price’) and drifts upwards over
    time at the risk free rate.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        v (float): Implied volatility of underlying asset.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    b = r
    return _gbs(option_type, fs, x, t, r, b, v)

# ---------------------------
# Merton Model: Stocks Index, stocks with a continuous dividend yields
def merton(option_type, fs, x, t, r, q, v):
    """Pricing stock options with continuous dividend yields.

    The Merton model is a variation of the Black Scholes model for assets that pay
    dividends to shareholders. Dividends reduce the value of the option because the
    option owner does not own the right to dividends until the option is exercised.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        q (float): Continuous yield of the underlying security.
        v (float): Implied volatility of underlying asset.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    b = r - q
    return _gbs(option_type, fs, x, t, r, b, v)


# ---------------------------
# Commodities
def black_76(option_type, fs, x, t, r, v):
    """Commodity option pricing.

    The Black 76 model is for an option where the underlying commodity is traded
    based on a future price rather than a spot price. Instead of dealing with a
    spot price that drifts upwards at the risk free rate, this model deals with
    a forward price that needs to be present valued.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        v (float): Implied volatility of underlying asset.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    b = 0
    return _with_fixed_carry_rho(_gbs(option_type, fs, x, t, r, b, v), t)


# ---------------------------
# FX Options
def garman_kohlhagen(option_type, fs, x, t, r, rf, v):
    """Foreign Exchange (FX) option pricing.

    The Garman Kohlhagen model is used to value foreign exchange (FX) options. In the
    Garman Kohlhagen model, each currency in the currency pair is discounted based on
    its own interest rate.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        rf (float): Risk free rate of the foreign currency.
        v (float): Implied volatility of underlying asset.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    b = r - rf
    return _gbs(option_type, fs, x, t, r, b, v)


# ---------------------------
# Average Price option on commodities
def asian_76(option_type, fs, x, t, t_a, r, v):
    """Pricing function for average price options on commodities.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        t_a (float): The time to the start of the averaging period (measured in years).
        r (float): Risk free rate.
        v (float): Implied volatility of underlying asset.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year. Both t and t_a get smaller.
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    # Approximation to value Asian options on commodities
    b = 0
    _gbs_test_inputs(option_type, fs, x, t, r, b, v)
    _test_range("Averaging Time (TA)", t_a, _GBS_Limits.MIN_TA, t)

    # Approximate the volatility. The textbook formula is v_a = sqrt(log(m) / t) with
    #     m = 2 * (exp(v^2 * t) - exp(v^2 * t_a) * (1 + v^2 * (t - t_a))) / (v^4 * (t - t_a)^2)
    # With d = v^2 * (t - t_a), this is the same as
    #     log(m) = v^2 * t_a + log(2 * (exp(d) - 1 - d) / d^2)
    # The last logarithm is that of a growth factor, which loses all precision for a small d. Use its power series there:
    # 1 + 2d/3! + 2d^2/4! + ... Without an averaging period d = 0, and v_a = v
    d = (v ** 2) * (t - t_a)
    if d < 1:
        growth_minus_1 = 0
        growth_slope = 0  # derivative of the growth factor w.r.t. d
        coefficient = 1
        power = 1
        for n in range(1, 21):
            coefficient /= n + 2
            growth_slope += n * coefficient * power
            power *= d
            growth_minus_1 += coefficient * power
        growth = 1 + growth_minus_1
        log_growth = math.log1p(growth_minus_1)
    else:
        growth = 2 * (math.expm1(d) - d) / d ** 2
        growth_slope = 2 * (math.expm1(d) / d ** 2 - growth / d)
        log_growth = math.log(growth)
    v_a = math.sqrt(((v ** 2) * t_a + log_growth) / t)

    # Have the GBS function do the calculation. Averaging can take v_a below the limit for v
    value, delta, gamma, theta, vega, rho = _with_fixed_carry_rho(
        _gbs_unchecked(option_type, fs, x, t, r, b, v_a), t)

    # These are the theta and vega for a constant v_a, but v_a depends on v, and on time.
    # As time passes, t and t_a get smaller together, so that t - t_a and d stay the same
    theta -= vega * (v ** 2 - v_a ** 2) / (2 * v_a * t)
    vega *= v * (t_a + (t - t_a) * growth_slope / growth) / (v_a * t)

    return value, delta, gamma, theta, vega, rho


# ---------------------------
# Spread Option formula
def kirks_76(option_type, f1, f2, x, t, r, v1, v2, corr):
    """Spread option calculation (Kirk's Approximation).

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        f1 (float): Price of first underlying asset.
        f2 (float): Price of second underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        v1 (float): Implied volatility of the first asset.
        v2 (float): Implied volatility of the second asset.
        corr (float): The correlation between the price of asset 1 and the price of asset 2.

    Returns:
        value (float): Price of the option.
        delta, gamma, theta, vega, rho (float): Always NaN, because a spread option has a delta, gamma and vega
            for each asset. Use kirks_76_greeks() to get them.
    """
    if not (f2 + x > 0):
        raise GBS_InputError("Invalid Input. F2 + X must be positive, F2 = {0} and X = {1}".format(f2, x))
    _test_range("Correlation (corr)", corr, -1, 1)

    # create the modifications to the GBS formula to handle spread options
    b = 0
    fs = f1 / (f2 + x)
    f_temp = f2 / (f2 + x)
    v = math.sqrt((v1 ** 2) + ((v2 * f_temp) ** 2) - (2 * corr * v1 * v2 * f_temp))
    my_values = _gbs(option_type, fs, 1.0, t, r, b, v)

    # The Greeks of the ratio are not those of the spread. Return NaN, since 0 would mean that there is no risk
    nan = float("nan")
    return my_values[0] * (f2 + x), nan, nan, nan, nan, nan


SpreadGreeks = namedtuple("SpreadGreeks", [
    "value", "delta_f1", "delta_f2", "gamma_f1", "gamma_f2", "gamma_cross", "theta", "vega_v1", "vega_v2", "rho",
    "corr_sensitivity"])


# ---------------------------
# Spread Option Greeks
def kirks_76_greeks(option_type, f1, f2, x, t, r, v1, v2, corr):
    """Value and Greeks of a spread option (Kirk's Approximation).

    These are the exact derivatives of the value that kirks_76() returns.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        f1 (float): Price of first underlying asset.
        f2 (float): Price of second underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        v1 (float): Implied volatility of the first asset.
        v2 (float): Implied volatility of the second asset.
        corr (float): The correlation between the price of asset 1 and the price of asset 2.

    Returns:
        A named tuple with
        value (float): Price of the option.
        delta_f1 (float): First derivative of value w.r.t. price of the first asset.
        delta_f2 (float): First derivative of value w.r.t. price of the second asset.
        gamma_f1 (float): Second derivative of value w.r.t. price of the first asset.
        gamma_f2 (float): Second derivative of value w.r.t. price of the second asset.
        gamma_cross (float): Derivative of delta_f1 w.r.t. price of the second asset, and of delta_f2 w.r.t. the first.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega_v1 (float): First derivative of value w.r.t. implied volatility of the first asset.
        vega_v2 (float): First derivative of value w.r.t. implied volatility of the second asset.
        rho (float): First derivative of value w.r.t. risk free rates.
        corr_sensitivity (float): First derivative of value w.r.t. the correlation.
    """
    # This also checks the inputs
    value = kirks_76(option_type, f1, f2, x, t, r, v1, v2, corr)[0]

    # The model is Black 76 for asset 1, with a strike k and a volatility v that both depend on asset 2:
    #     k = f2 + x,  v = sqrt(v1^2 - 2 * corr * v1 * v2 * w + v2^2 * w^2),  w = f2 / k
    # So get the derivatives of Black 76, and then apply the chain rule
    k = f2 + x
    w = f2 / k
    v = math.sqrt(v1 ** 2 - 2 * corr * v1 * v2 * w + (v2 * w) ** 2)

    _, delta, gamma, theta, vega, gbs_rho = _gbs_unchecked(option_type, f1, k, t, r, 0, v)
    d1 = (math.log(f1 / k) + v * v / 2 * t) / (v * math.sqrt(t))
    d2 = d1 - v * math.sqrt(t)

    # Derivatives of Black 76 that _gbs() does not return. The rho of _gbs() contains the one w.r.t. the strike
    value_k = -gbs_rho / (t * k)
    value_fk = -gamma * f1 / k
    value_kk = gamma * (f1 / k) ** 2
    value_fv = -vega * d2 / (f1 * v * math.sqrt(t))
    value_kv = vega * d1 / (k * v * math.sqrt(t))
    value_vv = vega * d1 * d2 / v

    # Derivatives of v, first w.r.t. w and then w.r.t. f2
    v_w = (v2 ** 2 * w - corr * v1 * v2) / v
    v_ww = (v2 ** 2 - v_w ** 2) / v
    w_f2 = x / k ** 2
    v_f2 = v_w * w_f2
    v_f2f2 = v_ww * w_f2 ** 2 - v_w * 2 * w_f2 / k

    return SpreadGreeks(
        value=value,
        delta_f1=delta,
        delta_f2=value_k + vega * v_f2,
        gamma_f1=gamma,
        gamma_f2=value_kk + 2 * value_kv * v_f2 + value_vv * v_f2 ** 2 + vega * v_f2f2,
        gamma_cross=value_fk + value_fv * v_f2,
        theta=theta,
        vega_v1=vega * (v1 - corr * v2 * w) / v,
        vega_v2=vega * (v2 * w - corr * v1) * w / v,
        rho=-t * value,
        corr_sensitivity=-vega * v1 * v2 * w / v)


# ---------------------------
# American Options
def american(option_type, fs, x, t, r, q, v):
    """Pricing function for American-style options.

    Price American-style options using the Bjerksund-Stensland (2002) closed-form
    approximation. The Greeks are finite differences of that price.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        q (float): Dividend payment. Set q=0 for non-dividend paying options.
        v (float): Implied volatility.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    b = r - q
    return _american_option(option_type, fs, x, t, r, b, v)


# ---------------------------
# Commodities
def american_76(option_type, fs, x, t, r, v):
    """Pricing function for American-style options on commodities.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        v (float): Implied volatility.

    Returns:
        value (float): Price of the option.
        delta (float): First derivative of value with respect to price of underlying.
        gamma (float): Second derivative of value w.r.t price of underlying.
        theta (float): Change of value as time passes, per year (minus the derivative w.r.t. t).
        vega (float): First derivative of value w.r.t. implied volatility.
        rho (float): First derivative of value w.r.t. risk free rates.
    """
    b = 0
    return _american_option(option_type, fs, x, t, r, b, v, fixed_carry=True)


# ### Public Interface for implied Volatility Functions

def euro_implied_vol(option_type, fs, x, t, r, q, cp):
    """Implied volatility calculator for European options.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        q (float): Dividend payment. Set q=0 for non-dividend paying options.
        cp (float): The price of the call or put observed in the market.

    Returns:
        value (float): Implied volatility.
    """
    b = r - q
    return _gbs_implied_vol(option_type, fs, x, t, r, b, cp)


def euro_implied_vol_76(option_type, fs, x, t, r, cp):
    """Implied volatility calculator for European commodity options.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        cp (float): The price of the call or put observed in the market.

    Returns:
        value (float): Implied volatility.
    """
    b = 0
    return _gbs_implied_vol(option_type, fs, x, t, r, b, cp)


def amer_implied_vol(option_type, fs, x, t, r, q, cp):
    """Implied volatility calculator for American options.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        q (float): Dividend payment. Set q=0 for non-dividend paying options.
        cp (float): The price of the call or put observed in the market.

    Returns:
        value (float): Implied volatility.
    """
    b = r - q
    return _american_implied_vol(option_type, fs, x, t, r, b, cp)


def amer_implied_vol_76(option_type, fs, x, t, r, cp):
    """Implied volatility calculator for American commodity options.

    Args:
        option_type (str): Type of the option. "p" for put and "c" for call options.
        fs (float): Price of underlying asset.
        x (float): Strike price.
        t (float): Time to expiration in years. 1 for one year, 0.5 for 6 months.
        r (float): Risk free rate.
        cp (float): The price of the call or put observed in the market.

    Returns:
        value (float): Implied volatility.
    """
    b = 0
    return _american_implied_vol(option_type, fs, x, t, r, b, cp)
