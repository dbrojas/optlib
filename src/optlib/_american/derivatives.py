"""The exact derivatives of the Bjerksund Stensland 2002 approximation

THEORY.md describes them. All of them are for a call with b < r:
    - Only the derivatives with respect to the logarithm of fs (first and second), r, b and v are calculated.
      The others follow from them, see _american_kernel() in model.py.
    - Each function first treats beta, i1 and i2 as separate inputs. The chain rule then adds their dependence on r, b
      and v at the end. This way it is only needed once.
"""

import math
from collections import namedtuple

import numpy as np
from scipy.special import ndtr

from optlib._american.formulas import FIRST_PERIOD, exercise_boundary
from optlib._normal import cbnd, cbnd_derivatives, norm_pdf

# Derivatives of a term. ss is the second derivative with respect to s, the logarithm of fs. gamma, h, i1 and i2 are the
# derivatives with respect to the inputs of _phi() and _psi(), with the logarithm of the last three
_Derivatives = namedtuple("_Derivatives", ["value", "s", "ss", "gamma", "h", "i1", "i2", "r", "b", "v"])


# Value of an American call, and its derivatives with respect to log(fs) (first and second), r, b and v
# They are not finite if the terms are too large to represent
def bjerksund_stensland_2002_derivatives(fs, x, t, r, b, v):
    log_fs, log_x = np.log(fs), np.log(x)
    beta, i1, i2, slopes = _exercise_boundary_derivatives(x, t, r, b, v)
    log_i1, log_i2 = np.log(i1), np.log(i2)

    # The terms with alpha = (i - x) * i ** (-beta), without the power
    alpha1, alpha2 = i1 - x, i2 - x
    power = np.exp(beta * (log_fs - log_i2))
    phi_i2 = _phi_derivatives(log_fs, FIRST_PERIOD * t, beta, log_i2, log_i2, r, b, v, -beta * log_i2)
    phi_i1 = _phi_derivatives(log_fs, FIRST_PERIOD * t, beta, log_i1, log_i2, r, b, v, -beta * log_i1)
    psi_i1 = _psi_derivatives(log_fs, t, beta, log_i1, log_i2, log_i1, r, b, v, -beta * log_i1)

    value = alpha2 * (power - phi_i2.value) + alpha1 * (phi_i1.value - psi_i1.value)
    d_s = alpha2 * (beta * power - phi_i2.s) + alpha1 * (phi_i1.s - psi_i1.s)
    d_ss = alpha2 * (beta ** 2 * power - phi_i2.ss) + alpha1 * (phi_i1.ss - psi_i1.ss)
    d_r = -alpha2 * phi_i2.r + alpha1 * (phi_i1.r - psi_i1.r)
    d_b = -alpha2 * phi_i2.b + alpha1 * (phi_i1.b - psi_i1.b)
    d_v = -alpha2 * phi_i2.v + alpha1 * (phi_i1.v - psi_i1.v)

    # beta is gamma in these terms, and it is in the power of alpha
    d_beta = (alpha2 * ((log_fs - log_i2) * power - phi_i2.gamma + log_i2 * phi_i2.value)
              + alpha1 * (phi_i1.gamma - psi_i1.gamma - log_i1 * (phi_i1.value - psi_i1.value)))
    # The trigger prices are inputs of phi and psi, and they are in alpha
    d_i1 = (alpha1 * (phi_i1.h - psi_i1.h - psi_i1.i1)
            + (i1 - beta * alpha1) * (phi_i1.value - psi_i1.value))
    d_i2 = (alpha1 * (phi_i1.i2 - psi_i1.i2) - alpha2 * (phi_i2.h + phi_i2.i2)
            + (i2 - beta * alpha2) * (power - phi_i2.value))

    # The other terms have gamma = 1 and gamma = 0. The value of the option contains
    #     phi(h = i2) - phi(h = i1) + psi(h = i1) - psi(h = x)
    # The two values of h are the rows of the arrays that phi and psi return
    for gamma, weight in ((1, 1), (0, -x)):
        phi = _phi_derivatives(log_fs, FIRST_PERIOD * t, gamma, np.stack((log_i2, log_i1)), log_i2, r, b, v)
        psi = _psi_derivatives(log_fs, t, gamma, np.stack((log_i1, log_x)), log_i2, log_i1, r, b, v)

        def difference(derivative, phi=phi, psi=psi, weight=weight):
            phi_h, psi_h = getattr(phi, derivative), getattr(psi, derivative)
            return weight * (phi_h[0] - phi_h[1] + psi_h[0] - psi_h[1])

        value = value + difference("value")
        d_s = d_s + difference("s")
        d_ss = d_ss + difference("ss")
        d_r = d_r + difference("r")
        d_b = d_b + difference("b")
        d_v = d_v + difference("v")
        d_i1 = d_i1 + weight * (psi.i1[0] - psi.i1[1] - phi.h[1] + psi.h[0])
        d_i2 = d_i2 + difference("i2") + weight * phi.h[0]

    # Chain rule for beta and the trigger prices
    d_r, d_b, d_v = [partial + d_beta * beta_slope + d_i1 * i1_slope + d_i2 * i2_slope
                     for partial, (beta_slope, i1_slope, i2_slope) in zip((d_r, d_b, d_v), slopes)]

    # Immediate exercise is worth fs - x
    exercise = (fs >= i2) & np.isfinite(i2)
    return [np.where(exercise, exercised, derivative) for derivative, exercised in
            ((value, fs - x), (d_s, fs), (d_ss, fs), (d_r, 0), (d_b, 0), (d_v, 0))]


