import logging
import unittest

from helpers import assert_close
from optlib import GBS_CalculationError, amer_implied_vol, american, black_scholes, euro_implied_vol, merton
from optlib._implied_volatility import _approx_implied_vol, american_implied_vol, gbs_implied_vol


class TestImpliedVolatility(unittest.TestCase):

    def test_implied_volatility(self):

        logging.info("Testing at-the-money approximation")
        assert_close(_approx_implied_vol(sign=1, fs=100, x=100, t=1, r=.05, b=0, cp=5),0.131757)
        assert_close(_approx_implied_vol(sign=1, fs=59, x=60, t=0.25, r=.067, b=0.067, cp=2.82),0.239753)

        # Away from the money, it is less precise
        for option_type, x in (("c", 90), ("p", 90), ("c", 110), ("p", 110)):
            price = black_scholes(option_type, 100, x, 1, 0.05, 0.2)[0]
            assert_close(_approx_implied_vol(1 if option_type == "c" else -1, 100, x, 1, 0.05, 0.05, price), 0.2, prec=0.01)

        logging.info("Testing GBS Implied Vol")
        assert_close(gbs_implied_vol("c", 92.45, 107.5, 0.0876712328767123, 0.00192960198828152, 0, 0.162619795863781),0.3)
        assert_close(gbs_implied_vol("c", 93.0766666666667, 107.75, 0.164383561643836, 0.00266390125346286, 0, 0.584588840095316),0.2878)
        assert_close(gbs_implied_vol("c", 93.5333333333333, 107.75, 0.249315068493151, 0.00319934651984034, 0, 1.27026849732877),0.2907)
        assert_close(gbs_implied_vol("c", 93.8733333333333, 107.75, 0.331506849315069, 0.00350934592318849, 0, 1.97015685523537),0.2929)
        assert_close(gbs_implied_vol("c", 94.1166666666667, 107.75, 0.416438356164384, 0.00367360967852615, 0, 2.61731599547608),0.2919)
        assert_close(gbs_implied_vol("p", 94.2666666666667, 107.75, 0.498630136986301, 0.00372609838856132, 0, 16.6074587545269),0.2888)
        assert_close(gbs_implied_vol("p", 94.3666666666667, 107.75, 0.583561643835616, 0.00370681407974257, 0, 17.1686196701434),0.2923)
        assert_close(gbs_implied_vol("p", 94.44, 107.75, 0.668493150684932, 0.00364163303865433, 0, 17.6038273793172),0.2908)
        assert_close(gbs_implied_vol("p", 94.4933333333333, 107.75, 0.750684931506849, 0.00355604221290591, 0, 18.0870982577296),0.2919)
        assert_close(gbs_implied_vol("p", 94.39, 107.75, 0.917808219178082, 0.00337464630758452, 0, 18.9397688539483),0.2876)

        logging.info("Testing that GBS implied vol works for integer inputs")
        assert_close(gbs_implied_vol("c", fs=100, x=95, t=1, r=1, b=0, cp=14.6711476484), 1)
        assert_close(gbs_implied_vol("p", fs=100, x=95, t=1, r=1, b=0, cp=12.8317504425), 1)

        logging.info("Testing American Option implied volatility")
        assert_close(american_implied_vol("p", fs=90, x=100, t=0.5, r=0.1, b=0, cp=10.54), 0.15, prec=0.01)
        assert_close(american_implied_vol("p", fs=100, x=100, t=0.5, r=0.1, b=0, cp=6.7661), 0.25, prec=0.0001)
        assert_close(american_implied_vol("p", fs=110, x=100, t=0.5, r=0.1, b=0, cp=5.8374), 0.35, prec=0.0001)
        assert_close(american_implied_vol("c", fs=42, x=40, t=0.75, r=0.04, b=-0.04, cp=5.28), 0.35, prec=0.01)
        assert_close(american_implied_vol("c", fs=90, x=100, t=0.1, r=0.10, b=0, cp=0.02), 0.15, prec=0.01)

        logging.info("Testing that American implied volatility works for integer inputs")
        assert_close(american_implied_vol("c", fs=100, x=100, t=1, r=0, b=0, cp=13.892), 0.35, prec=0.01)
        assert_close(american_implied_vol("p", fs=100, x=100, t=1, r=0, b=0, cp=13.892), 0.35, prec=0.01)

    def test_price_without_implied_volatility(self):
        for implied_vol in (euro_implied_vol, amer_implied_vol):
            for option_type, x, price in (("c", 150, 0),       # worthless
                                          ("c", 100, 150),     # above the price of the underlying
                                          ("p", 100, 150),     # above the strike
                                          ("c", 50, 40),       # below the value of exercising
                                          ("c", 100, float("nan"))):
                with self.assertRaises(GBS_CalculationError):
                    implied_vol(option_type, 100, x, 0.1, 0.05, 0, price)

    def test_implied_volatility_round_trip(self):
        for option_type in "cp":
            for x in (80, 100, 120):
                for v in (0.1, 0.4, 1.2):
                    args = (option_type, 100, x, 0.5, 0.05, 0.03)
                    assert_close(euro_implied_vol(*args, cp=merton(*args, v=v)[0]), v, prec=0.001)
                    if (option_type, x, v) == ("p", 120, 0.1):
                        continue  # exercised immediately, so worth 20 at any low volatility
                    assert_close(amer_implied_vol(*args, cp=american(*args, v=v)[0]), v, prec=0.001)


if __name__ == "__main__":
    unittest.main()
