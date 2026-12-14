import json
import unittest

from analysis import rq3_crown_health_report as rp


class CrownHealthReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outcome = json.loads(rp.OUTCOME.read_text())
        cls.report = rp.REPORT.read_text()

    def test_report_table_matches_the_results_file(self):
        self.assertEqual(rp.update(self.report, self.outcome), self.report)

    def test_every_comparison_is_listed(self):
        self.assertEqual({key for key, _ in rp.ROWS}, set(rp.comparisons(self.outcome)))

    def test_an_unlisted_comparison_stops_the_build(self):
        extra = {**self.outcome, "secondary": {**self.outcome["secondary"], "s99_new": {}}}
        with self.assertRaises(ValueError):
            rp.table(extra)

    def test_text_counts_match_the_results_file(self):
        rows = rp.comparisons(self.outcome)
        excluding_zero = [k for k, r in rows.items() if not r["ci95_bootstrap"][0] <= 0 <= r["ci95_bootstrap"][1]]
        self.assertEqual(excluding_zero, ["s14_without_shaded_discs"])
        self.assertEqual(sum(k.startswith("s") for k in rows), 18)


if __name__ == "__main__":
    unittest.main()
