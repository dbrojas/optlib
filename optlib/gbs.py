#!/usr/bin/env python
# coding: utf-8

# File Contains: Python code containing closed-form solutions for the valuation of European Options,
# American Options, Asian Options, Spread Options, Heat Rate Options, and Implied Volatility
#
# This document demonstrates a Python implementation of some option models described in books written by Davis
# Edwards: "Energy Trading and Investing", "Risk Management in Trading", "Energy Investing Demystified".

# import necessary libaries
import logging
import math
import os
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np
from scipy.special import log_ndtr, ndtr

logger = logging.getLogger(__name__)

# Large arrays are calculated with this many threads. Set it to 1 to use a single one, for example
# in a program that already runs several calculations at the same time
MAX_THREADS = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)

# Rows that are calculated together. The first number keeps them in the cache of the processor. Threads need more rows.
# With short calculations, they spend their time on waiting for each other (for the lock of the Python interpreter)
_CHUNK = 4096
_THREAD_CHUNK = 65536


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
# ## Numbers and arrays
#
# Every model has one implementation, that calculates many options (rows) at once. It is called a kernel here. A kernel
# takes the sign of the option type (1 for calls and -1 for puts) and one array of numbers per input, all with the same
# length. It returns a list with one array per output, and None or an array with the reason why each row failed (see
# _Failure; 0 if it did not).
#
# _run() is between the public functions and the kernels. It checks the inputs, so that the kernels do not have to:
#     - If all inputs are single numbers, it returns single numbers, and raises an exception if the option is invalid.
#     - If any input is an array, it returns arrays. Rows that fail are NaN, and are reported with the logging module:
#       one WARNING per call that counts them by reason, and a DEBUG message for each row.

# A failure that only a kernel can detect. message is a function of the inputs of the row
_Failure = namedtuple("_Failure", ["summary", "message"])


_IS_NAN = 1000


