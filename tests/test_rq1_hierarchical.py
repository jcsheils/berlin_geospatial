import datetime as dt
import unittest

import pandas as pd

from analysis import rq1_hierarchical as h


class CalendarTest(unittest.TestCase):
    def test_easter_dates(self):
        self.assertEqual(h.easter(2020), dt.date(2020, 4, 12))
        self.assertEqual(h.easter(2024), dt.date(2024, 3, 31))
        self.assertEqual(h.easter(2025), dt.date(2025, 4, 20))

    def test_berlin_holidays_in_season(self):
        days = h.berlin_holidays([2020, 2025])
        for day in (dt.date(2020, 5, 8), dt.date(2020, 5, 21), dt.date(2020, 6, 1),
                    dt.date(2025, 4, 18), dt.date(2025, 4, 21), dt.date(2025, 5, 8), dt.date(2025, 5, 29), dt.date(2025, 6, 9)):
            self.assertIn(day, days)
        self.assertNotIn(dt.date(2021, 5, 8), h.berlin_holidays([2021]))


class PersistenceTest(unittest.TestCase):
    def test_first_log_of_each_tree_and_season(self):
        logs = pd.DataFrame({
            "tree_id": ["a", "a", "a", "b", "a"],
            "year": [2020, 2020, 2020, 2020, 2021],
            "date": [dt.date(2020, 6, 3), dt.date(2020, 5, 1), dt.date(2020, 5, 1), dt.date(2020, 7, 1), dt.date(2021, 4, 2)],
        })
        flagged = first_of_season_sorted(logs)
        self.assertEqual(flagged["first"].tolist(), [True, False, False, True, True])


def first_of_season_sorted(logs):
    out = h.first_of_season(logs)
    return out.sort_values(["tree_id", "year", "date"], kind="stable")


if __name__ == "__main__":
    unittest.main()
