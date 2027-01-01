import logging
import math
import unittest

from helpers import assert_close
from optlib import asian_76, black_76


class TestAsian(unittest.TestCase):

    def test_external_interface(self):

        # asian_76(option_type, fs, x, t, t_a, r, v)
        logging.info("Testing: Asian76")
        assert_close(asian_76("c", 102, 100, 2, 1.9, 0.05, 0.25)[0], 13.53508930)
        assert_close(asian_76("p", 102, 100, 2, 1.9, 0.05, 0.25)[0], 11.72541446)

    def test_asian_volatility(self):
        # For a low volatility, averaging over the whole life divides it by sqrt(3)
        for v in (0.005, 0.01, 0.02):
            d1 = v / math.sqrt(3) * math.sqrt(0.1) / 2
            expected = 100 * math.exp(-0.05 * 0.1) * math.erf(d1 / math.sqrt(2))
            assert_close(asian_76("c", 100, 100, 0.1, 0, 0.05, v)[0], expected, prec=0.0001)

        # Without averaging, it is an European option
        assert_close(asian_76("p", 102, 100, 2, 2, 0.05, 0.25)[0], black_76("p", 102, 100, 2, 0.05, 0.25)[0])

        # For a high volatility, the textbook formula is precise. This is on both sides of the switch to a series
        for v in (0.7, 0.72, 1.5):
            t, t_a = 2, 0.01
            m = (2 * math.exp((v ** 2) * t) - 2 * math.exp((v ** 2) * t_a) * (1 + (v ** 2) * (t - t_a))) / (
                (v ** 4) * ((t - t_a) ** 2))
            assert_close(asian_76("c", 102, 100, t, t_a, 0.05, v)[0],
                         black_76("c", 102, 100, t, 0.05, math.sqrt(math.log(m) / t))[0])

    def test_asian_greeks(self):
        def price(option_type, t, t_a, v):
            return asian_76(option_type, 105, 100, t, t_a, 0.05, v)

        h = 0.0001
        # The last three are on both sides of the switch from a series to the textbook formula, at v^2 * (t - t_a) = 1
        for t, t_a, v in ((1, 0.5, 0.3), (0.5, 0, 0.2), (0.1, 0.02, 0.01), (1, 1, 0.3),
                          (2, 0.5, 0.81), (2, 0.5, 0.82), (3, 0, 1.8)):
            for option_type in "cp":
                result = price(option_type, t, t_a, v)

                difference = (price(option_type, t, t_a, v + h)[0] - price(option_type, t, t_a, v - h)[0]) / (2 * h)
                assert_close(result[4], difference, prec=0.001)

                # Second order forward difference, since t_a cannot be negative
                later = [price(option_type, t + i * h, t_a + i * h, v)[0] for i in range(3)]
                assert_close(result[3], (3 * later[0] - 4 * later[1] + later[2]) / (2 * h), prec=0.001)

        # Without averaging, it is an European option
        for actual, expected in zip(price("c", 1, 1, 0.3), black_76("c", 105, 100, 1, 0.05, 0.3)):
            assert_close(actual, expected)

    def test_asian_rho(self):
        h = 0.0001
        for option_type in "cp":
            difference = (asian_76(option_type, 105, 100, 0.75, 0.25, 0.05 + h, 0.25)[0]
                          - asian_76(option_type, 105, 100, 0.75, 0.25, 0.05 - h, 0.25)[0]) / (2 * h)
            assert_close(asian_76(option_type, 105, 100, 0.75, 0.25, 0.05, 0.25)[5], difference, prec=0.0001)


if __name__ == "__main__":
    unittest.main()
