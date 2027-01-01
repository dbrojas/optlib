"""Checks of the inputs, and the exceptions of the library"""


# This class contains the limits on inputs for GBS models
# It is not intended to be part of this module's public interface
class GBS_Limits:
    # An GBS model will return an error if an out-of-bound input is input
    MAX32 = 2147483248.0

    MIN_T = 1.0 / 1000.0  # requires some time left before expiration
    MIN_X = 0.01
    MIN_FS = 0.01

    # Volatility smaller than 0.5% causes American Options calculations
    # to fail (Number to large errors).
    # GBS() should be OK with any positive number. Since vols less
    # than 0.5% are expected to be extremely rare, and most likely bad inputs,
    # gbs() is assigned this limit too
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
    __module__ = "optlib.gbs"  # where programs can import it from

    def __init__(self, mismatch):
        Exception.__init__(self, mismatch)


# This class defines the Exception that gets thrown when there is a calculation error
class GBS_CalculationError(Exception):
    __module__ = "optlib.gbs"

    def __init__(self, mismatch):
        Exception.__init__(self, mismatch)


# The limits on the inputs that the models have in common
def gbs_checks(fs, x, t, r, b, v):
    return contract_checks(fs, x, t, r, b) + [("Implied Volatility (V)", v, GBS_Limits.MIN_V, GBS_Limits.MAX_V)]


def contract_checks(fs, x, t, r, b, *_):
    return [("Strike Price (X)", x, GBS_Limits.MIN_X, GBS_Limits.MAX_X),
            ("Forward/Spot Price (FS)", fs, GBS_Limits.MIN_FS, GBS_Limits.MAX_FS),
            ("Time (T)", t, GBS_Limits.MIN_T, GBS_Limits.MAX_T),
            ("Cost of Carry (b)", b, GBS_Limits.MIN_b, GBS_Limits.MAX_b),
            ("Risk Free Rate (r)", r, GBS_Limits.MIN_r, GBS_Limits.MAX_r)]
