import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import pandas as pd

from analysis import turnout_crosswalk as t

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "output/turnout_crosswalk/result.json"
REPORT = ROOT / "output/turnout_crosswalk/report.md"
AREAS = ROOT / "data/processed/turnout_2026/planning_areas.csv"
CROSSWALK = ROOT / "data/processed/turnout_2026/crosswalk.csv"


def tiny_workbook(path: Path) -> None:
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(path, "w") as book:
        book.writestr("xl/workbook.xml", f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets>'
                                         '<sheet name="One" sheetId="1" r:id="rId1"/></sheets></workbook>')
        book.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                    '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        book.writestr("xl/sharedStrings.xml", f'<sst xmlns="{main}"><si><t>Wahl-\nbezirk</t></si><si><r><t>Wäh</t></r><r><t>lende</t></r></si></sst>')
        book.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{main}"><sheetData>'
                                                  '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c></row>'
                                                  '<row r="2"><c r="A2" t="inlineStr"><is><t>101</t></is></c><c r="C2"><v>437</v></c></row>'
                                                  '<row r="3"><c r="AA3"><v>7</v></c></row>'
                                                  '</sheetData></worksheet>')


class WorkbookTest(unittest.TestCase):
    def test_reader_handles_shared_inline_and_gapped_cells(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "book.xlsx"
            tiny_workbook(path)
            rows = t.read_workbook(path)["One"]
        self.assertEqual(rows[0], ["Wahl-\nbezirk", None, "Wählende"])
        self.assertEqual(rows[1], ["101", None, "437"])
        self.assertEqual(len(rows[2]), 27)
        self.assertEqual(rows[2][26], "7")

    def test_column_letters(self):
        self.assertEqual([t.column(r) for r in ("A1", "Z9", "AA3", "AS12")], [0, 25, 26, 44])

    def test_frame_joins_broken_headers_and_pads_rows(self):
        frame = t.sheet_frame([["Abgeordneten-\nhauswahlkreis", "Wählende"], ["1"], []])
        self.assertEqual(list(frame.columns), ["Abgeordnetenhauswahlkreis", "Wählende"])
        self.assertEqual(frame.iloc[0].tolist(), ["1", None])
        self.assertEqual(len(frame), 1)


class PostalTest(unittest.TestCase):
    def setUp(self):
        self.polling = pd.DataFrame({"uwb": ["a", "b", "c", "d"], "bwb": ["X", "X", "Y", "Y"],
                                     "eligible": [100, 300, 50, 150], "a2": [10, 30, 0, 0], "in_person": [40, 100, 20, 60]})
        self.postal = pd.DataFrame({"bwb": ["X", "Y"], "voters": [80, 40]})

    def test_postal_votes_follow_postal_ballots(self):
        shared, fallback = t.share_postal(self.polling, self.postal)
        self.assertEqual(shared.round(6).tolist()[:2], [20.0, 60.0])
        self.assertEqual(fallback, 1)

    def test_district_without_postal_ballots_falls_back_to_eligible(self):
        shared, _ = t.share_postal(self.polling, self.postal)
        self.assertEqual(shared.round(6).tolist()[2:], [10.0, 30.0])

    def test_party_votes_are_shared_like_voters(self):
        polling = self.polling.assign(valid=[39, 99, 20, 60], cdu=[10, 30, 5, 15])
        postal = self.postal.assign(valid=[80, 40], cdu=[20, 8])
        table, _ = t.precinct_table(polling, postal)
        self.assertEqual(table["cdu"].round(6).tolist(), [15.0, 45.0, 7.0, 21.0])
        self.assertAlmostEqual(table["valid"].sum(), 218 + 120)

    def test_precinct_turnout_adds_shared_postal_votes(self):
        table, _ = t.precinct_table(self.polling, self.postal)
        self.assertEqual(table["voters"].sum(), 220 + 120)
        self.assertAlmostEqual(table.loc[0, "turnout"], 0.6)


class LinkTest(unittest.TestCase):
    def setUp(self):
        self.cut = pd.DataFrame({
            "uwb": ["p", "p", "p", "q", "q"],
            "plr": ["A", "B", "C", "B", "D"],
            "blknr": ["1", "2", "3", "2", "4"],
            "ewk": ["10-99 Einwohner", "100-999 Einwohner", "1-9 Einwohner", "100-999 Einwohner", "1-9 Einwohner"],
            "block_m2": [100.0, 400.0, 1000.0, 400.0, 50.0],
            "m2": [100.0, 300.0, 0.05, 100.0, 50.0],
        })
        self.density = pd.Series({"A": 2.0, "B": 1.0, "C": 1.0})  # D has no residents

    def test_residents_weight_scales_area_by_density(self):
        kept, dropped, zero = t.links(self.cut, self.density)
        p = kept[kept.uwb == "p"].set_index("plr")["share"]
        self.assertAlmostEqual(p["A"], 200 / 500)
        self.assertAlmostEqual(p["B"], 300 / 500)
        self.assertEqual(dropped["plr"].tolist(), ["C", "D"])  # a sliver, and an area with no residents
        self.assertAlmostEqual(kept.groupby("uwb")["share"].sum().min(), 1.0)
        self.assertEqual(zero, 0)

    def test_area_with_no_residents_gets_no_weight(self):
        kept, _, _ = t.links(self.cut, self.density)
        self.assertEqual(kept[kept.uwb == "q"]["plr"].tolist(), ["B"])

    def test_precinct_without_any_residents_falls_back_to_area(self):
        kept, _, zero = t.links(self.cut[self.cut.uwb == "q"], pd.Series({"A": 1.0}))
        self.assertEqual(zero, 1)
        self.assertEqual(kept.set_index("plr")["share"].round(6).to_dict(), {"B": 0.666667, "D": 0.333333})

    def test_class_weight_spreads_a_block_count_by_area(self):
        kept, _, _ = t.links(self.cut[self.cut.uwb == "p"], how="class")
        p = kept.set_index("plr")["share"]
        self.assertAlmostEqual(p["A"], 55 / (55 + 550 * 0.75))

    def test_whole_takes_the_largest_area(self):
        kept, _, _ = t.links(self.cut, self.density)
        self.assertEqual(t.whole(kept).set_index("uwb")["plr"].to_dict(), {"p": "B", "q": "B"})


class AllocateTest(unittest.TestCase):
    def test_totals_are_kept_and_missing_precincts_stop_the_run(self):
        precincts = pd.DataFrame({"uwb": ["p", "q"], "eligible": [500, 100], "in_person": [200, 50],
                                  "postal": [100.0, 20.0], "voters": [300.0, 70.0]})
        kept = pd.DataFrame({"uwb": ["p", "p", "q"], "plr": ["A", "B", "B"], "share": [0.4, 0.6, 1.0]})
        areas = t.allocate(precincts, kept)
        self.assertAlmostEqual(areas["eligible"].sum(), 600)
        self.assertAlmostEqual(areas.loc["B", "voters"], 0.6 * 300 + 70)
        self.assertAlmostEqual(areas.loc["A", "turnout"], 0.6)
        with self.assertRaises(SystemExit):
            t.allocate(precincts, kept[kept.uwb == "p"])


@unittest.skipUnless(RESULT.exists() and AREAS.exists(), "turnout crosswalk not built")
class ArchivedOutputTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(RESULT.read_text())
        self.areas = pd.read_csv(AREAS, dtype={"plr_id": str})

    def test_area_table_keeps_the_city_totals(self):
        totals = self.result["totals"]
        self.assertEqual(len(self.areas), 542)
        self.assertAlmostEqual(self.areas["eligible"].sum(), totals["eligible"], delta=1)
        self.assertAlmostEqual(self.areas["voters"].sum(), totals["voters"], delta=1)
        self.assertEqual(totals["voters"], totals["in_person"] + totals["postal"])

    def test_party_shares_add_up_and_match_berlin(self):
        shares = self.areas[[f"share_{p}" for p in t.VOTES[1:]]]
        usable = ~self.areas["small"] & self.areas["valid"].gt(0)
        self.assertLess((shares[usable].sum(axis=1) - 1).abs().max(), 1e-3)
        for party, v in self.result["votes"].items():
            votes = (self.areas[f"share_{party}"] * self.areas["valid"]).sum()
            self.assertAlmostEqual(votes / self.areas["valid"].sum(), v["berlin_share"], delta=1e-4)

    def test_every_precinct_shares_sum_to_one(self):
        crosswalk = pd.read_csv(CROSSWALK, dtype={"uwb": str, "plr_id": str})
        for name in ("share", "share_area", "share_class"):
            sums = crosswalk.groupby("uwb")[name].sum()
            self.assertEqual(len(sums), self.result["precincts"]["count"])
            self.assertLess((sums - 1).abs().max(), 1e-5, name)

    @unittest.skipUnless(REPORT.exists(), "report not written")
    def test_report_tables_match_result(self):
        text = REPORT.read_text()
        self.assertEqual(t.update(text, self.result), text)


if __name__ == "__main__":
    unittest.main()
