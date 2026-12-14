import json
import unittest

import numpy as np
import pandas as pd

from analysis import rq4_targeting_inputs as t


def example() -> pd.DataFrame:
    trees = pd.DataFrame({
        "plr_id": ["a", "a", "b", "b", "c"],
        "heat": ["high", "high", "low", "low", None],
        "si_v": ["niedrig", "niedrig", "hoch", "hoch", None],
        "low_status": [True, True, False, False, None],
        "m_to_working": [50, 250, 150, 900, 900],
        "m_to_working_or_unknown": [50, 90, 150, 900, 900],
        "m_to_not_working": [400, 100, 400, 400, 120],
        "age": [8, 12, 11, 15, 9],
        "care_limit": [10, 10, 12, np.nan, 10],
        "drought_grade": pd.array([1, 2, 2, 4, None], dtype="Float64"),
    })
    trees["near_pump"] = trees["m_to_working"] <= t.RADIUS_M
    return trees


class CountTest(unittest.TestCase):
    def test_counts_access_overlap_and_care_age(self):
        out = t.count_inputs(example())
        self.assertEqual(out["trees"], 5)
        self.assertEqual(out["trees_without_heat_or_status_class"], 1)
        self.assertEqual(out["by_heat"]["high"], {"trees": 2, "near_working_pump_pct": 50.0})
        self.assertEqual(out["high_heat_and_low_status"]["pct_of_high_heat_trees"], 100.0)
        self.assertEqual(out["pump_access"]["within_m_of_working_pump_pct"], {"100": 20.0, "200": 40.0, "300": 60.0})
        self.assertEqual(out["pump_access"]["only_a_broken_or_locked_pump_within_200_m"], 2)
        self.assertEqual(out["municipal_care"]["past_the_stated_limit"], 1)
        self.assertEqual(out["municipal_care"]["limit_not_stated"], 1)
        self.assertEqual(out["drought_grade_of_species_pct"], {"1": 20.0, "2": 40.0, "3": 0.0, "4": 20.0, "not_graded": 20.0})


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(t.OUT.read_text())

    def test_groups_add_up(self):
        counts = self.record["inputs"]
        classed = counts["trees"] - counts["trees_without_heat_or_status_class"]
        self.assertEqual(sum(g["trees"] for g in counts["by_heat"].values()), classed)
        self.assertEqual(sum(g["trees"] for g in counts["by_status"].values()), classed)

    def test_record_matches_the_files_it_names(self):
        for name, digest in self.record["inputs_sha256"].items():
            if name != "inventory":
                self.assertEqual(t.sha256(t.ROOT / name), digest, name)

    def test_break_even_is_removals_times_replacement_cost(self):
        scale = self.record["scale"]
        self.assertAlmostEqual(scale["break_even_eur_per_tree_and_year"]["estimate"], 0.21 / 100 * t.REPLACEMENT_EUR)
        self.assertAlmostEqual(scale["budgets"]["2000"]["fewer_removals_a_year"]["best_case"], 17.2)


if __name__ == "__main__":
    unittest.main()
