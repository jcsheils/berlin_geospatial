import json
import unittest

import pandas as pd

from analysis import rq2_reach as t
from analysis import rq2_report as report


def rows(cells: list[tuple]) -> pd.DataFrame:
    """One row per tree-season from (planning area, pump group, trees, trees with a log)."""
    frames = [pd.DataFrame({"plr_id": area, "year": 2024, "pump": pump, "any_log": [100.0] * logged + [0.0] * (n - logged)})
              for area, pump, n, logged in cells]
    return pd.concat(frames, ignore_index=True)


class RatioTest(unittest.TestCase):
    def test_ratio_of_shares(self):
        data = rows([("a", "near", 100, 20), ("b", "far", 100, 5), ("c", "near", 100, 20), ("d", "far", 100, 5)])
        out = t.ratio(data, "pump", "far", "near", reps=50)
        self.assertEqual((out["ratio"], out["reached_pct"]), (0.25, [5.0, 20.0]))

    def test_within_areas_removes_differences_between_areas(self):
        """Pumps stand in the busy area, but make no difference inside either area."""
        data = rows([("busy", "near", 300, 60), ("busy", "far", 100, 20), ("quiet", "near", 100, 2), ("quiet", "far", 300, 6)])
        self.assertLess(t.ratio(data, "pump", "far", "near", reps=20)["ratio"], 0.5)
        inside = t.within_areas(data, "pump", "far", "near", reps=20)
        self.assertEqual((inside["ratio"], inside["planning_areas_with_both"]), (1.0, 2))

    def test_areas_with_one_group_do_not_enter_the_comparison_within_areas(self):
        data = rows([("a", "near", 100, 20), ("a", "far", 100, 10), ("b", "far", 100, 90)])
        self.assertEqual(t.within_areas(data, "pump", "far", "near", reps=20)["ratio"], 0.5)

    def test_readings(self):
        self.assertEqual([t.read(*ci) for ci in ((0.85, 1.2), (0.3, 0.7), (1.3, 2.0), (0.7, 1.3))],
                         ["about equal", "reached less", "reached more", "unresolved"])


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(t.OUT.read_text())

    def test_groups_add_up_to_the_population(self):
        total = self.record["population"]["tree_seasons"]
        for name in ("heat", "pump", "band", "status"):
            self.assertEqual(sum(g["tree_seasons"] for g in self.record["groups"][name]), total, name)
        self.assertEqual(sum(g["tree_seasons"] for g in self.record["need_and_water"]), total)

    def test_population_is_the_one_used_for_targeting(self):
        targeting = json.loads((t.ROOT / "output/rq4_targeting/inputs.json").read_text())
        self.assertEqual(self.record["watered_young_trees"]["all"]["trees"], targeting["inputs"]["trees"])

    def test_record_matches_the_files_it_names(self):
        for name, digest in self.record["inputs_sha256"].items():
            if name not in ("inventory", "raw_logs"):
                self.assertEqual(t.sha256(t.ROOT / name), digest, name)
        self.assertEqual(t.sha256(t.limit_test.one_year.RAW_LOGS), self.record["inputs_sha256"]["raw_logs"])

    def test_report_tables_are_current(self):
        before = (report.REACH / "report.md").read_text()
        self.assertEqual(report.fill(before, report.REACH_TABLES, self.record), before)


if __name__ == "__main__":
    unittest.main()
