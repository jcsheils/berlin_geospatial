import datetime as dt
import json
import unittest

import numpy as np
import pandas as pd

from analysis import rq2_appeals as ap
from analysis.build_feedback_benchmarks import sha256

DISTRICTS = {"Mitte", "Friedrichshain-Kreuzberg", "Pankow", "Charlottenburg-Wilmersdorf", "Spandau", "Steglitz-Zehlendorf",
             "Tempelhof-Schöneberg", "Neukölln", "Treptow-Köpenick", "Marzahn-Hellersdorf", "Lichtenberg", "Reinickendorf"}


def appeal(date, district, category="appeal_explicit", scope="district"):
    return {"date": date, "district": district, "category": category, "scope": scope}


class AppealListTest(unittest.TestCase):
    def setUp(self):
        self.a = ap.load_appeals()

    def test_rows_are_unique_in_season_press_releases(self):
        self.assertEqual(len(self.a), 40)
        self.assertTrue(self.a["url"].is_unique)
        self.assertTrue(self.a["url"].str.startswith("https://www.berlin.de/").all())
        self.assertTrue(self.a["date"].map(lambda t: 2020 <= t.year <= 2025 and 4 <= t.month <= 9).all())

    def test_codes_are_valid(self):
        self.assertTrue(self.a["category"].isin(["appeal_explicit", "appeal_soft", "event", "not_appeal"]).all())
        self.assertTrue(self.a["coded_from"].isin(["title", "text"]).all())
        district = self.a["scope"] == "district"
        self.assertTrue(self.a.loc[district, "district"].isin(DISTRICTS).all())
        self.assertTrue((self.a.loc[~district, "scope"] == "citywide").all())
        self.assertTrue((self.a.loc[~district, "district"] == "").all())

    def test_counts_match_the_readme(self):
        counts = self.a["category"].value_counts().to_dict()
        self.assertEqual(counts, {"appeal_explicit": 16, "not_appeal": 16, "appeal_soft": 6, "event": 2})
        usable, citywide = ap.usable(self.a, dt.date(2020, 5, 18))
        self.assertEqual(len(usable), 16)
        self.assertEqual([str(t) for t in citywide["date"]], ["2025-06-18"])


class WindowTest(unittest.TestCase):
    def counts(self, start=dt.date(2022, 6, 1), n=60):
        index = [start + dt.timedelta(days=i) for i in range(n)]
        return pd.DataFrame({"A": 1.0, "B": 2.0, "C": 3.0}, index=index)

    def test_table_sums_the_windows(self):
        counts = self.counts()
        t0 = dt.date(2022, 6, 20)
        counts.loc[t0, "A"] = 8.0
        appeals = pd.DataFrame([appeal(t0, "A")])
        got = ap.table(counts, appeals, "A", t0, ap.POST, ap.PRE)
        np.testing.assert_allclose(got, [7 + 7, 14, 7 * 5, 14 * 5])

    def test_rest_leaves_out_districts_with_a_nearby_appeal(self):
        counts = self.counts()
        t0 = dt.date(2022, 6, 20)
        appeals = pd.DataFrame([appeal(t0, "A"), appeal(t0 + dt.timedelta(days=ap.SPAN), "B"),
                                appeal(t0 + dt.timedelta(days=ap.SPAN + 1), "C"), appeal(t0, "C", "not_appeal")])
        self.assertEqual(ap.rest_of_city(counts, appeals, "A", t0), ["C"])

    def test_window_leaving_the_panel_gives_none(self):
        counts = self.counts()
        t0 = dt.date(2022, 6, 5)
        self.assertIsNone(ap.table(counts, pd.DataFrame([appeal(t0, "A")]), "A", t0, ap.POST, ap.PRE))

    def test_placebo_dates_keep_clear_of_own_appeals_and_season_edges(self):
        counts = self.counts(n=90)
        t0 = dt.date(2022, 7, 10)
        dates = ap.placebo_dates(counts, pd.DataFrame([appeal(t0, "A")]), "A", t0, ap.POST, ap.PRE)
        self.assertTrue(dates)
        self.assertTrue(all(abs((t - t0).days) > ap.EXCLUDE for t in dates))
        self.assertGreaterEqual(min(dates), counts.index[0] + dt.timedelta(days=14))
        self.assertLessEqual(max(dates), counts.index[-1] - dt.timedelta(days=6))


class MantelHaenszelTest(unittest.TestCase):
    def test_one_table_is_the_ratio_of_ratios(self):
        self.assertAlmostEqual(float(ap.mantel_haenszel(np.array([[10.0, 20.0, 30.0, 90.0]]))), (10 * 90) / (20 * 30))

    def test_two_tables_weight_by_size(self):
        t = np.array([[10.0, 10.0, 10.0, 10.0], [2.0, 1.0, 100.0, 100.0]])
        num = 10 * 10 / 40 + 2 * 100 / 203
        den = 10 * 10 / 40 + 1 * 100 / 203
        self.assertAlmostEqual(float(ap.mantel_haenszel(t)), num / den)

    def test_vectorised_over_draws(self):
        t = np.array([[[10.0, 20.0, 30.0, 90.0]], [[1.0, 1.0, 1.0, 1.0]]])
        np.testing.assert_allclose(ap.mantel_haenszel(t), [1.5, 1.0])


class IndicatorTest(unittest.TestCase):
    def test_windows_leads_and_citywide(self):
        dates = [dt.date(2022, 6, 1) + dt.timedelta(days=i) for i in range(30)]
        frame = pd.DataFrame({"bzr_id": [1] * 30 + [2] * 30, "date": dates * 2})
        names = {1: "A", 2: "B"}
        t0, s0 = dt.date(2022, 6, 15), dt.date(2022, 6, 25)
        out = ap.indicators(frame, names, pd.DataFrame([appeal(t0, "A")]), pd.DataFrame([appeal(s0, "", scope="citywide")]))
        a = out[out["bzr_id"] == 1].set_index("date")
        b = out[out["bzr_id"] == 2].set_index("date")
        self.assertEqual(a["appeal_window"].sum(), 7)
        self.assertEqual(a.loc[t0, "appeal_window"], 1)
        self.assertEqual(a.loc[t0 - dt.timedelta(days=1), "appeal_lead"], 1)
        self.assertEqual(a["appeal_lead"].sum(), 7)
        self.assertEqual(b["appeal_window"].sum() + b["appeal_lead"].sum(), 0)
        self.assertEqual(out["senate_window"].sum(), 2 * 6)  # days 25 June to 30 June fall in the frame


class RecordTest(unittest.TestCase):
    def test_result_matches_inputs_and_report(self):
        record, report = ap.OUT / "result.json", ap.OUT / "report.md"
        if not record.exists():
            self.skipTest("no recorded result")
        r = json.loads(record.read_text())
        self.assertEqual(r["inputs_sha256"][str(ap.APPEALS.relative_to(ap.h.ROOT))], sha256(ap.APPEALS))
        self.assertEqual(r["appeals"]["district_usable"], 16)
        self.assertEqual(r["W_same_days"]["appeals"] + len(r["W_same_days"]["dropped"]), 16)
        if report.exists():
            text = report.read_text()
            self.assertEqual(ap.update(text, r), text)


if __name__ == "__main__":
    unittest.main()
