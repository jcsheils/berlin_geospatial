import unittest

from analysis import rq3_exploratory as ex


class HolmTest(unittest.TestCase):
    def test_adjusts_in_order_and_stays_monotone(self):
        adjusted = ex.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(adjusted["a"], 0.03)
        self.assertAlmostEqual(adjusted["c"], 0.06)
        self.assertAlmostEqual(adjusted["b"], 0.06)

    def test_caps_at_one(self):
        self.assertEqual(ex.holm({"a": 0.6, "b": 0.9}), {"a": 1.0, "b": 1.0})


if __name__ == "__main__":
    unittest.main()
