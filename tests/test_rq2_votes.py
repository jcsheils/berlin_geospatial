import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from analysis import rq2_votes as v

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "output/rq2_votes/result.json"
REPORT = ROOT / "output/rq2_votes/report.md"


def areas_csv(folder: Path) -> Path:
    rows = []
    for i in range(12):
        row = {"plr_id": f"{i:08d}", "small": i == 10, "turnout": 0.5 + i / 40}
        row.update({f"share_{p}": 0.05 + ((i * (2 * k + 1)) % 12) / 40 + i / 10_000 for k, p in enumerate(v.PARTIES)})
        rows.append(row)
    path = folder / "planning_areas.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


class GroupTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = areas_csv(Path(self.folder.name))
        # area 11 has no tree in the reach comparison; area 10 is small
        self.trees = pd.DataFrame({"plr_id": [f"{i:08d}" for i in range(12)], "density": ["3"] * 11 + [None]})

    def tearDown(self):
        self.folder.cleanup()

    def test_fifths_cover_only_used_areas_with_a_usable_turnout(self):
        table = v.area_table(self.trees, self.path)
        self.assertEqual(len(table), 10)
        self.assertNotIn(f"{10:08d}", table.index)
        self.assertNotIn(f"{11:08d}", table.index)
        self.assertEqual(table["turnout_fifth"].value_counts().to_dict(), {f: 2 for f in "12345"})
        self.assertEqual(table.loc[f"{0:08d}", "turnout_fifth"], "1")

    def test_groups_join_by_area_and_leave_others_empty(self):
        table = v.area_table(self.trees, self.path)
        rows = pd.DataFrame({"plr_id": [f"{0:08d}", f"{10:08d}", f"{9:08d}"], "any_log": [0, 100, 0]})
        joined = v.add_groups(rows, table)
        self.assertEqual(joined["turnout"].tolist()[0], "1")
        self.assertTrue(pd.isna(joined["turnout"].tolist()[1]))
        self.assertEqual(joined["turnout"].tolist()[2], "5")

    def test_contrasts_ask_about_low_turnout_and_high_party_votes(self):
        self.assertEqual(v.CONTRASTS["lowest_turnout_fifth"], ("turnout", "1", "5"))
        self.assertEqual(v.CONTRASTS["most_gruene_votes_fifth"], ("share_gruene", "5", "1"))
        self.assertEqual(v.BASE["turnout"], "5")
        self.assertEqual(v.BASE["share_afd"], "1")


class ReproduceTest(unittest.TestCase):
    def test_a_different_population_stops_the_run(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / "result.json"
            archive.write_text(json.dumps({"population": {"tree_seasons": 5}, "contrasts": {}}))
            with self.assertRaises(SystemExit):
                v.reproduce(pd.DataFrame({"plr_id": ["a"] * 4}), archive)


@unittest.skipUnless(RESULT.exists(), "turnout and votes not yet run")
class ArchivedOutputTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(RESULT.read_text())

    def test_reach_rows_were_reproduced(self):
        self.assertEqual(self.result["check"]["reach_contrasts_reproduced"], 6)
        archived = json.loads((ROOT / "output/rq2_reach/result.json").read_text())
        self.assertEqual(self.result["check"]["tree_seasons"], archived["population"]["tree_seasons"])

    def test_every_contrast_has_an_adjusted_ratio_and_a_reading(self):
        for name, (column, asked, _) in v.CONTRASTS.items():
            self.assertIn(self.result["contrasts"][name]["reading"], {"about equal", "reached less", "reached more", "unresolved"})
            self.assertIn(asked, self.result["adjusted"][column]["ratios"])

    @unittest.skipUnless(REPORT.exists(), "report not written")
    def test_report_tables_match_result(self):
        text = REPORT.read_text()
        self.assertEqual(v.update(text, self.result), text)


if __name__ == "__main__":
    unittest.main()
