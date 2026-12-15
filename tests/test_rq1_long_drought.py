import datetime as dt
import json
import unittest

import numpy as np
import pandas as pd

from analysis import rq1_long_drought as ld


class SegmentTest(unittest.TestCase):
    def test_segments_are_weeks_of_each_part_of_the_spell(self):
        got = ld.segments(np.array([0.0, 7.0, 10.0, 14.0, 21.0]))
        expected = np.array([[0, 0, 0], [7, 0, 0], [7, 3, 0], [7, 7, 0], [7, 7, 7]]) / 7
        np.testing.assert_allclose(got, expected)

    def test_piecewise_spec_replaces_only_the_dry_spell_spline(self):
        days = 40
        frame = pd.DataFrame({
            "bzr_id": [1] * days, "date": [dt.date(2022, 6, 1) + dt.timedelta(days=i) for i in range(days)],
            "year": 2022, "weekday": [i % 7 for i in range(days)], "holiday": False, "doy": np.arange(152, 152 + days),
            "air_temperature_max_c": np.linspace(15, 35, days), "antecedent_dry_days": np.arange(days) % 25,
            "rainfall_mm": 0.0, "previous_day_rain_mm": 0.0,
        })
        X, names = ld.PiecewiseDry(frame).fixed(frame)
        base_X, base_names = ld.h.Spec(frame).fixed(frame)
        self.assertFalse([n for n in names if n.startswith("dry_") and n[4:].isdigit()])
        self.assertEqual(names[-3:], ld.SEGMENT_NAMES)
        self.assertEqual(X.shape[1], base_X.shape[1] - sum(n.startswith("dry_") for n in base_names) + 3)


class HolmTest(unittest.TestCase):
    def test_holm_is_monotone(self):
        got = ld.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(got["a"], 0.03)
        self.assertAlmostEqual(got["c"], 0.06)
        self.assertAlmostEqual(got["b"], 0.06)


class ReportTest(unittest.TestCase):
    def test_report_tables_are_current(self):
        record, report = ld.OUT / "result.json", ld.OUT / "report.md"
        if not record.exists() or not report.exists():
            self.skipTest("no recorded result")
        text = report.read_text()
        self.assertEqual(ld.update(text, json.loads(record.read_text())), text)


if __name__ == "__main__":
    unittest.main()
