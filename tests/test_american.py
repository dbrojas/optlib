import logging
import math
import unittest

import numpy as np

from helpers import assert_close
from optlib import american, american_76, black_76, black_scholes
from optlib._american import american_option
from optlib._american.formulas import _phi, _psi, bjerksund_stensland_1993, bjerksund_stensland_2002


class TestAmerican(unittest.TestCase):

    def test_american_option_intermediate_calc(self):

        # ---------------------------
        # unit tests for _psi()
        # _psi(FS, t2, gamma, H, I2, I1, t1 / t2, r, b, V):
        logging.info("Testing _psi (American Option Intermediate Calculation)")
        assert_close(_psi(fs=120, t2=3, gamma=1, h=375, i2=375, i1=300, first_period=1/3, r=.05, b=0.03, v=0.1), 112.87159814023171)
        assert_close(_psi(fs=125, t2=2, gamma=1, h=100, i2=100, i1=75, first_period=1/2, r=.05, b=0.03, v=0.1), 1.7805459905819128)

        # ---------------------------
        # unit tests for _phi()
        logging.info("Testing _phi (American Option Intermediate Calculation)")
        # _phi(FS, T, gamma, h, I, r, b, V):
        assert_close(_phi(fs=120, t=3, gamma=4.51339343051624, h=151.696096685711, i=151.696096685711, r=.02, b=-0.03, v=0.14),
                    1102886677.05955)
        assert_close(_phi(fs=125, t=3, gamma=1, h=374.061664206768, i=374.061664206768, r=.05, b=0.03, v=0.14),
                        117.714544103477)

    def test_american_options_testing(self):

        logging.info("Testing _Bjerksund_Stensland_2002()")
        # american_option(option_type, fs, x, t, r, b, v)
        assert_close(bjerksund_stensland_2002(fs=90, x=100, t=0.5, r=0.1, b=0, v=0.15), 0.8099, prec=.001)
        assert_close(bjerksund_stensland_2002(fs=100, x=100, t=0.5, r=0.1, b=0, v=0.25), 6.7661, prec=.001)
        assert_close(bjerksund_stensland_2002(fs=110, x=100, t=0.5, r=0.1, b=0, v=0.35), 15.5137, prec=.001)

        assert_close(bjerksund_stensland_2002(fs=100, x=90, t=0.5, r=.1, b=0, v=0.15), 10.5400, prec=.001)
        assert_close(bjerksund_stensland_2002(fs=100, x=100, t=0.5, r=.1, b=0, v=0.25), 6.7661, prec=.001)
        assert_close(bjerksund_stensland_2002(fs=100, x=110, t=0.5, r=.1, b=0, v=0.35), 5.8374, prec=.001)

        logging.info("Testing _Bjerksund_Stensland_1993()")
        # Prices for 1993 model slightly different than those presented in Haug"s Complete Guide to Option Pricing Formulas
        # Possibly due to those results being based on older CBND calculation?
        assert_close(bjerksund_stensland_1993(fs=90, x=100, t=0.5, r=0.1, b=0, v=0.15), 0.8089, prec=.001)
        assert_close(bjerksund_stensland_1993(fs=100, x=100, t=0.5, r=0.1, b=0, v=0.25), 6.757, prec=.001)
        assert_close(bjerksund_stensland_1993(fs=110, x=100, t=0.5, r=0.1, b=0, v=0.35), 15.4998, prec=.001)

        logging.info("Testing american_option()")
        assert_close(american_option("p", fs=90, x=100, t=0.5, r=0.1, b=0, v=0.15)[0], 10.5400, prec=.001)
        assert_close(american_option("p", fs=100, x=100, t=0.5, r=0.1, b=0, v=0.25)[0], 6.7661, prec=.001)
        assert_close(american_option("p", fs=110, x=100, t=0.5, r=0.1, b=0, v=0.35)[0], 5.8374, prec=.001)

        assert_close(american_option("c", fs=100, x=95, t=0.00273972602739726, r=0.000751040922831883, b=0, v=0.2)[0], 5.0, prec=.01)
        assert_close(american_option("c", fs=42, x=40, t=0.75, r=0.04, b=-0.04, v=0.35)[0], 5.28, prec=.01)
        assert_close(american_option("c", fs=90, x=100, t=0.1, r=0.10, b=0, v=0.15)[0], 0.02, prec=.01)

        logging.info("Testing that American valuation works for integer inputs")
        assert_close(american_option("c", fs=100, x=100, t=1, r=0, b=0, v=0.35)[0], 13.892, prec=.001)
        assert_close(american_option("p", fs=100, x=100, t=1, r=0, b=0, v=0.35)[0], 13.892, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for T")
        assert_close(american_option("c", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.3769, prec=.001)
        assert_close(american_option("p", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.3769, prec=.001)
        assert_close(american_option("c", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 18.61206, prec=.001)
        assert_close(american_option("p", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 18.61206, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for X")
        assert_close(american_option("c", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 99.99, prec=.001)
        assert_close(american_option("p", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)
        assert_close(american_option("c", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)
        assert_close(american_option("p", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 2147483148, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for F/S")
        assert_close(american_option("c", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)
        assert_close(american_option("p", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 99.99, prec=.001)
        assert_close(american_option("c", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 2147483148, prec=.001)
        assert_close(american_option("p", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for b")
        assert_close(american_option("c", 100, 100, 1, 0, -1, 0.15)[0], 0.0, prec=.001)
        assert_close(american_option("p", 100, 100, 1, 0, -1, 0.15)[0], 63.2121, prec=.001)
        assert_close(american_option("c", 100, 100, 1, 0, 1, 0.15)[0], 171.8282, prec=.001)
        assert_close(american_option("p", 100, 100, 1, 0, 1, 0.15)[0], 0.0, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for r")
        assert_close(american_option("c", 100, 100, 1, -1, 0, 0.15)[0], 16.25133, prec=.001)
        assert_close(american_option("p", 100, 100, 1, -1, 0, 0.15)[0], 16.25133, prec=.001)
        assert_close(american_option("c", 100, 100, 1, 1, 0, 0.15)[0], 3.6014, prec=.001)
        assert_close(american_option("p", 100, 100, 1, 1, 0, 0.15)[0], 3.6014, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for V")
        assert_close(american_option("c", 100, 100, 1, 0.05, 0, 0.005)[0], 0.1916, prec=.001)
        assert_close(american_option("p", 100, 100, 1, 0.05, 0, 0.005)[0], 0.1916, prec=.001)
        assert_close(american_option("c", 100, 100, 1, 0.05, 0, 1)[0], 36.4860, prec=.001)
        assert_close(american_option("p", 100, 100, 1, 0.05, 0, 1)[0], 36.4860, prec=.001)

    def test_american_greeks(self):
        # Reference values from a binomial tree with 4000 steps. The model itself is an approximation,
        # so the tolerances are wide, but far narrower than the difference with the European Greeks.
        cases = [
            (american("p", 100, 100, 1, 0.05, 0, 0.25), (7.974, -0.410, 0.018, -3.089, 37.829, -32.796)),
            (american("p", 90, 100, 0.5, 0.08, 0.03, 0.3), (12.658, -0.646, 0.023, -4.618, 22.654, -19.988)),
            (american("c", 100, 100, 1, 0.05, 0.08, 0.25), (8.407, 0.498, 0.017, -3.364, 37.336, 29.761)),
            (american_76("p", 100, 100, 1, 0.05, 0.25), (9.569, -0.436, 0.016, -4.412, 38.080, -6.963)),
            (american_76("c", 100, 100, 1, 0.05, 0.25), (9.569, 0.532, 0.016, -4.412, 38.080, -6.963)),
        ]
        for result, reference in cases:
            for actual, expected, prec in zip(result, reference, (0.1, 0.005, 0.0015, 0.1, 0.1, 1.2)):
                assert_close(actual, expected, prec=prec)

    def test_american_greeks_are_exact_derivatives(self):
        # Reference values are derivatives of the formula in THEORY.md, calculated with 50 digits
        cases = [
            (american("c", 100, 95, 0.75, 0.04, 0.07, 0.3),
             (11.42805898, 0.5934118701, 0.01582680455, -4.809021262, 31.75967242, 26.6922496)),
            (american("p", 100, 110, 1.5, 0.06, 0.02, 0.25),
             (15.15910068, -0.5472314991, 0.01697140299, -2.12918494, 44.98302364, -55.87699717)),
            (american("p", 90, 100, 0.4, 0.03, 0.05, 0.15),
             (11.09101322, -0.8570960585, 0.02371019894, -3.370634361, 11.52315638, -35.29184182)),
            (american_76("c", 105, 100, 1, 0.08, 0.4),
             (17.76469348, 0.5959368951, 0.008918554451, -6.510240629, 37.30264334, -11.87860048)),
            (american_76("p", 95, 100, 2, 0.05, 0.2),
             (12.69698156, -0.4907181103, 0.01496066366, -2.075231937, 49.56941576, -16.12955404)),
        ]
        for result, reference in cases:
            for actual, expected in zip(result, reference):
                assert_close(actual / expected, 1, prec=1e-9)

    def test_american_greeks_match_the_value(self):
        # Compare to differences of the value, for many contracts. At the price where early exercise becomes optimal,
        # the slope of the value changes, so there it has to be between the slopes on both sides
        random = np.random.default_rng(3)
        size = 2000
        option_type = random.choice(["c", "p"], size)
        contract = {"fs": random.uniform(70, 130, size), "x": random.uniform(70, 130, size),
                    "t": random.uniform(0.05, 3, size), "r": random.uniform(0.005, 0.1, size),
                    "q": random.uniform(0, 0.1, size), "v": random.uniform(0.1, 0.8, size)}

        def value(**steps):
            return american(option_type, **{name: column + steps.get(name, 0) for name, column in contract.items()})[0]

        greeks = american(option_type, **contract)
        for name, index, sign, h, precision in (("fs", 1, 1, 1e-4, 1e-4), ("t", 3, -1, 1e-6, 1e-3),
                                                ("v", 4, 1, 1e-6, 1e-3), ("r", 5, 1, 1e-7, 1e-2)):
            with self.subTest(name):
                slopes = np.sort([(value(**{name: h}) - greeks[0]) / h, (greeks[0] - value(**{name: -h})) / h], axis=0)
                actual = sign * greeks[index]
                self.assertTrue((actual > slopes[0] - precision).all() and (actual < slopes[1] + precision).all())
        self.assertGreater(greeks[2].min(), -1e-8)

    def test_american_greeks_of_immediate_exercise(self):
        # The value is the difference between the price and the strike
        for result, expected in ((american("p", 50, 100, 1, 0.08, 0, 0.2), (50, -1, 0, 0, 0, 0)),
                                 (american("c", 200, 100, 1, 0.02, 0.1, 0.2), (100, 1, 0, 0, 0, 0))):
            for actual, value in zip(result, expected):
                assert_close(actual, value, prec=1e-9)

    def test_american_without_early_exercise_is_european(self):
        for actual, expected in zip(american("c", 100, 95, 1, 0.05, 0, 0.25), black_scholes("c", 100, 95, 1, 0.05, 0.25)):
            assert_close(actual, expected)
        for actual, expected in zip(american_76("p", 100, 95, 1, 0, 0.25), black_76("p", 100, 95, 1, 0, 0.25)):
            assert_close(actual, expected)

    def test_american_low_volatility(self):
        # These overflowed. With almost no volatility the payoff is known, so the value is
        # the best discounted payoff over all moments to exercise
        def certain_value(sign, fs, x, t, r, q):
            moments = (t * i / 1000 for i in range(1001))
            return max(0, max(sign * (fs * math.exp(-q * s) - x * math.exp(-r * s)) for s in moments))

        for option_type, fs, x, t, r, q, v in (("p", 100, 102.222, 1.949, 0.003, 0.026, 0.005),
                                               ("p", 100, 80, 1.164, 0.033, 0.007, 0.012),
                                               ("c", 100, 80, 0.5, 0.04, 0.02, 0.006),
                                               ("c", 100, 120, 1, 0.03, 0.01, 0.005)):
            expected = certain_value(1 if option_type == "c" else -1, fs, x, t, r, q)
            args = (fs, x, t, r, q, v)
            assert_close(american(option_type, *args)[0], expected, prec=0.01)
            # NumPy numbers do not raise an OverflowError
            result = american(option_type, *map(np.float64, args))
            assert_close(result[0], expected, prec=0.01)
            self.assertTrue(all(math.isfinite(greek) for greek in result))

    def test_american_greeks_at_low_volatility(self):
        # Rounding errors made the Greeks of these contracts wrong. Reference values were calculated with 60 digits
        for args, value, delta in (((63.9734, 126.4209, 4.0704, 0.0247, 0.0957, 0.0624), 70.99508985, -0.677386),
                                   ((62.142, 120.8073, 4.8756, 0.0209, 0.0928, 0.0743), 69.57724153, -0.636093),
                                   ((59.4883, 146.1667, 2.3101, 0.0279, 0.0817, 0.028), 87.78866392, -0.830077),
                                   ((64.6538, 143.3627, 1.8394, 0.0224, 0.0504, 0.0063), 78.72233379, -0.972838)):
            result = american("p", *args)
            assert_close(result[0], value, prec=1e-7)
            assert_close(result[1], delta, prec=2e-6)
            self.assertTrue(-0.001 < result[2] < 0.1)


if __name__ == "__main__":
    unittest.main()
