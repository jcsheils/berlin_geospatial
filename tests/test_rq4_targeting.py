import json
import unittest

import numpy as np
import pandas as pd

from analysis import rq4_targeting as t
from analysis import rq4_targeting_report as report

ONE = np.ones


def city() -> tuple[pd.DataFrame, pd.Series]:
    """Two areas: 'a' hot, low status, pumps nearby; 'b' cool, high status, no pumps, most of the logs."""
    raw = pd.DataFrame({
        "pitid": [f"t{i}" for i in range(8)],
        "plr_id": ["a"] * 4 + ["b"] * 4,
        "bezirk": ["X"] * 4 + ["Y"] * 4,
        "heat": ["high"] * 4 + ["low"] * 4,
        "si_v": ["niedrig"] * 4 + ["hoch"] * 4,
        "age": [8, 8, 12, 12, 8, 8, 12, 12],
        "care_limit": [10.0] * 4 + [np.nan] * 4,
        "m_to_working": [50, 250, 50, 250, 900, 900, 900, 900],
        "m_to_working_or_unknown": [50, 250, 50, 250, 900, 900, 900, 100],
        "drought_grade": pd.array([1, 2, 1, 2, 4, 4, None, None], dtype="Float64"),
    })
    return raw, pd.Series({"a": 1, "b": 3})


class PlacementTest(unittest.TestCase):
    def test_best_scores_first_and_ties_share(self):
        chance = t.by_score(np.array([1.0, 0.5, 0.5, 0.0]), 2, ONE(4))
        np.testing.assert_allclose(chance, [1, 0.5, 0.5, 0])

    def test_dearer_trees_use_up_the_budget_sooner(self):
        chance = t.by_score(np.array([1.0, 1.0, 0.0]), 2, np.array([2.0, 2.0, 1.0]))
        np.testing.assert_allclose(chance, [0.5, 0.5, 0])

    def test_weights_are_capped_at_one_tree_and_the_rest_shared_out(self):
        chance = t.by_weight(np.array([100.0, 1.0, 1.0, 0.0]), 2, ONE(4))
        np.testing.assert_allclose(chance, [1, 0.5, 0.5, 0], atol=1e-9)

    def test_every_rule_spends_the_same_budget(self):
        raw, logs = city()
        trees = t.prepare(raw, logs)
        for rule in t.RULES:
            self.assertAlmostEqual(t.place(rule, trees, 3).sum(), 3, places=6, msg=rule)

    def test_todays_pattern_follows_the_logs(self):
        raw, logs = city()
        chance = t.place("today", t.prepare(raw, logs), 2)
        np.testing.assert_allclose(chance, [0.125] * 4 + [0.375] * 4)


class RuleTest(unittest.TestCase):
    def test_need_first_takes_hot_areas_past_care(self):
        raw, logs = city()
        np.testing.assert_allclose(t.place("need_first", t.prepare(raw, logs), 2), [0, 0, 1, 1, 0, 0, 0, 0])

    def test_unstated_limit_counts_only_when_assumed(self):
        raw, logs = city()
        self.assertEqual(t.prepare(raw, logs)["need"].iloc[6], 0)
        self.assertEqual(t.prepare(raw, logs, unstated_limit=10)["need"].iloc[6], 0.5)

    def test_drought_sensitive_species_are_a_third_part_of_need(self):
        raw, logs = city()
        need = t.prepare(raw, logs, need="with_drought")["need"]
        np.testing.assert_allclose(need, [1 / 3, 0.5, 2 / 3, 2.5 / 3, 1 / 3, 1 / 3, 0.5 / 3, 0.5 / 3])
        strict = t.prepare(raw, logs, need="with_drought", drought_unrated=1.0)["need"]
        np.testing.assert_allclose(strict.iloc[6:], [1 / 3, 1 / 3])

    def test_minimum_reserves_support_for_low_status_areas(self):
        raw, logs = city()
        trees = t.prepare(raw, logs)
        self.assertAlmostEqual(t.with_minimum("water_missing_first", trees, 2, 0.5)[:4].sum(), 1)
        np.testing.assert_allclose(t.with_minimum("equity_first", trees, 2, 0.5), t.place("equity_first", trees, 2))

    def test_measures(self):
        raw, logs = city()
        trees = t.prepare(raw, logs)
        out = t.reached(t.place("need_first", trees, 2), trees)
        self.assertEqual((out["high_heat_pct"], out["past_municipal_care_pct"], out["near_working_pump_pct"]), (100, 100, 50))
        self.assertEqual((out["planning_areas_reached"], out["largest_district"], out["largest_district_pct"]), (1, "X", 100))


class CheckTest(unittest.TestCase):
    def test_overlap_of_a_rule_with_itself_is_complete(self):
        a = np.array([0.5, 0.5, 0.0])
        self.assertEqual(t.common(a, a), 100)
        self.assertEqual(t.common(a, np.array([0.0, 0.5, 0.5])), 50)

    def test_weight_mixes(self):
        self.assertEqual(len(t.mixes()), 66)
        self.assertTrue(all(abs(sum(m) - 1) < 1e-9 for m in t.mixes()))

    def test_a_rule_is_set_aside_only_under_both_readings(self):
        row = {"high_heat_pct": 1, "past_municipal_care_pct": 1, "low_status_pct": 1, "planning_areas_reached": 1,
               "largest_district_pct": 1}
        out = t.beaten({"near": {**row, "near_working_pump_pct": 9}, "far": {**row, "near_working_pump_pct": 1}})
        self.assertEqual(out["near_pump_is_good"], {"far": ["near"]})
        self.assertEqual(out["near_pump_is_bad"], {"near": ["far"]})
        self.assertEqual(out["set_aside"], [])


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(t.OUT.read_text())

    def test_every_rule_supports_the_budget(self):
        self.assertEqual({row["trees"] for row in self.record["rules"].values()}, {t.BUDGET})

    def test_record_matches_the_files_it_names(self):
        for name, digest in self.record["inputs_sha256"].items():
            if name != "inventory":
                self.assertEqual(t.sha256(t.ROOT / name), digest, name)

    def test_area_table_adds_up(self):
        areas = pd.read_csv(t.AREA_TABLE, dtype={"plr_id": str})
        weights = self.record["weights"]
        self.assertEqual(int((areas["group"] == "stable").sum()), weights["areas"]["stable"])
        self.assertEqual(int(areas["group"].notna().sum()), weights["areas_ranked"])

    def test_report_tables_are_current(self):
        text = report.REPORT.read_text()
        self.assertEqual(report.update(text, self.record), text)


if __name__ == "__main__":
    unittest.main()
