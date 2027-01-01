import pathlib
import pickle
import unittest
from unittest import mock

import numpy as np

import optlib
from optlib import _engine, gbs


class TestPackage(unittest.TestCase):

    def test_public_names(self):
        # Everything in __all__ exists, and can be imported from optlib.gbs too, as in versions before 1.0
        for name in optlib.__all__:
            self.assertIs(getattr(optlib, name), getattr(gbs, name))

        # All other files and folders are private
        folder = pathlib.Path(optlib.__file__).parent
        public = {path.stem for path in folder.iterdir() if not path.name.startswith("_")}
        self.assertEqual(public, {"gbs"})

    def test_models_with_cost_of_carry(self):
        # These are not in optlib.__all__, but they have a fixed interface
        args = ("p", 100, 95, 0.5, 0.05, 0.03)
        self.assertEqual(gbs._gbs(*args, 0.25), optlib.merton("p", 100, 95, 0.5, 0.05, 0.02, 0.25))
        self.assertEqual(gbs._american_option(*args, 0.25), optlib.american("p", 100, 95, 0.5, 0.05, 0.02, 0.25))
        self.assertAlmostEqual(gbs._gbs_implied_vol(*args, gbs._gbs(*args, 0.25)[0]), 0.25, places=4)
        self.assertAlmostEqual(gbs._american_implied_vol(*args, gbs._american_option(*args, 0.25)[0]), 0.25, places=4)

    def test_max_threads(self):
        # Programs change this variable, so the calculation has to use it
        prices = np.linspace(80, 120, 2 * _engine._THREAD_CHUNK)
        for max_threads, calls in ((1, 0), (2, 1)):
            with mock.patch.object(gbs, "MAX_THREADS", max_threads), \
                    mock.patch.object(_engine, "ThreadPoolExecutor", wraps=_engine.ThreadPoolExecutor) as pool:
                optlib.black_76("c", prices, 100, 1, 0.05, 0.2)
            self.assertEqual(pool.call_count, calls)

    def test_pickle(self):
        # Results that were stored by another version can be loaded, so they do not contain the name of a private file
        result = optlib.kirks_76_greeks("c", 100, 90, 5, 1, 0.05, 0.3, 0.25, 0.6)
        stored = pickle.dumps(result)
        self.assertEqual(pickle.loads(stored), result)
        self.assertIn(b"optlib.gbs", stored)
        self.assertNotIn(b"_spread", stored)


if __name__ == "__main__":
    unittest.main()
