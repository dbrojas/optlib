import unittest

from helpers import assert_close


class TestHelpers(unittest.TestCase):

    def test_assert_close_fails_on_mismatch(self):
        with self.assertRaises(AssertionError):
            assert_close(1.0, 1.1)
        with self.assertRaises(AssertionError):
            assert_close(1.0, float("nan"))


if __name__ == "__main__":
    unittest.main()
