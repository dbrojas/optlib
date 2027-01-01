import logging
import math
import unittest

import numpy as np

import optlib
from helpers import assert_close
from optlib import (
    GBS_CalculationError,
    GBS_InputError,
    _engine,
    amer_implied_vol,
    american,
    american_76,
    asian_76,
    black_76,
    black_scholes,
    euro_implied_vol,
    gbs,
    kirks_76,
    kirks_76_greeks,
    merton,
)


class TestEngine(unittest.TestCase):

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
        calls = [(optlib.black_scholes, (option_type, fs, x, t, r, v)),
                 (optlib.merton, (option_type, fs, x, t, r, q, v)),
                 (optlib.black_76, (option_type, fs, x, t, r, v)),
                 (optlib.garman_kohlhagen, (option_type, fs, x, t, r, q, v)),
                 (optlib.asian_76, (option_type, fs, x, t, t * random.uniform(0, 1, size), r, v)),
                 (optlib.kirks_76, spread),
                 (optlib.kirks_76_greeks, spread),
                 (optlib.american, (option_type, fs, x, t, r, q, v)),
                 (optlib.american_76, (option_type, fs, x, t, r, v))]
        v = np.maximum(v, 0.2)
        return calls + [
            (optlib.euro_implied_vol, (option_type, fs, x, t, r, q, optlib.merton(option_type, fs, x, t, r, q, v)[0])),
            (optlib.euro_implied_vol_76, (option_type, fs, x, t, r, optlib.black_76(option_type, fs, x, t, r, v)[0])),
            (optlib.amer_implied_vol, (option_type, fs, x, t, r, q, optlib.american(option_type, fs, x, t, r, q, v)[0])),
            (optlib.amer_implied_vol_76, (option_type, fs, x, t, r, optlib.american_76(option_type, fs, x, t, r, v)[0]))]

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
        settings = gbs.MAX_THREADS, _engine._CHUNK, _engine._THREAD_CHUNK
        try:
            for model, args in calls:
                with self.subTest(model.__name__), self.assertLogs("optlib", "WARNING"):
                    gbs.MAX_THREADS, _engine._CHUNK, _engine._THREAD_CHUNK = 1, 10 ** 6, 10 ** 6
                    expected = np.array(model(*args))
                    self.assertTrue(np.isnan(expected[..., [0, 333, 999]]).all())
                    for gbs.MAX_THREADS, _engine._CHUNK, _engine._THREAD_CHUNK in ((1, 70, 10 ** 6), (4, 70, 150)):
                        np.testing.assert_allclose(model(*args), expected, rtol=1e-9, atol=1e-9)
        finally:
            gbs.MAX_THREADS, _engine._CHUNK, _engine._THREAD_CHUNK = settings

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
