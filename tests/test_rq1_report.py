import json
import unittest

from analysis import rq1_report as t


class CurveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.curves = json.loads(t.RECORD.read_text()), json.loads(t.CURVES.read_text())

    def test_curves_pass_through_the_recorded_points(self):
        for key, column, unit in (("tmax_rate_ratio_events", "tmax_c", "C_vs"), ("dry_spell_rate_ratio_events", "dry_days", "_dry")):
            at = {p["x"]: p for p in self.curves[column]}
            for name, row in self.record[key].items():
                point = at[float(name.split(unit)[0])]
                for a, b in zip([row["ratio"], *row["ci95"]], [point["ratio"], *point["ci95"]]):
                    self.assertAlmostEqual(a, b, delta=0.002 * a)

    def test_a_fit_that_differs_from_the_record_is_refused(self):
        recorded = {"30C": {"ratio": 1.6, "ci95": [1.4, 1.8]}}
        t.check(recorded, {"30C": {"ratio": 1.6001, "ci95": [1.4, 1.8]}})
        with self.assertRaises(ValueError):
            t.check(recorded, {"30C": {"ratio": 1.6, "ci95": [1.3, 1.8]}})


if __name__ == "__main__":
    unittest.main()
