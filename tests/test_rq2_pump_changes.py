import json
import unittest

import numpy as np
import pandas as pd

from analysis import pump_status_check
from analysis import rq2_pump_changes as t

D = pd.Timestamp


def pumps(*rows: tuple) -> t.Pumps:
    """Pumps from (first status, [(date, new status), ...]), all mapped on 1 January 2020."""
    register = pd.DataFrame([{"osm_id": i, "x_25833": 1000.0 * i, "y_25833": 0.0, "district": "a",
                              "first_mapped_utc": "2020-01-01T10:00:00Z", "status_at_snapshot_end": (changes or [(None, first)])[-1][1]}
                             for i, (first, changes) in enumerate(rows)])
    changes = [{"osm_id": i, "change_time_utc": f"{date}T08:00:00Z", "edit_date": date, "from_status": before, "to_status": after}
               for i, (first, list_) in enumerate(rows) for before, (date, after) in zip([first] + [s for _, s in list_], list_)]
    return t.Pumps(register, pd.DataFrame(changes, columns=["osm_id", "change_time_utc", "edit_date", "from_status", "to_status"]))


class TimelineTest(unittest.TestCase):
    def test_status_changes_on_the_day_of_the_edit(self):
        p = pumps(("broken", [("2022-06-10", "working")]))
        self.assertTrue(p.throughout(p.out, D(2022, 5, 1), D(2022, 6, 9))[0])
        self.assertFalse(p.throughout(p.out, D(2022, 5, 1), D(2022, 6, 10))[0])
        self.assertTrue(p.throughout(p.works, D(2022, 6, 10), D(2022, 9, 30))[0])

    def test_unknown_status_is_neither_working_nor_out_of_order(self):
        p = pumps(("unknown", []))
        period = D(2022, 5, 1), D(2022, 6, 1)
        self.assertFalse(p.throughout(p.out, *period)[0] or p.throughout(p.works, *period)[0] or p.ever_works(*period)[0])

    def test_pump_mapped_during_the_period_does_not_cover_it(self):
        p = pumps(("working", []))
        self.assertFalse(p.throughout(p.works, D(2019, 12, 1), D(2020, 3, 1))[0])


class PeriodTest(unittest.TestCase):
    def test_short_run_stays_inside_the_season(self):
        before, after = t.short_run(D(2022, 9, 1))
        self.assertEqual((before, after), ((D(2022, 7, 7), D(2022, 8, 31)), (D(2022, 9, 1), D(2022, 9, 30))))
        self.assertIsNone(t.short_run(D(2022, 9, 25)))

    def test_next_season_skips_the_season_of_the_change(self):
        self.assertEqual([p[0].year for p in t.next_season(D(2022, 6, 1))], [2021, 2023])
        self.assertEqual([p[0].year for p in t.next_season(D(2022, 12, 1))], [2022, 2023])
        self.assertIsNone(t.next_season(D(2025, 6, 1)))


class EstimateTest(unittest.TestCase):
    def rows(self, effect: float) -> list[dict]:
        """Logging doubles everywhere; a working pump multiplies it by `effect`."""
        repair = {"repair": True, "trees": 10, "pre": 100.0, "post": 200.0 * effect, "trend": 2.0}
        failure = {"repair": False, "trees": 10, "pre": 100.0 * effect, "post": 200.0, "trend": 2.0}
        return [{"pump": i, **(repair if i % 2 else failure)} for i in range(20)]

    def test_recovers_a_known_effect_from_repairs_and_failures(self):
        for effect in (1.0, 1.5, 3.0):
            self.assertAlmostEqual(t.estimate(self.rows(effect), reps=50)["ratio_with_against_without_pump"], effect, places=2)

    def test_changes_without_logs_do_not_move_the_estimate(self):
        empty = [{"pump": 99, "repair": True, "trees": 10, "pre": 0.0, "post": 0.0, "trend": 2.0}]
        self.assertEqual(t.estimate(self.rows(1.5) + empty, reps=50)["ratio_with_against_without_pump"], 1.5)

    def test_only_trees_without_another_working_pump_are_affected(self):
        p = pumps(("broken", [("2022-06-10", "working")]), ("working", []), ("broken", []))
        trees = pd.DataFrame({"pitid": ["alone", "both", "comparison"], "x": [0.0, 500.0, 2000.0], "y": 0.0})
        p.xy[1] = [650.0, 0.0]
        days = pd.DataFrame([(tree, D(2022, m, d)) for tree in trees["pitid"] for m, d in ((6, 1), (6, 20), (7, 1))], columns=["tree_id", "date"])
        study = t.Study(trees, days, p, radius=510.0)
        row = study.change(0, True, (D(2022, 5, 1), D(2022, 6, 9)), (D(2022, 6, 10), D(2022, 7, 31)))
        self.assertEqual((row["trees"], row["pre"], row["post"], row["trend"]), (1, 1.0, 2.0, 2.0))


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(t.OUT.read_text())

    def test_repairs_and_failures_add_up(self):
        for part in ("short_run", "next_season"):
            r = self.record[part]
            self.assertEqual(r["repairs"]["changes"] + r["failures"]["changes"], r["all"]["changes"])
            self.assertEqual(list(np.add(r["repairs"]["before_after"], r["failures"]["before_after"])), r["all"]["before_after"])

    def test_record_matches_the_files_it_names(self):
        for name, digest in self.record["inputs_sha256"].items():
            if name not in ("inventory", "raw_logs"):
                self.assertEqual(t.sha256(t.ROOT / name), digest, name)

    def test_official_pump_counts_are_current(self):
        register = pd.read_csv(pump_status_check.REGISTER, low_memory=False)
        self.assertEqual(json.loads(json.dumps(pump_status_check.compare(register))), json.loads(pump_status_check.OUT.read_text()))


if __name__ == "__main__":
    unittest.main()
