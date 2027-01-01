import logging


def assert_close(a, b, prec=.000001):
    """This function tests that two floating point numbers are the same.

    Numbers less than 1 million are considered the same if they are within .000001 of each other
    Numbers larger than 1 million are considered the same if they are within .0001% of each other
    User can override the default precision if necessary
    """

    if (a < 1000000.0) and (b < 1000000.0):
        d = abs(a - b)
        d_type = "Difference"
    else:
        d = abs((a - b) / a)
        d_type = "Percent Difference"

    logging.debug("Comparing {0} and {1}. Difference is {2}, Difference Type is {3}".format(a, b, d, d_type))

    # "not (d < prec)" rather than "d >= prec", so that NaN fails too
    if not (d < prec):
        raise AssertionError("Comparing {0} and {1}. Difference is {2}, Difference Type is {3}".format(a, b, d, d_type))