# checks is a function of the inputs. It returns a list of (name, value, lowest and highest valid value)
def _run(model, kernel, checks, option_type, inputs, outputs=6, failures=(), rows_per_option=1, **constants):
    inputs = [np.asarray(value) for value in inputs]
    option_type = np.asarray(option_type)
    if option_type.dtype.kind != "U":
        option_type = option_type.astype(str)

    shape = np.broadcast(option_type, *inputs).shape
    size = math.prod(shape)
    # Broadcasting does not copy the data. Neither does reshape, unless there are several dimensions
    option_type, *inputs = [np.broadcast_to(value, shape).reshape(-1) for value in (option_type, *inputs)]

    results = np.empty((outputs, size))

    # Why each row failed. 0 if it did not, 1 for the option type, and then the checks in their order, followed by the
    # failures of the kernel. _IS_NAN is added if the value that was checked is NaN
    reasons = np.zeros(size, dtype=np.int16)

    def calculate(rows):
        columns = [np.array(value[rows], dtype=float) for value in inputs]
        sign = np.where(option_type[rows] == "c", 1.0, np.where(option_type[rows] == "p", -1.0, 0.0))
        reason = np.where(sign == 0, 1, 0)

        # Dividing by zero and the like only happens in rows that fail, or that are replaced later
        with np.errstate(all="ignore"):
            limits = checks(*columns)
            for number, (_, value, low, high) in enumerate(limits, start=2):
                valid = (value >= low) & (value <= high)
                if not valid.all():
                    invalid = np.where(np.isnan(value), number + _IS_NAN, number)
                    reason = np.where(valid | (reason != 0), reason, invalid)

            valid = reason == 0
            if valid.all():
                result, failed = kernel(sign, *columns, **constants)
                for output, values in zip(results, result):
                    output[rows] = values
                if failed is not None:
                    reason = np.where(failed, failed + 1 + len(limits), 0)
            elif valid.any():
                result, failed = kernel(sign[valid], *[column[valid] for column in columns], **constants)
                for output, values in zip(results, result):
                    part = output[rows]
                    part[valid] = values
                if failed is not None:
                    reason[valid] = np.where(failed, failed + 1 + len(limits), 0)
        reasons[rows] = reason

    threads = min(MAX_THREADS, math.ceil(size * rows_per_option / _THREAD_CHUNK))
    chunk = max(1, (_THREAD_CHUNK if threads > 1 else _CHUNK) // rows_per_option)
    chunks = [slice(start, start + chunk) for start in range(0, size, chunk)]
    if threads > 1:
        with ThreadPoolExecutor(threads) as pool:
            list(pool.map(calculate, chunks))
    else:
        for rows in chunks:
            calculate(rows)

    failed = np.flatnonzero(reasons)
    if failed.size:
        _report(model, checks, failures, option_type, inputs, shape, reasons, failed)
        results[:, failed] = np.nan

    if shape == ():
        return tuple(results[:, 0].tolist())
    return tuple(output.reshape(shape) for output in results)


# Raise an exception for a single option, or log the rows of an array that failed
def _report(model, checks, failures, option_type, inputs, shape, reasons, failed):
    columns = [np.array(value[failed], dtype=float) for value in inputs]
    with np.errstate(all="ignore"):
        limits = checks(*columns)
    names = ["option_type"] + [name for name, _, _, _ in limits]

    def summary(reason):
        if reason > _IS_NAN:
            return "with NaN for {0}".format(names[reason - _IS_NAN - 1])
        if reason > len(names):
            return failures[reason - len(names) - 1].summary
        return "with an invalid {0}".format(names[reason - 1])

    def message(i):
        reason = reasons[failed[i]] % _IS_NAN
        if reason == 1:
            return "Invalid Input option_type ({0}). Acceptable value are: c, p".format(option_type[failed[i]])
        if reason > len(names):
            return failures[reason - len(names) - 1].message(option_type[failed[i]], *[column[i] for column in columns])
        name, *numbers = limits[reason - 2]
        value, low, high = [np.broadcast_to(number, failed.shape)[i] for number in numbers]
        return "Invalid Input {0} = {1}. Acceptable range for inputs is {2} to {3}".format(name, value, low, high)

    if shape == ():
        raise (GBS_CalculationError if reasons[0] % _IS_NAN > len(names) else GBS_InputError)(message(0))

    counts = sorted(zip(*np.unique(reasons[failed], return_counts=True)), key=lambda pair: -pair[1])
    logger.warning("%s: %s of %s rows failed, their results are NaN: %s", model, format(failed.size, ","),
                   format(reasons.size, ","),
                   ", ".join("{0:,} {1}".format(count, summary(reason)) for reason, count in counts))
    if logger.isEnabledFor(logging.DEBUG):
        for i, row in enumerate(failed):
            position = row if len(shape) == 1 else tuple(int(index) for index in np.unravel_index(row, shape))
            logger.debug("%s: row %s: %s", model, position, message(i))


# The limits on the inputs that the models have in common
def _gbs_checks(fs, x, t, r, b, v):
    return _contract_checks(fs, x, t, r, b) + [("Implied Volatility (V)", v, _GBS_Limits.MIN_V, _GBS_Limits.MAX_V)]


def _contract_checks(fs, x, t, r, b, *_):
    return [("Strike Price (X)", x, _GBS_Limits.MIN_X, _GBS_Limits.MAX_X),
            ("Forward/Spot Price (FS)", fs, _GBS_Limits.MIN_FS, _GBS_Limits.MAX_FS),
            ("Time (T)", t, _GBS_Limits.MIN_T, _GBS_Limits.MAX_T),
            ("Cost of Carry (b)", b, _GBS_Limits.MIN_b, _GBS_Limits.MAX_b),
            ("Risk Free Rate (r)", r, _GBS_Limits.MIN_r, _GBS_Limits.MAX_r)]


# Difference of two inputs that can be numbers, lists or arrays
def _subtract(a, b):
    return np.subtract(np.asarray(a, dtype=float), np.asarray(b, dtype=float))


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
# The other functions in this libary are called by the four main functions and are not expected to be interface safe
# (the implementation and interface may change over time).

# ### Implementation: European Options
# These functions implement the generalized Black Scholes (GBS) formula for European options. The main function is
# _gbs().

# Inputs: option_type = "p" or "c", fs = price of underlying, x = strike, t = time to expiration, r = risk free rate
#         b = cost of carry, v = implied volatility
# Outputs: value, delta, gamma, theta, vega, rho
#
# rho assumes that the cost of carry moves together with r, as it does when b = r - q.
# Models that hold b fixed (options on futures) set fixed_carry
def _gbs(option_type, fs, x, t, r, b, v, model="_gbs", fixed_carry=False):
    return _run(model, _gbs_kernel, _gbs_checks, option_type, (fs, x, t, r, b, v), fixed_carry=fixed_carry)


def _gbs_kernel(sign, fs, x, t, r, b, v, fixed_carry=False):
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
    density = _norm_pdf(d1)

    value = sign * (fs_pv * n_d1 - x_pv * n_d2)
    delta = sign * carry * n_d1
    gamma = carry * density / (fs * vsqrt_t)
    theta = -(fs_pv * v * density) / (2 * np.sqrt(t)) - sign * ((b - r) * fs_pv * n_d1 + r * x_pv * n_d2)
    vega = fs_pv * np.sqrt(t) * density
    # With a fixed cost of carry, r only discounts the payoff
    rho = -t * value if fixed_carry else sign * x_pv * t * n_d2

    return [value, delta, gamma, theta, vega, rho], None


# Only the value of an European option
def _gbs_value(sign, fs, x, t, r, b, v):
    vsqrt_t = v * np.sqrt(t)
    d1 = (np.log(fs / x) + (b + (v * v) / 2) * t) / vsqrt_t
    return sign * (fs * np.exp((b - r) * t) * ndtr(sign * d1) - x * np.exp(-r * t) * ndtr(sign * (d1 - vsqrt_t)))


# Density of the standard normal distribution
def _norm_pdf(x):
    return np.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


# ### Implementation: American Options
# This section contains the code necessary to price American options. The main function is _american_option().
# The other functions are called from the main function.

# -----------
# Generalized American Option Pricer
#
# fixed_carry selects what rho means: False if b moves together with r (b = r - q), True if b is held constant
def _american_option(option_type, fs, x, t, r, b, v, model="_american_option", fixed_carry=False):
    return _run(model, _american_kernel, _gbs_checks, option_type, (fs, x, t, r, b, v), rows_per_option=9,
                fixed_carry=fixed_carry)


# The value, and the Greeks as central differences of the value
def _american_kernel(sign, fs, x, t, r, b, v, fixed_carry=False):
    # If early exercise is never optimal, this is an European option
    early = np.where(sign > 0, b < r, r > 0)
    if not early.all():
        result, _ = _gbs_kernel(sign, fs, x, t, r, b, v, fixed_carry)
        if early.any():
            differences, _ = _american_kernel(*[column[early] for column in (sign, fs, x, t, r, b, v)], fixed_carry)
            for output, values in zip(result, differences):
                output[early] = values
        return result, None

    # Step sizes. The one for fs stays well inside one standard deviation of the
    # price at expiration, otherwise it would step over the curvature of short options
    d_fs = fs * np.minimum(0.001, 0.02 * v * np.sqrt(t))
    d_t = t * 0.001
    d_v = v * 0.001
    d_r = 0.0001
    d_b = 0 if fixed_carry else d_r

    # Calculate all nine values that this needs in one step
    values = _american_value(np.tile(sign, 9),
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
            (r_up - r_down) / (2 * d_r)], None


# -----------
# Value of an American option
def _american_value(sign, fs, x, t, r, b, v):
    # Using the put-call transformation: P(FS, X, T, r, b, V) = C(X, FS, T, r-b, -b, V)
    # This gives the value of the put only. The Greeks of the transformed call are not the Greeks of the put.
    put = sign < 0
    fs, x = np.where(put, x, fs), np.where(put, fs, x)
    r, b = np.where(put, r - b, r), np.where(put, -b, b)

    value = _gbs_value(1, fs, x, t, r, b, v)

    # If b >= r, it is never optimal to exercise a call before maturity, so its value is the GBS value
    early = np.flatnonzero(b < r)
    if early.size:
        columns = [column[early] for column in (fs, x, t, r, b, v)]
        american = _bjerksund_stensland_2002(*columns)

        # At very low volatility the terms of this model are too large to represent, and the result is not a number.
        # The two models differ little there, and the 1993 model can be calculated in logarithms.
        overflow = np.flatnonzero(~np.isfinite(american))
        if overflow.size:
            american[overflow] = _bjerksund_stensland_1993(*[column[overflow] for column in columns])

        # in boundary conditions, these approximations can break down
        # Make sure option value is greater than or equal to European value
        value[early] = np.maximum(value[early], american)
    return value


# -----------
# American Call Option (Bjerksund Stensland 1993 approximation), for b < r
# The 2002 model has superseded this one. It is used for testing, and where the 2002 model overflows.
def _bjerksund_stensland_1993(fs, x, t, r, b, v):
    beta, b_infinity, b_zero = _exercise_boundary(x, r, b, v)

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
_FIRST_PERIOD = 0.5 * (math.sqrt(5) - 1)


def _bjerksund_stensland_2002(fs, x, t, r, b, v):
    # -----------
    # Create preliminary calculations
    t1 = _FIRST_PERIOD * t
    t2 = t

    beta, b_infinity, b_zero = _exercise_boundary(x, r, b, v)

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
    psi1_i1, psi1_x = _psi(fs, t2, 1, np.stack((i1, x)), i2, i1, _FIRST_PERIOD, r, b, v)
    psi0_i1, psi0_x = _psi(fs, t2, 0, np.stack((i1, x)), i2, i1, _FIRST_PERIOD, r, b, v)

    # Perform the main calculation
    value = (alpha2 * (fs / i2) ** beta
             - alpha2 * _phi(fs, t1, beta, i2, i2, r, b, v, log_power2)
             + phi1_i2
             - phi1_i1
             - x * phi0_i2
             + x * phi0_i1
             + alpha1 * _phi(fs, t1, beta, i1, i2, r, b, v, log_power1)
             - alpha1 * _psi(fs, t2, beta, i1, i2, i1, _FIRST_PERIOD, r, b, v, log_power1)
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
def _exercise_boundary(x, r, b, v):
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
        _cbnd(-d1, -e1, tau)
        - np.exp(kappa * (log_i2 - log_fs)) * _cbnd(-d2, -e2, tau)
        - np.exp(kappa * (log_i1 - log_fs)) * _cbnd(-d3, -e3, -tau)
        + np.exp(kappa * (log_i1 - log_i2)) * _cbnd(-d4, -e4, -tau))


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


# -----------
# Cumulative Bivariate Normal Distribution
# Primarily called by Psi() function, part of the _Bjerksund_Stensland_2002 model
#
# rho is a single number. With asin(rho) as the angle A, the distribution is (Drezner and Wesolowsky, 1990)
#     P(X < a, Y < b) = N(a) * N(b) + integral from 0 to A of f(z) dz
#     f(z) = exp(-(a^2 + b^2 - 2ab * sin(z)) / (2 * cos(z)^2)) / (2 * pi)
# Gauss-Legendre quadrature replaces the integral by a sum over fixed angles z. The exponent is a sum of two products,
# of (a^2 + b^2) and of ab with a number that only depends on z. So for many rows, it is a multiplication of matrices.
#
# The sum has a small error relative to the result, also if that is as small as 1e-20. This is important, because Psi()
# multiplies it by large numbers. Methods that only have a small absolute error give wrong Greeks at low volatility.
# More than 14 angles do not change the values of American options. A rho closer to +/- 1 than about 0.8 needs more.
def _cbnd(a, b, rho):
    factors, weights = _cbnd_quadrature(rho)
    product = np.asarray(a * b)
    terms = np.empty((product.size, 2))
    terms[:, 0] = np.ravel(a * a + b * b)
    terms[:, 1] = np.ravel(product)

    # The library behind @ starts threads for larger matrices, which gets slow if this already runs in one
    integral = np.empty(product.size)
    memory = np.empty((min(product.size, _CHUNK), len(weights)))
    for start in range(0, product.size, _CHUNK):
        rows = slice(start, start + _CHUNK)
        exponents = np.matmul(terms[rows], factors, out=memory[:product.size - start])
        integral[rows] = np.exp(exponents, out=exponents) @ weights
    return ndtr(a) * ndtr(b) + integral.reshape(product.shape)


@lru_cache(maxsize=None)
def _cbnd_quadrature(rho):
    nodes, weights = np.polynomial.legendre.leggauss(14)
    angles = (nodes + 1) / 2 * math.asin(rho)
    factors = np.stack((-0.5 / np.cos(angles) ** 2, np.sin(angles) / np.cos(angles) ** 2))
    return factors, weights / 2 * math.asin(rho) / (2 * math.pi)


# ### Implementation: Implied Vol
# This section implements implied volatility calculations:
# 1. **Approximation.** This is a very fast approximation for implied volatility. It is used to estimate a starting
#    point for the search.
# 2. **Search.** All rows take a step at the same time, until each of them reaches the price. For European options this
#    is a Newton-Raphson search, that uses Vega. For American options Vega is slow to calculate, so this is a secant
#    search, that uses the last two steps. Both stay inside bounds that contain the result, and that get closer.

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
def _gbs_implied_vol(option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100, model="_gbs_implied_vol"):
    return _implied_vol(model, False, option_type, fs, x, t, r, b, cp, precision, max_steps)


# ----------
# Find the Implied Volatility of an American Option given a price
def _american_implied_vol(option_type, fs, x, t, r, b, cp, precision=.00001, max_steps=100,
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

    failures = (_Failure("with NaN for the option price", no_volatility),
                _Failure("with a price that no volatility explains", no_volatility),
                _Failure("that did not converge", not_converged))
    return _run(model, _implied_vol_kernel, _contract_checks, option_type, (fs, x, t, r, b, cp), outputs=1,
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
    v = np.clip(_approx_implied_vol(sign, fs, x, t, r, b, cp), _GBS_Limits.MIN_V, _GBS_Limits.MAX_V)
    v_low = np.full(v.shape, _GBS_Limits.MIN_V)
    v_high = np.full(v.shape, _GBS_Limits.MAX_V)
    last_v = last_difference = None

    for step in range(max_steps + 1):
        if american:
            difference = _american_value(sign, fs, x, t, r, b, v) - cp
            if step == 0:
                # Vega of the European option is close enough for the first step
                slope = _gbs_kernel(sign, fs, x, t, r, b, v)[0][4]
            else:
                slope = (difference - last_difference) / (v - last_v)
        else:
            value, _, _, _, slope, _ = _gbs_kernel(sign, fs, x, t, r, b, v)[0]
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


# --------------------
# ### Public Interface for valuation functions
# This section encapsulates the functions that user will call to value certain options. These function primarily
# figure out the cost-of-carry term (b) and then call the generic version of the function (like _GBS() or _American).
# All of these functions return the premium and the greeks.
#
# Every argument can be a number or an array (or a list, or a pandas column). With arrays, the functions calculate one
# option per row, and return arrays. Rows that fail are NaN, and are reported by a warning of the logging module. With
# only numbers, the functions return numbers, and raise an exception if they fail.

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
    return _gbs(option_type, fs, x, t, r, r, v, model="black_scholes")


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
    return _gbs(option_type, fs, x, t, r, _subtract(r, q), v, model="merton")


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
    return _gbs(option_type, fs, x, t, r, 0, v, model="black_76", fixed_carry=True)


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
    return _gbs(option_type, fs, x, t, r, _subtract(r, rf), v, model="garman_kohlhagen")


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
    return _run("asian_76", _asian_kernel, _asian_checks, option_type, (fs, x, t, t_a, r, v))


def _asian_checks(fs, x, t, t_a, r, v):
    return _gbs_checks(fs, x, t, r, np.zeros_like(r), v) + [("Averaging Time (TA)", t_a, _GBS_Limits.MIN_TA, t)]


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
    (value, delta, gamma, theta, vega, rho), _ = _gbs_kernel(sign, fs, x, t, r, b, v_a, fixed_carry=True)

    # These are the theta and vega for a constant v_a, but v_a depends on v, and on time.
    # As time passes, t and t_a get smaller together, so that t - t_a and d stay the same
    theta = theta - vega * (v ** 2 - v_a ** 2) / (2 * v_a * t)
    vega = vega * v * (t_a + (t - t_a) * growth_slope / growth) / (v_a * t)

    return [value, delta, gamma, theta, vega, rho], None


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
    value, = _run("kirks_76", _kirks_kernel, _kirks_checks, option_type, (f1, f2, x, t, r, v1, v2, corr), outputs=1)
    nan = value * math.nan
    return value, nan, nan, nan, nan, nan


# The volatility of f1 / (f2 + x) in the approximation of Kirk
def _kirks_volatility(f2, x, v1, v2, corr):
    f_temp = f2 / (f2 + x)
    return np.sqrt((v1 ** 2) + ((v2 * f_temp) ** 2) - (2 * corr * v1 * v2 * f_temp))


def _kirks_checks(f1, f2, x, t, r, v1, v2, corr):
    return [("F2 + X", f2 + x, 1e-300, math.inf),
            ("Correlation (corr)", corr, -1, 1),
            ("F1 / (F2 + X)", f1 / (f2 + x), _GBS_Limits.MIN_FS, _GBS_Limits.MAX_FS),
            ("Time (T)", t, _GBS_Limits.MIN_T, _GBS_Limits.MAX_T),
            ("Risk Free Rate (r)", r, _GBS_Limits.MIN_r, _GBS_Limits.MAX_r),
            ("Implied Volatility of F1 / (F2 + X)", _kirks_volatility(f2, x, v1, v2, corr), _GBS_Limits.MIN_V,
             _GBS_Limits.MAX_V)]


def _kirks_kernel(sign, f1, f2, x, t, r, v1, v2, corr):
    # The modifications to the GBS formula to handle spread options
    value = _gbs_value(sign, f1 / (f2 + x), 1.0, t, r, 0, _kirks_volatility(f2, x, v1, v2, corr))
    return [value * (f2 + x)], None


SpreadGreeks = namedtuple("SpreadGreeks", [
    "value", "delta_f1", "delta_f2", "gamma_f1", "gamma_f2", "gamma_cross", "theta", "vega_v1", "vega_v2", "rho",
    "corr_sensitivity"])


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
    return SpreadGreeks(*_run("kirks_76_greeks", _kirks_greeks_kernel, _kirks_checks, option_type,
                              (f1, f2, x, t, r, v1, v2, corr), outputs=len(SpreadGreeks._fields)))


def _kirks_greeks_kernel(sign, f1, f2, x, t, r, v1, v2, corr):
    # The model is Black 76 for asset 1, with a strike k and a volatility v that both depend on asset 2:
    #     k = f2 + x,  v = sqrt(v1^2 - 2 * corr * v1 * v2 * w + v2^2 * w^2),  w = f2 / k
    # So get the derivatives of Black 76, and then apply the chain rule
    k = f2 + x
    w = f2 / k
    v = _kirks_volatility(f2, x, v1, v2, corr)

    (value, delta, gamma, theta, vega, gbs_rho), _ = _gbs_kernel(sign, f1, k, t, r, 0, v)
    d1 = (np.log(f1 / k) + v * v / 2 * t) / (v * np.sqrt(t))
    d2 = d1 - v * np.sqrt(t)

    # Derivatives of Black 76 that _gbs() does not return. The rho of _gbs() contains the one w.r.t. the strike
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


# ---------------------------
# American Options
def american(option_type, fs, x, t, r, q, v):
    """Pricing function for American-style options.

    Price American-style options using the Bjerksund-Stensland (2002) closed-form
    approximation. The Greeks are finite differences of that price.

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
    return _american_option(option_type, fs, x, t, r, _subtract(r, q), v, model="american")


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
    return _american_option(option_type, fs, x, t, r, 0, v, model="american_76", fixed_carry=True)


# ### Public Interface for implied Volatility Functions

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
    return _gbs_implied_vol(option_type, fs, x, t, r, _subtract(r, q), cp, model="euro_implied_vol")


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
    return _gbs_implied_vol(option_type, fs, x, t, r, 0, cp, model="euro_implied_vol_76")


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
    return _american_implied_vol(option_type, fs, x, t, r, _subtract(r, q), cp, model="amer_implied_vol")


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
    return _american_implied_vol(option_type, fs, x, t, r, 0, cp, model="amer_implied_vol_76")
