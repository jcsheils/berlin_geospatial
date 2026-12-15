import json
import math
import unittest

import pandas as pd

from analysis import rq3_bounds as b


class ReadingTest(unittest.TestCase):
    def test_turn_flips_estimate_and_intervals(self):
        self.assertEqual(b.turn(-0.21, [-0.86, 0.40], [-0.7, 0.3], -1), (0.21, [-0.40, 0.86], [-0.3, 0.7]))
        self.assertEqual(b.turn(0.17, [-2.05, 2.46], [-1.6, 2.0], +1), (0.17, [-2.05, 2.46], [-1.6, 2.0]))

    def test_the_four_readings_of_the_four_year_plan(self):
        self.assertEqual(b.read(0.2, [0.1, 0.3], [0.12, 0.28], 0.5)["reading"], "Better with care, by less than Δ")
        self.assertEqual(b.read(0.6, [0.1, 1.1], [0.2, 1.0], 0.5)["reading"], "Better with care; whether by Δ or more stays open")
        self.assertEqual(b.read(0.0, [-0.3, 0.3], [-0.25, 0.25], 0.5)["reading"], "No benefit detected; a benefit of Δ or more is ruled out")
        self.assertEqual(b.read(0.2, [-0.4, 0.9], [-0.3, 0.7], 0.5)["reading"], "Inconclusive")
        self.assertEqual(b.read(-0.5, [-0.9, -0.1], [-0.8, -0.2], 0.5)["reading"], "Worse with care")

    def test_largest_benefit_is_the_upper_end_of_the_90_interval(self):
        r = b.read(0.2, [-0.4, 0.9], [-0.3, 0.7], 0.5)
        self.assertEqual(r["largest_benefit_not_ruled_out"], 0.7)
        self.assertTrue(r["harm_of_delta_ruled_out"])


class UnloggedTest(unittest.TestCase):
    def test_contamination_scales_estimate_and_bounds(self):
        out = b.unlogged(b.read(0.2, [-0.4, 0.9], [-0.3, 0.7], 0.5), 0.5)
        half = out["by_share"]["0.5"]
        self.assertAlmostEqual(half["benefit"], 0.4)
        self.assertEqual([round(v, 6) for v in half["ci95"]], [-0.8, 1.8])
        self.assertAlmostEqual(out["share_at_which_estimate_reaches_delta"], 0.6)
        self.assertIsNone(out["test_b_holds_up_to_share"])

    def test_test_b_holds_until_the_scaled_bound_reaches_delta(self):
        out = b.unlogged(b.read(0.0, [-0.3, 0.3], [-0.25, 0.25], 0.5), 0.5)
        self.assertAlmostEqual(out["test_b_holds_up_to_share"], 0.5)
        self.assertIsNone(out["share_at_which_estimate_reaches_delta"])
        self.assertTrue(out["by_share"]["0.25"]["test_b_benefit_of_delta_ruled_out"])
        self.assertFalse(b.unlogged(b.read(0.0, [-0.3, 0.3], [-0.25, 0.3], 0.5), 0.5)["by_share"]["0.5"]["test_b_benefit_of_delta_ruled_out"])


class MunicipalCareTest(unittest.TestCase):
    def test_past_care_in_2025_uses_the_stated_age(self):
        trees = pd.DataFrame({"district": ["Neukölln", "Neukölln", "Spandau", "Mitte"], "age": [11, 10, 14, 6]})
        got = b.past_care_2025(trees).tolist()
        self.assertEqual(got[:2] + got[3:], [True, False, True])
        self.assertTrue(math.isnan(got[2]))

    def test_past_care_throughout_needs_every_season(self):
        trees = pd.DataFrame({"district": ["Neukölln", "Neukölln", "Tempelhof-Schöneberg", "Marzahn-Hellersdorf"],
                              "planting_year": [2009, 2010, 2009, 2000]})
        got = b.past_care_throughout(trees).tolist()
        # Neukölln stops at 10: planted 2009 is 11 in 2020, planted 2010 is only 10.
        # Tempelhof-Schöneberg went from 10 to 12 in 2023: planted 2009 is 14 then, still past it.
        self.assertEqual(got[:3], [True, False, True])
        self.assertTrue(math.isnan(got[3]))


class ReportTest(unittest.TestCase):
    def test_report_tables_are_current(self):
        record, report = b.OUT / "result.json", b.OUT / "report.md"
        if not record.exists() or not report.exists():
            self.skipTest("no recorded result")
        text = report.read_text()
        self.assertEqual(b.update(text, json.loads(record.read_text())), text)

    def test_every_archived_interval_was_reproduced(self):
        record = b.OUT / "result.json"
        if not record.exists():
            self.skipTest("no recorded result")
        self.assertTrue(all(r["reproduces_archived_ci95"] for r in json.loads(record.read_text())["survival"].values()))


if __name__ == "__main__":
    unittest.main()
