import datetime as dt
import math
import unittest

import numpy as np
import pandas as pd

from analysis import rq1_extensions as x


class SchoolHolidayTest(unittest.TestCase):
    def test_summer_holidays_run_thursday_to_friday_six_weeks_later(self):
        summer = x.school_holidays("summer")
        for year in range(2020, 2026):
            # KMK lists Saturday 6 September as the last day in 2025.
            self.assertEqual(sum(d.year == year for d in summer), 45 if year == 2025 else 44)
        self.assertIn(dt.date(2023, 7, 13), summer)
        self.assertNotIn(dt.date(2023, 7, 12), summer)
        self.assertIn(dt.date(2025, 9, 6), summer)

    def test_other_holidays_include_free_days(self):
        other = x.school_holidays("other")
        for day in (dt.date(2020, 5, 22), dt.date(2022, 6, 7), dt.date(2024, 4, 5), dt.date(2025, 5, 2), dt.date(2025, 6, 10)):
            self.assertIn(day, other)
        self.assertNotIn(dt.date(2024, 4, 6), other)
        self.assertFalse(other & x.school_holidays("summer"))


class CoverageTest(unittest.TestCase):
    def test_citywide_zero_probability_is_product_of_unit_zeros(self):
        mu, theta = np.array([0.5, 2.0, 0.1, 3.0]), 0.7
        day = np.array([1, 1, 2, 2])
        got = x.citywide_zero_log_probability(mu, theta, day)
        zero = (theta / (theta + mu)) ** theta
        self.assertAlmostEqual(math.exp(got[1]), zero[0] * zero[1])
        self.assertAlmostEqual(math.exp(got[2]), zero[2] * zero[3])

    def test_longest_zero_run_counts_consecutive_days(self):
        days = [dt.date(2021, 5, 1) + dt.timedelta(days=i) for i in range(8)]
        observed = pd.Series([0, 3, 0, 0, 0, 2, 0, 0], index=days)
        self.assertEqual(x.longest_zero_run(observed), 3)
        self.assertEqual(x.longest_zero_run(pd.Series([1, 2], index=days[:2])), 0)


if __name__ == "__main__":
    unittest.main()
