import logging
import unittest

from helpers import assert_close
from optlib import black_76, black_scholes, garman_kohlhagen, merton
from optlib._european import gbs


class TestEuropean(unittest.TestCase):

    def test_generalized_black_scholes(self):

        logging.info("Testing GBS Premium")
        assert_close(gbs("c", 100, 95, 0.00273972602739726, 0.000751040922831883, 0, 0.2)[0], 4.99998980469552)
        assert_close(gbs("c", 92.45, 107.5, 0.0876712328767123, 0.00192960198828152, 0, 0.3)[0], 0.162619795863781)
        assert_close(gbs("c", 93.0766666666667, 107.75, 0.164383561643836, 0.00266390125346286, 0, 0.2878)[0],
                    0.584588840095316)
        assert_close(gbs("c", 93.5333333333333, 107.75, 0.249315068493151, 0.00319934651984034, 0, 0.2907)[0],
                    1.27026849732877)
        assert_close(gbs("c", 93.8733333333333, 107.75, 0.331506849315069, 0.00350934592318849, 0, 0.2929)[0],
                    1.97015685523537)
        assert_close(gbs("c", 94.1166666666667, 107.75, 0.416438356164384, 0.00367360967852615, 0, 0.2919)[0],
                    2.61731599547608)
        assert_close(gbs("p", 94.2666666666667, 107.75, 0.498630136986301, 0.00372609838856132, 0, 0.2888)[0],
                    16.6074587545269)
        assert_close(gbs("p", 94.3666666666667, 107.75, 0.583561643835616, 0.00370681407974257, 0, 0.2923)[0],
                    17.1686196701434)
        assert_close(gbs("p", 94.44, 107.75, 0.668493150684932, 0.00364163303865433, 0, 0.2908)[0], 17.6038273793172)
        assert_close(gbs("p", 94.4933333333333, 107.75, 0.750684931506849, 0.00355604221290591, 0, 0.2919)[0],
                    18.0870982577296)
        assert_close(gbs("p", 94.49, 107.75, 0.835616438356164, 0.00346100468320478, 0, 0.2901)[0], 18.5149895730975)
        assert_close(gbs("p", 94.39, 107.75, 0.917808219178082, 0.00337464630758452, 0, 0.2876)[0], 18.9397688539483)

        logging.info("Testing that valuation works for integer inputs")
        assert_close(gbs("c", fs=100, x=95, t=1, r=1, b=0, v=1)[0], 14.6711476484)
        assert_close(gbs("p", fs=100, x=95, t=1, r=1, b=0, v=1)[0], 12.8317504425)

        logging.info("Testing valuation works at minimum/maximum values for T")
        assert_close(gbs("c", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.376962465712609)
        assert_close(gbs("p", 100, 100, 0.00396825396825397, 0.000771332656950173, 0, 0.15)[0], 0.376962465712609)
        assert_close(gbs("c", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 0.817104022604705)
        assert_close(gbs("p", 100, 100, 100, 0.042033868311581, 0, 0.15)[0], 0.817104022604705)

        logging.info("Testing valuation works at minimum/maximum values for X")
        assert_close(gbs("c", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 99.660325245681)
        assert_close(gbs("p", 100, 0.01, 1, 0.00330252458693489, 0, 0.15)[0], 0)
        assert_close(gbs("c", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 0)
        assert_close(gbs("p", 100, 2147483248, 1, 0.00330252458693489, 0, 0.15)[0], 2140402730.16601)

        logging.info("Testing valuation works at minimum/maximum values for F/S")
        assert_close(gbs("c", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0)
        assert_close(gbs("p", 0.01, 100, 1, 0.00330252458693489, 0, 0.15)[0], 99.660325245681)
        assert_close(gbs("c", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 2140402730.16601)
        assert_close(gbs("p", 2147483248, 100, 1, 0.00330252458693489, 0, 0.15)[0], 0)

        logging.info("Testing valuation works at minimum/maximum values for b")
        assert_close(gbs("c", 100, 100, 1, 0.05, -1, 0.15)[0], 1.62505648981223E-11)
        assert_close(gbs("p", 100, 100, 1, 0.05, -1, 0.15)[0], 60.1291675389721)
        assert_close(gbs("c", 100, 100, 1, 0.05, 1, 0.15)[0], 163.448023481557)
        assert_close(gbs("p", 100, 100, 1, 0.05, 1, 0.15)[0], 4.4173615264761E-11)

        logging.info("Testing valuation works at minimum/maximum values for r")
        assert_close(gbs("c", 100, 100, 1, -1, 0, 0.15)[0], 16.2513262267156)
        assert_close(gbs("p", 100, 100, 1, -1, 0, 0.15)[0], 16.2513262267156)
        assert_close(gbs("c", 100, 100, 1, 1, 0, 0.15)[0], 2.19937783786316)
        assert_close(gbs("p", 100, 100, 1, 1, 0, 0.15)[0], 2.19937783786316)

        logging.info("Testing valuation works at minimum/maximum values for V")
        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 0.005)[0], 0.189742620249)
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 0.005)[0], 0.189742620249)

        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 1)[0], 36.424945370234)
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 1)[0], 36.424945370234)

        logging.info("Checking that Greeks work for calls")
        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 0.15)[0], 5.68695251984796)
        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 0.15)[1], 0.50404947485)
        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 0.15)[2], 0.025227988795588)
        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 0.15)[3], -2.55380111351125)
        assert_close(gbs("c", 100, 100, 2, 0.05, 0.05, 0.25)[4], 50.7636345571413)
        assert_close(gbs("c", 100, 100, 1, 0.05, 0, 0.15)[5], 44.7179949651117)

        logging.info("Checking that Greeks work for puts")
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 0.15)[0], 5.68695251984796)
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 0.15)[1], -0.447179949651)
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 0.15)[2], 0.025227988795588)
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 0.15)[3], -2.55380111351125)
        assert_close(gbs("p", 100, 100, 2, 0.05, 0.05, 0.25)[4], 50.7636345571413)
        assert_close(gbs("p", 100, 100, 1, 0.05, 0, 0.15)[5], -50.4049474849597)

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

    def test_rho_of_options_on_futures(self):
        h = 0.0001
        for option_type in "cp":
            difference = (black_76(option_type, 105, 100, 0.75, 0.05 + h, 0.25)[0]
                          - black_76(option_type, 105, 100, 0.75, 0.05 - h, 0.25)[0]) / (2 * h)
            assert_close(black_76(option_type, 105, 100, 0.75, 0.05, 0.25)[5], difference, prec=0.0001)


if __name__ == "__main__":
    unittest.main()
