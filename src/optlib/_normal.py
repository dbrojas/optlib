"""Normal and bivariate normal distributions"""

import math
from functools import lru_cache

import numpy as np
from scipy.special import ndtr

# Rows that are calculated together in a multiplication of matrices
_BLOCK = 4096


# Density of the standard normal distribution
def norm_pdf(x):
    return np.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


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
# sign is 1 or -1, or an array of them, and reverses the sign of rho. So one call can use both rho and -rho.
def cbnd(a, b, rho, sign=1):
    factors, weights = _cbnd_quadrature(rho)
    # -rho reverses the sign of ab, and that of the integral
    product = np.asarray(sign * a * b)
    terms = np.empty((product.size, 2))
    terms[:, 0] = np.ravel(a * a + b * b)
    terms[:, 1] = np.ravel(product)

    # The library behind @ starts threads for larger matrices, which gets slow if this already runs in one
    integral = np.empty(product.size)
    memory = np.empty((min(product.size, _BLOCK), len(weights)))
    for start in range(0, product.size, _BLOCK):
        rows = slice(start, start + _BLOCK)
        exponents = np.matmul(terms[rows], factors, out=memory[:product.size - start])
        integral[rows] = np.exp(exponents, out=exponents) @ weights
    return ndtr(a) * ndtr(b) + sign * integral.reshape(product.shape)


@lru_cache(maxsize=None)
def _cbnd_quadrature(rho):
    nodes, weights = np.polynomial.legendre.leggauss(14)
    angles = (nodes + 1) / 2 * math.asin(rho)
    factors = np.stack((-0.5 / np.cos(angles) ** 2, np.sin(angles) / np.cos(angles) ** 2))
    return factors, weights / 2 * math.asin(rho) / (2 * math.pi)


# Derivatives of cbnd() with respect to a and b, and the factor that its second derivatives have in common:
#     with respect to a and b:   curve
#     with respect to a twice:   -a * (derivative with respect to a) - rho * curve
#     with respect to b twice:   -b * (derivative with respect to b) - rho * curve
# As in cbnd(), sign is an array that reverses the sign of rho
def cbnd_derivatives(a, b, rho, sign=1):
    s = math.sqrt(1 - rho ** 2)
    rho = rho * sign
    conditional_b = (b - rho * a) / s
    density_a = norm_pdf(a)
    return (density_a * ndtr(conditional_b),
            norm_pdf(b) * ndtr((a - rho * b) / s),
            density_a * norm_pdf(conditional_b) / s)