# Beta and the trigger prices i1 and i2, and for each of r, b and v the derivatives of beta, log(i1) and log(i2)
def _exercise_boundary_derivatives(x, t, r, b, v):
    v2 = v ** 2
    beta, b_infinity, b_zero = exercise_boundary(x, r, b, v)

    # beta = 0.5 - b / v2 + sqrt(abs(inside))
    middle = b / v2 - 0.5
    inside = middle ** 2 + 2 * r / v2
    root_slope = np.sign(inside) / (2 * np.sqrt(np.abs(inside)))
    beta_slopes = (root_slope * 2 / v2,
                   root_slope * 2 * middle / v2 - 1 / v2,
                   root_slope * -4 / v * (middle * b / v2 + r / v2) + 2 * b / (v2 * v))

    # b_zero is x if b < 0, and r / (r - b) * x if b > 0. At b = 0 its slope changes, so use the average
    b_positive = np.where(b > 0, 1, np.where(b == 0, 0.5, 0)) * x / (r - b) ** 2
    b_zero_slopes = (-b * b_positive, r * b_positive, 0)

    distance = b_infinity - b_zero
    ratio = x ** 2 / (distance * b_zero)
    log_slopes = []
    triggers = []
    for end in (FIRST_PERIOD * t, t):
        width = b * end + 2 * v * np.sqrt(end)
        decay = np.exp(-width * ratio)
        trigger = b_zero + distance * (1 - decay)
        triggers.append(trigger)

        slopes = []
        for beta_slope, b_zero_slope, width_slope in zip(beta_slopes, b_zero_slopes, (0, end, 2 * np.sqrt(end))):
            distance_slope = -x / (beta - 1) ** 2 * beta_slope - b_zero_slope
            ratio_slope = -ratio * (distance_slope / distance + b_zero_slope / b_zero)
            trigger_slope = (b_zero_slope + distance_slope * (1 - decay)
                             + distance * decay * (width_slope * ratio + width * ratio_slope))
            slopes.append(trigger_slope / trigger)
        log_slopes.append(slopes)

    return (beta, *triggers, list(zip(beta_slopes, *log_slopes)))


# Derivatives of _phi(). The inputs h and i are logarithms. The derivative with respect to i is in i2
def _phi_derivatives(log_fs, t, gamma, log_h, log_i, r, b, v, log_scale=0):
    vsqrt_t = v * np.sqrt(t)
    drift = b + (gamma - 0.5) * v ** 2
    kappa = 2 * b / v ** 2 + 2 * gamma - 1
    distance = log_i - log_fs

    d1 = -(log_fs - log_h + drift * t) / vsqrt_t
    d2 = d1 - 2 * distance / vsqrt_t

    # phi is the difference of two parts, that are a factor times a normal distribution.
    # density1 and density2 are the derivatives of the parts with respect to d1 and d2
    factor = np.exp(log_scale + (-r + gamma * b + 0.5 * gamma * (gamma - 1) * v ** 2) * t + gamma * log_fs)
    mirror = factor * np.exp(kappa * distance)
    part2 = mirror * ndtr(d2)
    density1 = factor * norm_pdf(d1)
    density2 = mirror * norm_pdf(d2)
    phi = factor * ndtr(d1) - part2

    d_s = gamma * phi + kappa * part2 - (density1 + density2) / vsqrt_t
    d_ss = (gamma * d_s + kappa * ((gamma - kappa) * part2 + density2 / vsqrt_t)
            - ((gamma + d1 / vsqrt_t) * density1 + (gamma - kappa - d2 / vsqrt_t) * density2) / vsqrt_t)

    d1_v = -d1 / v - (2 * gamma - 1) * np.sqrt(t)
    d2_v = -d2 / v - (2 * gamma - 1) * np.sqrt(t)
    return _Derivatives(
        value=phi,
        s=d_s,
        ss=d_ss,
        gamma=(drift * t + log_fs) * phi - 2 * distance * part2 - vsqrt_t * (density1 - density2),
        h=(density1 - density2) / vsqrt_t,
        i1=None,
        i2=2 * density2 / vsqrt_t - kappa * part2,
        r=-t * phi,
        b=gamma * t * phi - 2 / v ** 2 * distance * part2 - np.sqrt(t) / v * (density1 - density2),
        v=(gamma * (gamma - 1) * v * t * phi + 4 * b / v ** 3 * distance * part2
           + density1 * d1_v - density2 * d2_v))


