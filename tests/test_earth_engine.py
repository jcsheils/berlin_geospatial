import json
import math
import subprocess
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "earth_engine/berlin_atlas_demo.js"
STUB = ROOT / "tests/earth_engine_stub.js"
JSC = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc")
SHARES = ["share_linke", "share_cdu", "share_afd", "share_gruene", "share_spd", "share_other"]


def script_parts():
    text = SCRIPT.read_text()
    rest = text.split("var DATA = ", 1)[1]
    block, ui = rest.split(";\n", 1)
    return json.loads(block), ui


def decode(precincts):
    ox, oy = precincts["origin"]
    lines = []
    for line in precincts["lines"]:
        x = y = 0
        points = []
        for dx, dy in line:
            x, y = x + dx, y + dy
            points.append((ox + x / 1e5, oy + y / 1e5))
        lines.append(points)
    return lines


class AtlasDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.ui = script_parts()
        cls.areas = {f["properties"]["plr_id"]: f["properties"] for f in cls.data["features"]}

    def test_script_carries_the_current_ui(self):
        self.assertEqual(self.ui, (ROOT / "earth_engine/atlas_ui.js").read_text())

    def test_voting_attributes_match_the_crosswalk(self):
        table = pd.read_csv(ROOT / "data/processed/turnout_2026/planning_areas.csv", dtype={"plr_id": str}).set_index("plr_id")
        self.assertEqual(set(self.areas), set(table.index))
        for plr, row in table.iterrows():
            area = self.areas[plr]
            self.assertEqual(area["vote_small"], bool(row["small"]))
            for column in ["turnout", *SHARES]:
                if row["small"]:
                    self.assertIsNone(area[column], (plr, column))
                else:
                    self.assertAlmostEqual(area[column], row[column], places=4)
            if math.isnan(row["eligible"]):
                self.assertIsNone(area["eligible"])
            else:
                self.assertEqual(area["eligible"], round(row["eligible"]))

    def test_fifths_and_reach_come_from_the_votes_run(self):
        result = json.loads((ROOT / "output/rq2_votes/result.json").read_text())
        votes = self.data["votes"]
        self.assertEqual(votes["cuts"], result["areas"]["fifth_cuts"])
        self.assertEqual(votes["areas"], result["areas"]["planning_areas"])
        self.assertEqual(votes["reach"]["share_gruene"], [g["reached_pct"] for g in result["groups"]["share_gruene"]])
        self.assertEqual(votes["contrasts"]["turnout"]["adjusted"], result["adjusted"]["turnout"]["ratios"]["1"])
        self.assertEqual(votes["contrasts"]["share_afd"]["ratio"], result["contrasts"]["most_afd_votes_fifth"]["ratio"])

    def test_precinct_outlines_decode_inside_berlin(self):
        lines = decode(self.data["precincts"])
        points = [p for line in lines for p in line]
        self.assertGreater(len(lines), 2542)
        self.assertTrue(all(len(line) > 1 for line in lines))
        self.assertTrue(all(13.05 < x < 13.8 and 52.33 < y < 52.7 for x, y in points))


@unittest.skipUnless(JSC.exists(), "JavaScriptCore not available")
class AtlasRunTest(unittest.TestCase):
    def test_every_map_mode_and_control_runs(self):
        run = subprocess.run([str(JSC), str(STUB), "--", str(SCRIPT)], capture_output=True, text=True, timeout=300, cwd=ROOT)
        self.assertEqual(run.returncode, 0, run.stderr or run.stdout)
        seen = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual(seen["modes"], 9)
        self.assertEqual(seen["parties"], 5)
        self.assertFalse(seen["has_nan"])
        self.assertEqual(seen["precinct_lines"], len(script_parts()[0]["precincts"]["lines"]))
        self.assertIn("2026 polling precincts", seen["layers"])
        self.assertTrue({"cce3fd", "84b9f3", "338ced", "1b64be", "0e3d7e", "999999"} <= set(seen["fills"]))


if __name__ == "__main__":
    unittest.main()
