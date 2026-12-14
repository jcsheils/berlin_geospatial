import json
import unittest

import numpy as np
import pandas as pd

from analysis import care_limits
from analysis import rq2_care_limit as t
from analysis import rq2_report as report


def seasons(shares: dict, per_cell: int = 100) -> pd.DataFrame:
    """Tree-seasons in which `shares[district][age]` percent of the trees have a log."""
    frames = []
    for district, by_age in shares.items():
        for age, share in by_age.items():
            y = np.zeros(per_cell)
            y[:round(per_cell * share / 100)] = 100
            frames.append(pd.DataFrame({"district": district, "plr_id": "p", "year": 2024, "age": age, "any_log": y,
                                        "limit": care_limits.in_season(district, 2024)}))
    return pd.concat(frames, ignore_index=True)


class LimitTest(unittest.TestCase):
    def test_every_district_is_covered_once(self):
        names = [*care_limits.CURRENT, *care_limits.NOT_STATED]
        self.assertEqual((len(names), len(set(names))), (12, 12))

    def test_limits_change_with_the_season(self):
        self.assertEqual([care_limits.in_season("Pankow", y) for y in (2022, 2023)], [12, 11])
        self.assertEqual([care_limits.in_season("Tempelhof-Schöneberg", y) for y in (2022, 2023)], [10, 12])
        self.assertIsNone(care_limits.in_season("Spandau", 2024))

    def test_document_states_the_limits_used(self):
        text = (t.ROOT / "docs/municipal_care_limits.md").read_text()
        for district, limit in care_limits.CURRENT.items():
            self.assertIn(f"| {district} | {limit} |", text)


class ContrastTest(unittest.TestCase):
    def test_contrast_is_the_difference_of_the_two_changes(self):
        frame = seasons({"Neukölln": {9: 10, 10: 10, 11: 9, 12: 9}, "Friedrichshain-Kreuzberg": {9: 20, 10: 20, 11: 15, 12: 15}})
        out = t.contrast(frame, (9, 10), (11, 12), reps=20)
        self.assertAlmostEqual(out["estimate"], (9 - 10) - (15 - 20))

    def test_only_tempelhof_seasons_with_the_later_limit_are_used(self):
        frame = pd.DataFrame({"district": ["Tempelhof-Schöneberg"] * 2 + ["Pankow", "Lichtenberg"], "limit": [10.0, 12.0, 11.0, 10.0]})
        np.testing.assert_array_equal(t.group(frame), [np.nan, 0, np.nan, 1])

    def test_model_finds_a_step_at_the_limit(self):
        ages = range(3, 16)
        step = {d: {a: 20 + 10 * (a > limit) for a in ages} for d, limit in care_limits.CURRENT.items()}
        self.assertAlmostEqual(t.model(seasons(step), reps=5)["estimate"], 10)
        self.assertAlmostEqual(t.model(seasons({d: {a: 20 for a in ages} for d in care_limits.CURRENT}), reps=5)["estimate"], 0)

    def test_ratio_model_finds_a_proportional_step(self):
        ages = range(3, 16)
        step = {d: {a: 20 * (2 if a > limit else 1) for a in ages} for d, limit in care_limits.CURRENT.items()}
        self.assertAlmostEqual(t.model(seasons(step), reps=5, as_ratio=True)["estimate"], 2)


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(t.OUT.read_text())

    def test_estimate_follows_from_the_four_shares(self):
        for name in ("main", "placebo_two_years_earlier"):
            row = self.record[name]
            change = [row[g]["older"] - row[g]["younger"] for g in ("stop_at_10", "go_on_to_12")]
            self.assertAlmostEqual(row["estimate"], change[0] - change[1], delta=0.03)

    def test_record_uses_the_current_limits_and_files(self):
        self.assertEqual(self.record["limits"]["current"], care_limits.CURRENT)
        self.assertEqual(self.record["inputs_sha256"]["raw_logs"], t.sha256(t.one_year.RAW_LOGS))
        self.assertEqual(self.record["inputs_sha256"]["areas"], t.sha256(t.AREAS))

    def test_report_tables_are_current(self):
        path = report.LIMIT / "report.md"
        before = path.read_text()
        self.assertEqual(report.fill(before, report.LIMIT_TABLES, self.record), before)


if __name__ == "__main__":
    unittest.main()
