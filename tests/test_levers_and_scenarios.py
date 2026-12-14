import json
import unittest

import pandas as pd

from analysis import drought_grades, levers_report
from analysis import rq3_levers as levers
from analysis import rq4_scenarios as s


class DroughtGradeTest(unittest.TestCase):
    def test_cultivars_and_hybrid_signs_are_ignored(self):
        names = pd.Series(["Tilia cordata 'Greenspire'", "Tilia x europaea 'Pallida'", "Acer platanoides", "Ulmus Resista (R) 'Regal'", "Tilia spec.", None])
        self.assertEqual(drought_grades.grade(names).astype(object).where(lambda g: g.notna(), None).tolist(), [2, 2, 2, 4, None, None])

    def test_ungraded_species_get_the_chosen_score(self):
        names = pd.Series(["Tilia spec.", "Ginkgo biloba"])
        self.assertEqual(drought_grades.score(names).tolist(), [0.5, 0.0])
        self.assertEqual(drought_grades.score(names, unrated=1.0).tolist(), [1.0, 0.0])

    def test_no_species_has_two_grades_in_one_list(self):
        for source in (drought_grades.KLAM, drought_grades.CITY):
            names = [n for group in source.values() for n in group]
            self.assertEqual(len(names), len(set(names)))


class ScenarioTest(unittest.TestCase):
    def test_retargeting_moves_the_stated_share(self):
        litres = pd.DataFrame({"21 and older": [100_000.0, 300_000.0], "street": [200_000.0, 600_000.0]})
        out = s.retargeting(litres, 1000, (1000, 2000), {"estimate": 1.0})
        row = out["rows"]["average season, 50%"]
        self.assertEqual((row["litres_moved"], row["trees_fully_supplied"], row["trees_with_500_l"]), (100_000, [50, 100], 200))
        self.assertEqual((row["pct_of_trees_aged_11_20"], row["fewer_removals_a_year"]["estimate"]), (20.0, 2.0))

    def test_break_even(self):
        out = s.break_even(2.0, {"estimate": 0.5, "best_case": 1.0}, pd.Series([100, 300]))
        self.assertEqual(out["worth_per_tree_and_year_eur"]["if_watering_prevented_every_removal"], 60.0)
        self.assertEqual(out["avoided_replacements_at_todays_reach_eur_a_year"]["estimate"], 3000.0)
        self.assertEqual(out["by_yearly_cost"]["100000"]["trees_to_support_at_upper_end"], 3333)


class RecordTest(unittest.TestCase):
    def test_records_match_the_files_they_name(self):
        for path in (levers.OUT, s.OUT):
            for name, digest in json.loads(path.read_text())["inputs_sha256"].items():
                if name != "inventory":
                    self.assertEqual(s.sha256(s.ROOT / name), digest, name)

    def test_scenarios_use_the_recorded_need_and_trees(self):
        record = json.loads(s.OUT.read_text())
        need = json.loads(s.inputs.BENCHMARKS.read_text())["water_budget"]["street_age_le15_season_need_million_l"]
        row = record["scale_up"]["by_litres_each"]["1000"]
        self.assertEqual(row["pct_of_young_need_if_all_went_there"], [round(100 * row["million_l"] / n) for n in need[::-1]])

    def test_report_tables_are_current(self):
        for report, (record, tables) in levers_report.REPORTS.items():
            text = report.read_text()
            self.assertEqual(levers_report.update(text, json.loads(record.read_text()), tables), text, report.name)


if __name__ == "__main__":
    unittest.main()
