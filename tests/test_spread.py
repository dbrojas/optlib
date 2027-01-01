import logging
import math
import unittest

from helpers import assert_close
from optlib import GBS_InputError, kirks_76, kirks_76_greeks


class TestSpread(unittest.TestCase):

    def test_external_interface(self):

        # kirks_76(option_type, f1, f2, x, t, r, v1, v2, corr)
        logging.info("Testing: Kirks")
        assert_close(kirks_76("c", f1=37.384913362, f2=42.1774, x=3.0, t=0.043055556, r=0, v1=0.608063, v2=0.608063, corr=.8)[0],0.007649192)
        assert_close(kirks_76("p", f1=37.384913362, f2=42.1774, x=3.0, t=0.043055556, r=0, v1=0.608063, v2=0.608063, corr=.8)[0],7.80013583)

    def test_kirks_has_no_greeks(self):
        self.assertTrue(all(math.isnan(greek) for greek in kirks_76("c", 110, 100, 5, 1, 0.05, 0.3, 0.3, 0.5)[1:]))

    def test_spread_greeks(self):
        # The model is exact for a strike of 0, and close for small ones. Reference values are derivatives of the
        # true price, from a numerical integration over the price of the second asset
        reference = {
            "c": (11.6763, 0.5992, -0.5067, 0.0146, 0.0161, -0.0153, -3.8464, 22.9859, 7.8589, -11.6763, -10.3495),
            "p": (6.9202, -0.3520, 0.4446, 0.0146, 0.0161, -0.0153, -4.0842, 22.9859, 7.8589, -6.9202, -10.3495),
        }
        for option_type, expected in reference.items():
            result = kirks_76_greeks(option_type, 100, 90, 5, 1, 0.05, 0.3, 0.25, 0.6)
            self.assertEqual(len(result), len(expected))
            for actual, value in zip(result, expected):
                assert_close(actual, value, prec=max(0.0002, 0.0025 * abs(value)))

        # Compare to differences of kirks_76(). The strike can be negative
        def shifted(args, **steps):
            names = ("f1", "f2", "x", "t", "r", "v1", "v2", "corr")
            return kirks_76(args[0], *(arg + steps.get(name, 0) for name, arg in zip(names, args[1:])))[0]

        def slope(args, name, h=0.0001):
            return (shifted(args, **{name: h}) - shifted(args, **{name: -h})) / (2 * h)

        for args in (("c", 100, 60, 40, 1, 0.05, 0.3, 0.4, 0.5),
                     ("p", 110, 100, -5, 0.25, 0.02, 0.5, 0.2, -0.4),
                     ("c", 35, 34, 3, 2, 0, 0.35, 0.35, 0.9)):
            result = kirks_76_greeks(*args)
            assert_close(result.value, kirks_76(*args)[0])
            assert_close(result.delta_f1, slope(args, "f1"))
            assert_close(result.delta_f2, slope(args, "f2"))
            assert_close(result.theta, -slope(args, "t"), prec=0.0001)
            assert_close(result.vega_v1, slope(args, "v1"), prec=0.0001)
            assert_close(result.vega_v2, slope(args, "v2"), prec=0.0001)
            assert_close(result.rho, slope(args, "r"), prec=0.0001)
            assert_close(result.corr_sensitivity, slope(args, "corr"), prec=0.0001)

            h = 0.01
            value = shifted(args)
            assert_close(result.gamma_f1, (shifted(args, f1=h) - 2 * value + shifted(args, f1=-h)) / h ** 2, prec=0.00001)
            assert_close(result.gamma_f2, (shifted(args, f2=h) - 2 * value + shifted(args, f2=-h)) / h ** 2, prec=0.00001)
            assert_close(result.gamma_cross, (shifted(args, f1=h, f2=h) - shifted(args, f1=h, f2=-h)
                                              - shifted(args, f1=-h, f2=h) + shifted(args, f1=-h, f2=-h)) / (4 * h ** 2),
                         prec=0.00001)

        with self.assertRaises(GBS_InputError):
            kirks_76_greeks("c", 110, 100, 5, 1, 0.05, 0.3, 0.3, 5)


if __name__ == "__main__":
    unittest.main()
