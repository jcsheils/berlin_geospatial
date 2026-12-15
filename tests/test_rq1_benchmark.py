import json
import unittest

import numpy as np
import pandas as pd

from analysis import rq1_benchmark as b


def seasons(noise: dict[str, float], days: int = 180) -> pd.DataFrame:
    """Six synthetic seasons; each model's prediction is the truth plus noise of the given size."""
    rng = np.random.default_rng(1)
    parts = []
    for year in b.YEARS:
        signal = rng.normal(3, 0.6, days)
        part = pd.DataFrame({"date": [f"{year}-{i:03d}" for i in range(days)], "year": year, "block": year * 100 + np.arange(days) // 14,
                             "events": np.round(np.expm1(signal))})
        for name, size in noise.items():
            part[name] = signal + rng.normal(0, size, days)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


class ScoreTest(unittest.TestCase):
    def test_score_ignores_the_level_of_a_season(self):
        daily = seasons({"a": 0.3})
        shifted = daily.assign(a=daily["a"] + daily["year"].map({y: i for i, y in enumerate(b.YEARS)}))
        for x, y in zip(b.correlations(daily, "a").values(), b.correlations(shifted, "a").values()):
            self.assertAlmostEqual(x, y)

    def test_resampling_matches_a_direct_correlation(self):
        daily = seasons({"a": 0.3, "c": 0.6})
        daily["block"] = daily["year"]  # one block per season: every resample is the data itself
        means = b.resampled_means(daily, ["a", "c"])
        for j, name in enumerate(("a", "c")):
            self.assertAlmostEqual(means[0, j], np.mean(list(b.correlations(daily, name).values())))

    def test_a_better_and_an_equal_model_are_told_apart(self):
        daily = seasons({"good": 0.1, "same": 0.1, "bad": 1.0})
        self.assertEqual(b.compare(daily, "good", "bad")["reading"], "better")
        self.assertEqual(b.compare(daily, "good", "same")["reading"], "about as good")

    def test_reading_rules(self):
        self.assertEqual(b.reading(0.06, 0.01, 0.11), "better")
        self.assertEqual(b.reading(0.02, 0.01, 0.04), "about as good")
        self.assertEqual(b.reading(0.03, 0.01, 0.06), "unresolved")
        self.assertEqual(b.reading(0.06, -0.01, 0.12), "unresolved")


class HeldOutTest(unittest.TestCase):
    def test_the_model_never_sees_the_left_out_season(self):
        rng = np.random.default_rng(2)
        rows = []
        for year in b.YEARS:
            for _ in range(20):
                rows.append({"date": len(rows), "year": year, "events": 10, **{c: rng.normal() for c in b.WEATHER + b.LAGS},
                             "weekday": 1, "holiday": 0, "doy": 100})
        daily = pd.DataFrame(rows)
        for year in b.YEARS:
            daily[f"target_without_{year}"] = np.where(daily["year"] == year, np.nan, 1.0)
        seen = []

        class Model:
            def fit(self, X, y):
                seen.append((len(X), np.isnan(y).any()))

            def predict(self, X):
                return np.zeros(len(X))

        out = b.run_tabpfn(daily, lambda categorical: Model())
        self.assertEqual(set(seen), {(100, False)})
        self.assertEqual(len(seen), len(b.RUNS) * len(b.YEARS))
        self.assertFalse(out[list(b.RUNS)].isna().any().any())


class ReportTest(unittest.TestCase):
    def test_report_and_record_agree(self):
        result, text = json.loads(b.RESULT.read_text()), (b.OUT / "report.md").read_text()
        scores = result["scores"]
        for year in map(str, b.YEARS):
            row = " | ".join(f"{scores[m]['pearson_log'][year]:.3f}" for m in ("panel", "spline", "tabpfn"))
            self.assertIn(f"| {year} | {row} |", text)
        for name in ("tabpfn_minus_panel", "tabpfn_minus_spline", "spline_minus_panel", "tabpfn_lags_minus_tabpfn", "spline_lags_minus_spline"):
            c = result["comparisons"][name]
            low, high = (f"{v:.3f}".replace("-", "−") for v in c["ci95"])
            self.assertIn(f"{c['difference']:+.3f}".replace("-", "−") + f" ({low} to {high})", text)

    def test_rq1_model_scores_match_the_main_record(self):
        scores, record = json.loads(b.RESULT.read_text())["scores"], json.loads(b.RECORD.read_text())
        for year, value in scores["panel"]["pearson_log"].items():
            self.assertAlmostEqual(value, record["held_out_seasons"][year]["weather"]["pearson_log"], places=3)


if __name__ == "__main__":
    unittest.main()
