import logging
import math
import unittest

from helpers import assert_close
from optlib._normal import cbnd


class TestNormal(unittest.TestCase):

    def test_bivariate_normal_distribution(self):

        # ---------------------------
        # unit tests for cbnd
        logging.info("Testing cbnd (Cumulative Binomial Normal Distribution)")
        assert_close(cbnd(0, 0, 0), 0.25)
        assert_close(cbnd(0, 0, -0.5), 0.16666666666666669)
        assert_close(cbnd(-0.5, 0, 0), 0.15426876936299347)
        assert_close(cbnd(0, -0.5, 0), 0.15426876936299347)

        assert_close(cbnd(0, 0, 0.5), 0.3333333333333333)
        assert_close(cbnd(0.5, 0, 0), 0.3457312306370065)
        assert_close(cbnd(0, 0.5, 0), 0.3457312306370065)

        # The model only uses this correlation, or its opposite. It multiplies very small probabilities by very large
        # numbers, so they have to be precise compared to their size. Reference values have 40 digits
        rho = math.sqrt((math.sqrt(5) - 1) / 2)
        for a, b, sign, expected in ((0.3, -0.4, 1, 0.32492767680228905), (0.3, -0.4, -1, 0.081831428987153675),
                                     (-3, -2, 1, 0.0010983227232666575), (-9, -8, 1, 1.0078221266281005e-20)):
            assert_close(cbnd(a, b, sign * rho) / expected, 1, prec=1e-12)


if __name__ == "__main__":
    unittest.main()