# Derivatives of _psi(). The inputs h, i2 and i1 are logarithms
#
# psi is a sum of four parts, that are a factor times a bivariate normal distribution. The factor, and the two arguments
# of the distribution, contain the logarithms of fs, i1 and i2 a number of times. These are the numbers for each part:
_PSI_PARTS = np.array([
    # sign  tau   factor      first argument   second argument
    [1,     1,    0, 0, 0,    -1, 1, 0,        -1, 0, 0],
    [-1,    1,    -1, 0, 1,   1, 1, -2,        1, 0, -2],
    [-1,    -1,   -1, 1, 0,   -1, 1, 0,        1, -2, 0],
    [1,     -1,   0, 1, -1,   1, 1, -2,        -1, -2, 2],
], dtype=float).T


def _psi_derivatives(log_fs, t2, gamma, log_h, log_i2, log_i1, r, b, v, log_scale=0):
    # The first dimension of all arrays is the part
    sign, tau_sign, factor_s, factor_i1, factor_i2, first_s, first_i1, first_i2, second_s, second_i1, second_i2 = (
        _PSI_PARTS.reshape((len(_PSI_PARTS), 4) + (1,) * np.ndim(log_h)))

    t1 = FIRST_PERIOD * t2
    vsqrt_t1 = v * np.sqrt(t1)
    vsqrt_t2 = v * np.sqrt(t2)
    drift = b + (gamma - 0.5) * v ** 2
    kappa = 2 * b / v ** 2 + 2 * gamma - 1
    tau = math.sqrt(FIRST_PERIOD)

    log_ratio = factor_s * log_fs + factor_i1 * log_i1 + factor_i2 * log_i2
    first = (first_s * log_fs + first_i1 * log_i1 + first_i2 * log_i2 - tau_sign * (drift * t1)) / vsqrt_t1
    second = (second_s * log_fs + second_i1 * log_i1 + second_i2 * log_i2 + log_h - drift * t2) / vsqrt_t2

    # The parts, and their derivatives with respect to the two arguments, divided by the standard deviation of these
    size = sign * np.exp(log_scale + (-r + gamma * b + 0.5 * gamma * (gamma - 1) * v ** 2) * t2 + gamma * log_fs
                         + kappa * log_ratio)
    slope1, slope2, curve = cbnd_derivatives(first, second, tau, tau_sign)
    parts = size * cbnd(first, second, tau, tau_sign)
    slope1 = size * slope1 / vsqrt_t1
    slope2 = size * slope2 / vsqrt_t2

    value = parts.sum(axis=0)
    logarithm = (log_ratio * parts).sum(axis=0)
    growth = gamma + kappa * factor_s
    slope_s = first_s * slope1 + second_s * slope2

    # The part of the second derivative that comes from the second derivatives of the distribution
    second_order = size * curve * (2 * first_s * second_s / (vsqrt_t1 * vsqrt_t2)
                                   - tau_sign * tau * (1 / vsqrt_t1 ** 2 + 1 / vsqrt_t2 ** 2))
    second_order -= first / vsqrt_t1 * slope1 + second / vsqrt_t2 * slope2

    # The derivative with respect to the drift, which contains gamma, b and v
    by_drift = -(t1 * (tau_sign * slope1) + t2 * slope2).sum(axis=0)
    by_deviation = -(vsqrt_t1 * first * slope1 + vsqrt_t2 * second * slope2).sum(axis=0)

    return _Derivatives(
        value=value,
        s=(growth * parts + slope_s).sum(axis=0),
        ss=(growth * (growth * parts + 2 * slope_s) + second_order).sum(axis=0),
        gamma=(drift * t2 + log_fs) * value + 2 * logarithm + v ** 2 * by_drift,
        h=slope2.sum(axis=0),
        i1=(kappa * factor_i1 * parts + first_i1 * slope1 + second_i1 * slope2).sum(axis=0),
        i2=(kappa * factor_i2 * parts + first_i2 * slope1 + second_i2 * slope2).sum(axis=0),
        r=-t2 * value,
        b=gamma * t2 * value + 2 / v ** 2 * logarithm + by_drift,
        v=(gamma * (gamma - 1) * v * t2 * value - 4 * b / v ** 3 * logarithm
           + (2 * gamma - 1) * v * by_drift + by_deviation / v))
