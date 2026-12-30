import logging
import math
import unittest

import numpy as np

import optlib
from optlib import gbs
from optlib.gbs import (
    GBS_CalculationError,
    GBS_InputError,
    _american_implied_vol,
    _american_option,
    _approx_implied_vol,
    _bjerksund_stensland_1993,
    _bjerksund_stensland_2002,
    _cbnd,
    _gbs,
    _gbs_implied_vol,
    _phi,
    _psi,
    amer_implied_vol,
    american,
    american_76,
    asian_76,
    black_76,
    black_scholes,
    euro_implied_vol,
    garman_kohlhagen,
    kirks_76,
    kirks_76_greeks,
    merton,
)

logging.basicConfig(
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO
)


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


class TestGBS(unittest.TestCase):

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

        # ---------------------------
        # unit tests for _CBND
        logging.info("Testing _CBND (Cumulative Binomial Normal Distribution)")
        assert_close(_cbnd(0, 0, 0), 0.25)
        assert_close(_cbnd(0, 0, -0.5), 0.16666666666666669)
        assert_close(_cbnd(-0.5, 0, 0), 0.15426876936299347)
        assert_close(_cbnd(0, -0.5, 0), 0.15426876936299347)

        assert_close(_cbnd(0, 0, 0.5), 0.3333333333333333)
        assert_close(_cbnd(0.5, 0, 0), 0.3457312306370065)
        assert_close(_cbnd(0, 0.5, 0), 0.3457312306370065)

        # The model only uses this correlation, or its opposite. It multiplies very small probabilities by very large
        # numbers, so they have to be precise compared to their size. Reference values have 40 digits
        rho = math.sqrt((math.sqrt(5) - 1) / 2)
        for a, b, sign, expected in ((0.3, -0.4, 1, 0.32492767680228905), (0.3, -0.4, -1, 0.081831428987153675),
                                     (-3, -2, 1, 0.0010983227232666575), (-9, -8, 1, 1.0078221266281005e-20)):
            assert_close(_cbnd(a, b, sign * rho) / expected, 1, prec=1e-12)

    def test_american_options_testing(self):

        logging.info("Testing _Bjerksund_Stensland_2002()")
        # _american_option(option_type, fs, x, t, r, b, v)
        assert_close(_bjerksund_stensland_2002(fs=90, x=100, t=0.5, r=0.1, b=0, v=0.15), 0.8099, prec=.001)
        assert_close(_bjerksund_stensland_2002(fs=100, x=100, t=0.5, r=0.1, b=0, v=0.25), 6.7661, prec=.001)
        assert_close(_bjerksund_stensland_2002(fs=110, x=100, t=0.5, r=0.1, b=0, v=0.35), 15.5137, prec=.001)

        assert_close(_bjerksund_stensland_2002(fs=100, x=90, t=0.5, r=.1, b=0, v=0.15), 10.5400, prec=.001)
        assert_close(_bjerksund_stensland_2002(fs=100, x=100, t=0.5, r=.1, b=0, v=0.25), 6.7661, prec=.001)
        assert_close(_bjerksund_stensland_2002(fs=100, x=110, t=0.5, r=.1, b=0, v=0.35), 5.8374, prec=.001)

        logging.info("Testing _Bjerksund_Stensland_1993()")
        # Prices for 1993 model slightly different than those presented in Haug"s Complete Guide to Option Pricing Formulas
        # Possibly due to those results being based on older CBND calculation?
        assert_close(_bjerksund_stensland_1993(fs=90, x=100, t=0.5, r=0.1, b=0, v=0.15), 0.8089, prec=.001)
        assert_close(_bjerksund_stensland_1993(fs=100, x=100, t=0.5, r=0.1, b=0, v=0.25), 6.757, prec=.001)
        assert_close(_bjerksund_stensland_1993(fs=110, x=100, t=0.5, r=0.1, b=0, v=0.35), 15.4998, prec=.001)

        logging.info("Testing _american_option()")
        assert_close(_american_option("p", fs=90, x=100, t=0.5, r=0.1, b=0, v=0.15)[0], 10.5400, prec=.001)
        assert_close(_american_option("p", fs=100, x=100, t=0.5, r=0.1, b=0, v=0.25)[0], 6.7661, prec=.001)
        assert_close(_american_option("p", fs=110, x=100, t=0.5, r=0.1, b=0, v=0.35)[0], 5.8374, prec=.001)

        assert_close(_american_option("c", fs=100, x=95, t=0.00273972602739726, r=0.000751040922831883, b=0, v=0.2)[0], 5.0, prec=.01)
        assert_close(_american_option("c", fs=42, x=40, t=0.75, r=0.04, b=-0.04, v=0.35)[0], 5.28, prec=.01)
        assert_close(_american_option("c", fs=90, x=100, t=0.1, r=0.10, b=0, v=0.15)[0], 0.02, prec=.01)

        logging.info("Testing that American valuation works for integer inputs")
        assert_close(_american_option("c", fs=100, x=100, t=1, r=0, b=0, v=0.35)[0], 13.892, prec=.001)
        assert_close(_american_option("p", fs=100, x=100, t=1, r=0, b=0, v=0.35)[0], 13.892, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for T")
        assert_close(_american_option("c", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.3769, prec=.001)
        assert_close(_american_option("p", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.3769, prec=.001)
        assert_close(_american_option("c", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 18.61206, prec=.001)
        assert_close(_american_option("p", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 18.61206, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for X")
        assert_close(_american_option("c", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 99.99, prec=.001)
        assert_close(_american_option("p", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)
        assert_close(_american_option("c", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)
        assert_close(_american_option("p", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 2147483148, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for F/S")
        assert_close(_american_option("c", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)
        assert_close(_american_option("p", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 99.99, prec=.001)
        assert_close(_american_option("c", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 2147483148, prec=.001)
        assert_close(_american_option("p", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for b")
        assert_close(_american_option("c", 100, 100, 1, 0, -1, 0.15)[0], 0.0, prec=.001)
        assert_close(_american_option("p", 100, 100, 1, 0, -1, 0.15)[0], 63.2121, prec=.001)
        assert_close(_american_option("c", 100, 100, 1, 0, 1, 0.15)[0], 171.8282, prec=.001)
        assert_close(_american_option("p", 100, 100, 1, 0, 1, 0.15)[0], 0.0, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for r")
        assert_close(_american_option("c", 100, 100, 1, -1, 0, 0.15)[0], 16.25133, prec=.001)
        assert_close(_american_option("p", 100, 100, 1, -1, 0, 0.15)[0], 16.25133, prec=.001)
        assert_close(_american_option("c", 100, 100, 1, 1, 0, 0.15)[0], 3.6014, prec=.001)
        assert_close(_american_option("p", 100, 100, 1, 1, 0, 0.15)[0], 3.6014, prec=.001)

        logging.info("Testing valuation works at minimum/maximum values for V")
        assert_close(_american_option("c", 100, 100, 1, 0.05, 0, 0.005)[0], 0.1916, prec=.001)
        assert_close(_american_option("p", 100, 100, 1, 0.05, 0, 0.005)[0], 0.1916, prec=.001)
        assert_close(_american_option("c", 100, 100, 1, 0.05, 0, 1)[0], 36.4860, prec=.001)
        assert_close(_american_option("p", 100, 100, 1, 0.05, 0, 1)[0], 36.4860, prec=.001)

    def test_generalized_black_scholes(self):

        logging.info("Testing GBS Premium")
        assert_close(_gbs("c", 100, 95, 0.00273972602739726, 0.000751040922831883, 0, 0.2)[0], 4.99998980469552)
        assert_close(_gbs("c", 92.45, 107.5, 0.0876712328767123, 0.00192960198828152, 0, 0.3)[0], 0.162619795863781)
        assert_close(_gbs("c", 93.0766666666667, 107.75, 0.164383561643836, 0.00266390125346286, 0, 0.2878)[0],
                    0.584588840095316)
        assert_close(_gbs("c", 93.5333333333333, 107.75, 0.249315068493151, 0.00319934651984034, 0, 0.2907)[0],
                    1.27026849732877)
        assert_close(_gbs("c", 93.8733333333333, 107.75, 0.331506849315069, 0.00350934592318849, 0, 0.2929)[0],
                    1.97015685523537)
        assert_close(_gbs("c", 94.1166666666667, 107.75, 0.416438356164384, 0.00367360967852615, 0, 0.2919)[0],
                    2.61731599547608)
        assert_close(_gbs("p", 94.2666666666667, 107.75, 0.498630136986301, 0.00372609838856132, 0, 0.2888)[0],
                    16.6074587545269)
        assert_close(_gbs("p", 94.3666666666667, 107.75, 0.583561643835616, 0.00370681407974257, 0, 0.2923)[0],
                    17.1686196701434)
        assert_close(_gbs("p", 94.44, 107.75, 0.668493150684932, 0.00364163303865433, 0, 0.2908)[0], 17.6038273793172)
        assert_close(_gbs("p", 94.4933333333333, 107.75, 0.750684931506849, 0.00355604221290591, 0, 0.2919)[0],
                    18.0870982577296)
        assert_close(_gbs("p", 94.49, 107.75, 0.835616438356164, 0.00346100468320478, 0, 0.2901)[0], 18.5149895730975)
        assert_close(_gbs("p", 94.39, 107.75, 0.917808219178082, 0.00337464630758452, 0, 0.2876)[0], 18.9397688539483)

        logging.info("Testing that valuation works for integer inputs")
        assert_close(_gbs("c", fs=100, x=95, t=1, r=1, b=0, v=1)[0], 14.6711476484)
        assert_close(_gbs("p", fs=100, x=95, t=1, r=1, b=0, v=1)[0], 12.8317504425)

        logging.info("Testing valuation works at minimum/maximum values for T")
        assert_close(_gbs("c", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.376962465712609)
        assert_close(_gbs("p", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.376962465712609)
        assert_close(_gbs("c", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 0.817104022604705)
        assert_close(_gbs("p", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 0.817104022604705)

        logging.info("Testing valuation works at minimum/maximum values for X")
        assert_close(_gbs("c", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 99.660325245681)
        assert_close(_gbs("p", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 0)
        assert_close(_gbs("c", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 0)
        assert_close(_gbs("p", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 2140402730.16601)

        logging.info("Testing valuation works at minimum/maximum values for F/S")
        assert_close(_gbs("c", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0)
        assert_close(_gbs("p", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 99.660325245681)
        assert_close(_gbs("c", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 2140402730.16601)
        assert_close(_gbs("p", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0)

        logging.info("Testing valuation works at minimum/maximum values for b")
        assert_close(_gbs("c", 100, 100, 1, 0.05, -1, 0.15)[0], 1.62505648981223E-11)
        assert_close(_gbs("p", 100, 100, 1, 0.05, -1, 0.15)[0], 60.1291675389721)
        assert_close(_gbs("c", 100, 100, 1, 0.05, 1, 0.15)[0], 163.448023481557)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 1, 0.15)[0], 4.4173615264761E-11)

        logging.info("Testing valuation works at minimum/maximum values for r")
        assert_close(_gbs("c", 100, 100, 1, -1, 0, 0.15)[0], 16.2513262267156)
        assert_close(_gbs("p", 100, 100, 1, -1, 0, 0.15)[0], 16.2513262267156)
        assert_close(_gbs("c", 100, 100, 1, 1, 0, 0.15)[0], 2.19937783786316)
        assert_close(_gbs("p", 100, 100, 1, 1, 0, 0.15)[0], 2.19937783786316)

        logging.info("Testing valuation works at minimum/maximum values for V")
        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 0.005)[0], 0.189742620249)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 0.005)[0], 0.189742620249)

        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 1)[0], 36.424945370234)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 1)[0], 36.424945370234)

        logging.info("Checking that Greeks work for calls")
        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 0.15)[0], 5.68695251984796)
        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 0.15)[1], 0.50404947485)
        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 0.15)[2], 0.025227988795588)
        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 0.15)[3], -2.55380111351125)
        assert_close(_gbs("c", 100, 100, 2, 0.05, 0.05, 0.25)[4], 50.7636345571413)
        assert_close(_gbs("c", 100, 100, 1, 0.05, 0, 0.15)[5], 44.7179949651117)

        logging.info("Checking that Greeks work for puts")
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 0.15)[0], 5.68695251984796)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 0.15)[1], -0.447179949651)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 0.15)[2], 0.025227988795588)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 0.15)[3], -2.55380111351125)
        assert_close(_gbs("p", 100, 100, 2, 0.05, 0.05, 0.25)[4], 50.7636345571413)
        assert_close(_gbs("p", 100, 100, 1, 0.05, 0, 0.15)[5], -50.4049474849597)

    def test_implied_volatility(self):

        logging.info("Testing at-the-money approximation")
        assert_close(_approx_implied_vol(sign=1, fs=100, x=100, t=1, r=.05, b=0, cp=5),0.131757)
        assert_close(_approx_implied_vol(sign=1, fs=59, x=60, t=0.25, r=.067, b=0.067, cp=2.82),0.239753)

        # Away from the money, it is less precise
        for option_type, x in (("c", 90), ("p", 90), ("c", 110), ("p", 110)):
            price = black_scholes(option_type, 100, x, 1, 0.05, 0.2)[0]
            assert_close(_approx_implied_vol(1 if option_type == "c" else -1, 100, x, 1, 0.05, 0.05, price), 0.2, prec=0.01)

        logging.info("Testing GBS Implied Vol")
        assert_close(_gbs_implied_vol("c", 92.45, 107.5, 0.0876712328767123, 0.00192960198828152, 0, 0.162619795863781),0.3)
        assert_close(_gbs_implied_vol("c", 93.0766666666667, 107.75, 0.164383561643836, 0.00266390125346286, 0, 0.584588840095316),0.2878)
        assert_close(_gbs_implied_vol("c", 93.5333333333333, 107.75, 0.249315068493151, 0.00319934651984034, 0, 1.27026849732877),0.2907)
        assert_close(_gbs_implied_vol("c", 93.8733333333333, 107.75, 0.331506849315069, 0.00350934592318849, 0, 1.97015685523537),0.2929)
        assert_close(_gbs_implied_vol("c", 94.1166666666667, 107.75, 0.416438356164384, 0.00367360967852615, 0, 2.61731599547608),0.2919)
        assert_close(_gbs_implied_vol("p", 94.2666666666667, 107.75, 0.498630136986301, 0.00372609838856132, 0, 16.6074587545269),0.2888)
        assert_close(_gbs_implied_vol("p", 94.3666666666667, 107.75, 0.583561643835616, 0.00370681407974257, 0, 17.1686196701434),0.2923)
        assert_close(_gbs_implied_vol("p", 94.44, 107.75, 0.668493150684932, 0.00364163303865433, 0, 17.6038273793172),0.2908)
        assert_close(_gbs_implied_vol("p", 94.4933333333333, 107.75, 0.750684931506849, 0.00355604221290591, 0, 18.0870982577296),0.2919)
        assert_close(_gbs_implied_vol("p", 94.39, 107.75, 0.917808219178082, 0.00337464630758452, 0, 18.9397688539483),0.2876)

        logging.info("Testing that GBS implied vol works for integer inputs")
        assert_close(_gbs_implied_vol("c", fs=100, x=95, t=1, r=1, b=0, cp=14.6711476484), 1)
        assert_close(_gbs_implied_vol("p", fs=100, x=95, t=1, r=1, b=0, cp=12.8317504425), 1)

        logging.info("Testing American Option implied volatility")
        assert_close(_american_implied_vol("p", fs=90, x=100, t=0.5, r=0.1, b=0, cp=10.54), 0.15, prec=0.01)
        assert_close(_american_implied_vol("p", fs=100, x=100, t=0.5, r=0.1, b=0, cp=6.7661), 0.25, prec=0.0001)
        assert_close(_american_implied_vol("p", fs=110, x=100, t=0.5, r=0.1, b=0, cp=5.8374), 0.35, prec=0.0001)
        assert_close(_american_implied_vol("c", fs=42, x=40, t=0.75, r=0.04, b=-0.04, cp=5.28), 0.35, prec=0.01)
        assert_close(_american_implied_vol("c", fs=90, x=100, t=0.1, r=0.10, b=0, cp=0.02), 0.15, prec=0.01)

        logging.info("Testing that American implied volatility works for integer inputs")
        assert_close(_american_implied_vol("c", fs=100, x=100, t=1, r=0, b=0, cp=13.892), 0.35, prec=0.01)
        assert_close(_american_implied_vol("p", fs=100, x=100, t=1, r=0, b=0, cp=13.892), 0.35, prec=0.01)

    def test_external_interface(self):

        # black_scholes(option_type, fs, x, t, r, v)
        logging.info("Testing: GBS.BlackScholes")
        assert_close(black_scholes("c", 102, 100, 2, 0.05, 0.25)[0], 20.02128028)
        assert_close(black_scholes("p", 102, 100, 2, 0.05, 0.25)[0], 8.50502208)

        # merton(option_type, fs, x, t, r, q, v)
        logging.info("Testing: GBS.Merton")
        assert_close(merton("c", 102, 100, 2, 0.05, 0.01, 0.25)[0], 18.63371484)
        assert_close(merton("p", 102, 100, 2, 0.05, 0.01, 0.25)[0], 9.13719197)

        # black_76(option_type, fs, x, t, r, v)
        logging.info("Testing: GBS.Black76")
        assert_close(black_76("c", 102, 100, 2, 0.05, 0.25)[0], 13.74803567)
        assert_close(black_76("p", 102, 100, 2, 0.05, 0.25)[0], 11.93836083)

        # garman_kohlhagen(option_type, fs, x, t, r, rf, v)
        logging.info("Testing: GBS.garman_kohlhagen")
        assert_close(garman_kohlhagen("c", 102, 100, 2, 0.05, 0.01, 0.25)[0], 18.63371484)
        assert_close(garman_kohlhagen("p", 102, 100, 2, 0.05, 0.01, 0.25)[0], 9.13719197)

        # asian_76(option_type, fs, x, t, t_a, r, v)
        logging.info("Testing: Asian76")
        assert_close(asian_76("c", 102, 100, 2, 1.9, 0.05, 0.25)[0], 13.53508930)
        assert_close(asian_76("p", 102, 100, 2, 1.9, 0.05, 0.25)[0], 11.72541446)

        # kirks_76(option_type, f1, f2, x, t, r, v1, v2, corr)
        logging.info("Testing: Kirks")
        assert_close(kirks_76("c", f1=37.384913362, f2=42.1774, x=3.0, t=0.043055556, r=0, v1=0.608063, v2=0.608063, corr=.8)[0],0.007649192)
        assert_close(kirks_76("p", f1=37.384913362, f2=42.1774, x=3.0, t=0.043055556, r=0, v1=0.608063, v2=0.608063, corr=.8)[0],7.80013583)

    def test_model_validation(self):
        logging.info("Testing GBS.BlackScholes")
        assert_close(black_scholes("c", fs=60, x=65, t=0.25, r=0.08, v=0.30)[0], 2.13336844492)

        logging.info("Testing GBS.Merton")
        assert_close(merton("p", fs=100, x=95, t=0.5, r=0.10, q=0.05, v=0.20)[0], 2.46478764676)

        logging.info("Testing GBS.Black76")
        assert_close(black_76("c", fs=19, x=19, t=0.75, r=0.10, v=0.28)[0], 1.70105072524)

        logging.info("Testing GBS.garman_kohlhagen")
        assert_close(garman_kohlhagen("c", fs=1.56, x=1.60, t=0.5, r=0.06, rf=0.08, v=0.12)[0], 0.0290992531494)

        logging.info("Testing Delta")
        assert_close(black_76("c", fs=105, x=100, t=0.5, r=0.10, v=0.36)[1], 0.5946287)
        assert_close(black_76("p", fs=105, x=100, t=0.5, r=0.10, v=0.36)[1], -0.356601)

        logging.info("Testing Gamma")
        assert_close(black_scholes("c", fs=55, x=60, t=0.75, r=0.10, v=0.30)[2], 0.0278211604769)
        assert_close(black_scholes("p", fs=55, x=60, t=0.75, r=0.10, v=0.30)[2], 0.0278211604769)

        logging.info("Testing Theta")
        assert_close(merton("p", fs=430, x=405, t=0.0833, r=0.07, q=0.05, v=0.20)[3], -31.1923670565)

        logging.info("Testing Vega")
        assert_close(black_scholes("c", fs=55, x=60, t=0.75, r=0.10, v=0.30)[4], 18.9357773496)
        assert_close(black_scholes("p", fs=55, x=60, t=0.75, r=0.10, v=0.30)[4], 18.9357773496)

        logging.info("Testing Rho")
        assert_close(black_scholes("c", fs=72, x=75, t=1, r=0.09, v=0.19)[5], 38.7325050173)

    def test_assert_close_fails_on_mismatch(self):
        with self.assertRaises(AssertionError):
            assert_close(1.0, 1.1)
        with self.assertRaises(AssertionError):
            assert_close(1.0, float("nan"))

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

    def test_rho_of_options_on_futures(self):
        h = 0.0001

        def black(option_type, r):
            return black_76(option_type, 105, 100, 0.75, r, 0.25)

        def asian(option_type, r):
            return asian_76(option_type, 105, 100, 0.75, 0.25, r, 0.25)

        for option_type in "cp":
            for price in (black, asian):
                difference = (price(option_type, 0.05 + h)[0] - price(option_type, 0.05 - h)[0]) / (2 * h)
                assert_close(price(option_type, 0.05)[5], difference, prec=0.0001)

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

    def test_invalid_inputs(self):
        nan = float("nan")
        valid = [100, 100, 1, 0.05, 0.25]
        for i in range(len(valid)):
            args = valid[:i] + [nan] + valid[i + 1:]
            for model in (black_scholes, black_76, american_76):
                with self.assertRaises(GBS_InputError):
                    model("c", *args)

        for call in (lambda: asian_76("c", 100, 100, 1, 0.5, 0.05, 0),
                     lambda: asian_76("c", 100, 100, 1, 1.5, 0.05, 0.25),
                     lambda: asian_76("c", 100, 100, 1, nan, 0.05, 0.25),
                     lambda: kirks_76("c", 110, 100, -100, 1, 0.05, 0.3, 0.3, 0.5),
                     lambda: kirks_76("c", 110, 100, 5, 1, 0.05, 0.3, 0.3, 5),
                     lambda: euro_implied_vol("c", 100, 100, 0, 0.05, 0, 5),
                     lambda: black_scholes("x", *valid)):
            with self.assertRaises(GBS_InputError):
                call()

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



class TestPackage(unittest.TestCase):

    def test_public_names(self):
        # Every function without a leading underscore can be imported from optlib
        functions = {name for name, value in vars(gbs).items()
                     if getattr(value, "__module__", None) == "optlib.gbs" and not name.startswith("_")}
        self.assertEqual(functions, set(optlib.__all__))
        for name in optlib.__all__:
            self.assertIs(getattr(optlib, name), getattr(gbs, name))


class TestArrays(unittest.TestCase):

    @staticmethod
    def contracts(size):
        random = np.random.default_rng(1)
        return {"option_type": random.choice(["c", "p"], size), "fs": random.uniform(80, 120, size),
                "x": random.uniform(80, 120, size), "t": random.uniform(0.05, 2, size),
                "r": random.uniform(-0.01, 0.08, size), "q": random.uniform(0, 0.06, size),
                "v": random.uniform(0.01, 0.8, size)}

    def calls(self, size):
        """Every public function, with one argument per row"""
        random = np.random.default_rng(2)
        data = self.contracts(size)
        option_type, fs, x, t, r, q, v = data.values()
        spread = (option_type, fs, random.uniform(50, 90, size), random.uniform(-5, 30, size), t, r, v + 0.1,
                  random.uniform(0.1, 0.6, size), random.uniform(-0.5, 0.9, size))
        calls = [(gbs.black_scholes, (option_type, fs, x, t, r, v)),
                 (gbs.merton, (option_type, fs, x, t, r, q, v)),
                 (gbs.black_76, (option_type, fs, x, t, r, v)),
                 (gbs.garman_kohlhagen, (option_type, fs, x, t, r, q, v)),
                 (gbs.asian_76, (option_type, fs, x, t, t * random.uniform(0, 1, size), r, v)),
                 (gbs.kirks_76, spread),
                 (gbs.kirks_76_greeks, spread),
                 (gbs.american, (option_type, fs, x, t, r, q, v)),
                 (gbs.american_76, (option_type, fs, x, t, r, v))]
        v = np.maximum(v, 0.2)
        return calls + [
            (gbs.euro_implied_vol, (option_type, fs, x, t, r, q, gbs.merton(option_type, fs, x, t, r, q, v)[0])),
            (gbs.euro_implied_vol_76, (option_type, fs, x, t, r, gbs.black_76(option_type, fs, x, t, r, v)[0])),
            (gbs.amer_implied_vol, (option_type, fs, x, t, r, q, gbs.american(option_type, fs, x, t, r, q, v)[0])),
            (gbs.amer_implied_vol_76, (option_type, fs, x, t, r, gbs.american_76(option_type, fs, x, t, r, v)[0]))]

    def test_rows_are_the_same_as_single_options(self):
        for model, args in self.calls(40):
            with self.subTest(model.__name__):
                try:
                    result = model(*args)
                except GBS_CalculationError:
                    self.fail("arrays do not raise exceptions")
                for i, row in enumerate(zip(*(column.tolist() for column in args))):
                    try:
                        single = model(*row)
                    except GBS_CalculationError:
                        single = math.nan
                    self.assertIsInstance(np.atleast_1d(single)[0], float)
                    np.testing.assert_allclose(np.transpose(result)[i], single, rtol=1e-9, atol=1e-9)

    def test_shapes(self):
        # One number per row and per column gives a table
        strikes = np.array([90, 100, 110])
        volatilities = np.array([[0.2], [0.4]])
        for model in (merton, american):
            result = model("p", 100, strikes, 1, 0.05, 0.02, volatilities)
            self.assertEqual([output.shape for output in result], [(2, 3)] * 6)
            assert_close(result[1][1, 2], model("p", 100, 110, 1, 0.05, 0.02, 0.4)[1])
        self.assertEqual(amer_implied_vol("c", 100, strikes, 1, 0.05, 0.02, [[15], [20]]).shape, (2, 3))

        # Lists, one row, and no rows at all
        self.assertEqual(black_76(["c", "p"], 100, 100, 1, [0.05, 0.04], 0.2)[0].shape, (2,))
        self.assertEqual(american(["c"], 100, 100, 1, 0.05, 0, 0.2)[0].shape, (1,))
        self.assertEqual(kirks_76_greeks([], 100, 90, 5, 1, 0.05, 0.2, 0.2, 0.5).delta_f1.shape, (0,))

        # Numbers only
        self.assertIsInstance(american("c", 100, 100, 1, 0.05, 0, 0.2)[0], float)
        self.assertIsInstance(euro_implied_vol("c", 100, 100, 1, 0.05, 0, 10), float)

    def test_inputs_do_not_change(self):
        for model, args in self.calls(20):
            copies = [column.copy() for column in args]
            model(*args)
            for column, copy in zip(args, copies):
                np.testing.assert_array_equal(column, copy)

    def test_chunks_and_threads(self):
        # The result does not depend on how the rows are divided. An invalid row in each part has to stay in its place
        calls = self.calls(1000)
        for _, args in calls:
            args[1][[0, 333, 999]] = -1
        settings = gbs.MAX_THREADS, gbs._CHUNK, gbs._THREAD_CHUNK
        try:
            for model, args in calls:
                with self.subTest(model.__name__), self.assertLogs("optlib", "WARNING"):
                    gbs.MAX_THREADS, gbs._CHUNK, gbs._THREAD_CHUNK = 1, 10 ** 6, 10 ** 6
                    expected = np.array(model(*args))
                    self.assertTrue(np.isnan(expected[..., [0, 333, 999]]).all())
                    for gbs.MAX_THREADS, gbs._CHUNK, gbs._THREAD_CHUNK in ((1, 70, 10 ** 6), (4, 70, 150)):
                        np.testing.assert_allclose(model(*args), expected, rtol=1e-9, atol=1e-9)
        finally:
            gbs.MAX_THREADS, gbs._CHUNK, gbs._THREAD_CHUNK = settings

    def test_failed_rows(self):
        types = ["c", "p", "x", "p", "c", "c"]
        strikes = [90, 100, 110, float("nan"), 100, 95]
        volatilities = [0.2, 5, 0.2, 0.2, 7, 0.3]

        with self.assertLogs("optlib", "WARNING") as logs:
            result = american(types, 100, strikes, 1, 0.05, 0, volatilities)
        self.assertEqual(np.isnan(result).all(axis=0).tolist(), [False, True, True, True, True, False])
        assert_close(result[0][5], american("c", 100, 95, 1, 0.05, 0, 0.3)[0])
        self.assertEqual([record.getMessage() for record in logs.records], [
            "american: 4 of 6 rows failed, their results are NaN: 2 with an invalid Implied Volatility (V), "
            "1 with an invalid option_type, 1 with NaN for Strike Price (X)"])

        with self.assertLogs("optlib", "DEBUG") as logs:
            american(types, 100, strikes, 1, 0.05, 0, volatilities)
        details = [record.getMessage() for record in logs.records if record.levelname == "DEBUG"]
        self.assertEqual(len(details), 4)
        self.assertEqual(details[0], "american: row 1: Invalid Input Implied Volatility (V) = 5.0. "
                                     "Acceptable range for inputs is 0.005 to 2")

    def test_failed_implied_volatility(self):
        prices = np.array([[12.0, 0.0], [float("nan"), 150.0]])
        for implied_vol in (euro_implied_vol, amer_implied_vol):
            with self.assertLogs("optlib", "DEBUG") as logs:
                result = implied_vol("c", 100, 100, 1, 0.05, 0, prices)
            self.assertEqual(np.isnan(result).tolist(), [[False, True], [True, True]])
            messages = [record.getMessage() for record in logs.records]
            self.assertIn("3 of 4 rows failed, their results are NaN: 2 with a price that no volatility explains, "
                          "1 with NaN for the option price", messages[0])
            self.assertIn("row (0, 1): No implied volatility for an option price of 0.0", messages[1])

    def test_valid_rows_do_not_log(self):
        logger = logging.getLogger("optlib.gbs")
        with self.assertLogs(logger, "DEBUG") as logs:
            logger.warning("assertLogs needs a message")
            for model, args in self.calls(10)[:9]:
                model(*args)
        self.assertEqual(len(logs.records), 1)


if __name__ == "__main__":
    unittest.main()
