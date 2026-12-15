"""RQ1 benchmark: does a flexible model predict left-out seasons better than the weather model?

The RQ1 event model (analysis/rq1_hierarchical.py) describes heat and drought with a few splines and
no interactions. TabPFN-2 (Hollmann et al., Nature 2025, doi:10.1038/s41586-024-08328-6), a model
for small tables pretrained on synthetic data, has no such restriction. If it predicts
left-out seasons no better, the simpler model captures most of what its inputs can explain.

Exploratory: all seasons had been inspected before. What follows was settled before the first run.

Comparison
  Each season 2020-2025 is predicted from the other five. The score is the correlation between
  predicted and observed citywide daily logs on the log scale, as in the main report. It ignores a
  season's overall level, which weather cannot predict.

Models
  panel          the RQ1 event model on 143 Bezirksregionen, summed to the city (main report)
  spline         the same splines as a linear regression on one citywide row per day
  tabpfn         TabPFN on the same citywide rows and the same seven inputs: Tmax, rain today, rain
                 yesterday, dry days before today, weekday, public holiday, day of year
  tabpfn and spline predict log(1 + logs). The level of each training season is removed first, with
  the season effects of a spline regression on the training seasons only.

Checks
  tabpfn_calendar     weekday, holiday and day of year only
  tabpfn_season_mean  the plain mean of each training season removed instead
  tabpfn_lags         two more inputs, rain of the previous 7 days and mean Tmax of the previous 3;
  spline_lags         the spline regression with the same two inputs
  without candidate outages: every model scored again without the eight days of the RQ1 extensions

Reading
  Difference in mean correlation over the six seasons, TabPFN minus the other model, with a 95%
  interval from 2,000 resamples of 14-day blocks within seasons. A difference of 0.05 matters; weather
  itself adds about 0.31 to the calendar.
    better          the interval is above 0 and the difference is at least 0.05
    about as good   the whole interval lies within 0.05 of 0
    unresolved      anything else

Stages (the second runs in its own environment, requirements-tabpfn.txt)

    PYTHONPATH=src:. python -m analysis.rq1_benchmark table --inventory data/Berlin_trees.gpkg
    python -m analysis.rq1_benchmark tabpfn
    PYTHONPATH=src:. python -m analysis.rq1_benchmark score
"""
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/rq1_benchmark"
TABLE, PREDICTIONS, RUN, RESULT = OUT / "daily.csv", OUT / "tabpfn_predictions.csv", OUT / "tabpfn_run.json", OUT / "result.json"
RECORD = ROOT / "output/rq1_hierarchical/results.json"
EXTENSIONS = ROOT / "output/rq1_extensions/results.json"
YEARS = list(range(2020, 2026))
CALENDAR = ["weekday", "holiday", "doy"]
WEATHER = ["air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days"]
LAGS = ["previous_7d_rain_mm", "tmax_previous_3d"]
CATEGORICAL = ["weekday", "holiday"]
RUNS = {  # column: (inputs, how the level of a training season is removed)
    "tabpfn": (WEATHER + CALENDAR, "season_effect"),
    "tabpfn_calendar": (CALENDAR, "season_effect"),
    "tabpfn_season_mean": (WEATHER + CALENDAR, "season_mean"),
    "tabpfn_lags": (WEATHER + CALENDAR + LAGS, "season_effect"),
}
COMPARISONS = [("tabpfn", "panel"), ("tabpfn", "spline"), ("tabpfn_season_mean", "panel"), ("tabpfn_lags", "spline_lags"),
               ("tabpfn_lags", "tabpfn"), ("spline_lags", "spline"), ("spline", "panel")]
MARGIN = 0.05
RESAMPLES = 2000
SEED = 42


# ---------------------------------------------------------------- table

def spline_regression(daily: pd.DataFrame, spec, year: int, lags: bool = False) -> tuple[pd.Series, pd.Series]:
    """Predictions for `year` from the other seasons, and the target with training-season levels removed."""
    spec.extra = ["previous_7d_rain_mm"] if lags else []
    rows = daily.dropna(subset=LAGS) if lags else daily
    X, names = spec.fixed(rows, lags="heat3" if lags else "main")
    spec.extra = []
    y = np.log1p(rows["events"].to_numpy(float))
    drop = {f"year_{year}", "year_2021" if year == 2020 else None}
    keep = np.array([n not in drop for n in names])
    X, names = X[:, keep], [n for n, k in zip(names, keep) if k]
    train = (rows["year"] != year).to_numpy()
    beta = np.linalg.lstsq(X[train], y[train], rcond=None)[0]
    season = np.array([n.startswith("year_") for n in names])
    level = X[:, season] @ beta[season]
    return pd.Series(X @ beta, index=rows.index)[~train], pd.Series(y - level, index=rows.index)[train]


def table(inventory: Path) -> pd.DataFrame:
    from analysis import rq1_hierarchical as h

    logs, trees, _ = h.street_logs(inventory)
    frame = h.region_days(logs, trees)
    frame = frame[frame[WEATHER].notna().all(axis=1) & (frame["stock"] > 0)].reset_index(drop=True)
    spec = h.Spec(frame)
    inputs = WEATHER + LAGS + CALENDAR
    daily = frame.groupby("date").agg(events=("events", "sum"), year=("year", "first"), block=("block", "first"),
                                      **{c: (c, "first") for c in inputs}).reset_index()
    record = json.loads(RECORD.read_text())
    variances = record["models"]["events"]["variances"]
    tau = np.array([variances[k] for k in ("region", "heat_slope", "region_season")])
    for year in YEARS:
        panel = h.held_out_prediction(frame, spec, tau, year, weather=True)
        daily.loc[daily["year"] == year, "panel"] = panel.reindex(daily.loc[daily["year"] == year, "date"]).to_numpy()
        h.log(f"event model without {year}: done")
        for column, lags in (("spline", False), ("spline_lags", True)):
            predicted, target = spline_regression(daily, spec, year, lags)
            daily.loc[predicted.index, column] = predicted
            if not lags:
                daily.loc[target.index, f"target_without_{year}"] = target
    daily["holiday"] = daily["holiday"].astype(int)
    daily["events"] = daily["events"].astype(int)
    check_record(daily, record)
    return daily


def check_record(daily: pd.DataFrame, record: dict, tolerance: float = 1e-3) -> None:
    """The benchmark may run only if the event model gives the recorded scores for every season."""
    for year, score in correlations(daily, "panel").items():
        recorded = record["held_out_seasons"][str(year)]["weather"]["pearson_log"]
        if abs(score - recorded) > tolerance:
            raise ValueError(f"{year}: recorded {recorded:.4f}, refitted {score:.4f}")


# ---------------------------------------------------------------- TabPFN

def run_tabpfn(daily: pd.DataFrame, make_model) -> pd.DataFrame:
    """Every run of RUNS for every left-out season. The held-out season's logs are never passed on."""
    out = daily[["date", "year"]].copy()
    for column, (inputs, level) in RUNS.items():
        rows = daily.dropna(subset=inputs)
        for year in YEARS:
            train, test = rows[rows["year"] != year], rows[rows["year"] == year]
            if level == "season_effect":
                y = train[f"target_without_{year}"]
            else:
                y = np.log1p(train["events"])
                y = y - y.groupby(train["year"]).transform("mean")
            model = make_model([inputs.index(c) for c in CATEGORICAL])
            model.fit(train[inputs].to_numpy(float), y.to_numpy(float))
            out.loc[test.index, column] = model.predict(test[inputs].to_numpy(float))
            print(f"{column} without {year}: {len(train)} days in, {len(test)} days out", flush=True)
    return out


def tabpfn_stage(device: str) -> None:
    import hashlib

    import tabpfn
    import torch
    from tabpfn import TabPFNRegressor
    from tabpfn.constants import ModelVersion

    def make_model(categorical: list[int]):
        return TabPFNRegressor.create_default_for_version(ModelVersion.V2, categorical_features_indices=categorical,
                                                          random_state=SEED, device=device)

    weights = Path(make_model([]).model_path)
    start = time.time()
    out = run_tabpfn(pd.read_csv(TABLE), make_model)
    out.to_csv(PREDICTIONS, index=False, float_format="%.6f")
    RUN.write_text(json.dumps({
        "model": "TabPFN-2 regressor, default settings, mean of the predicted distribution",
        "weights": weights.name, "weights_sha256": hashlib.sha256(weights.read_bytes()).hexdigest(), "tabpfn": tabpfn.__version__,
        "torch": torch.__version__, "device": device, "machine": platform.machine(), "seed": SEED,
        "fits": len(RUNS) * len(YEARS), "seconds": round(time.time() - start)}, indent=2) + "\n")


# ---------------------------------------------------------------- scores

def correlations(daily: pd.DataFrame, column: str) -> dict[int, float]:
    out = {}
    for year, season in daily.dropna(subset=[column]).groupby("year"):
        out[int(year)] = float(np.corrcoef(season[column], np.log1p(season["events"]))[0, 1])
    return out


def rank_correlations(daily: pd.DataFrame, column: str) -> dict[int, float]:
    return {int(year): float(season[column].rank().corr(season["events"].rank()))
            for year, season in daily.dropna(subset=[column]).groupby("year")}


def resampled_means(daily: pd.DataFrame, columns: list[str]) -> np.ndarray:
    """Mean correlation over seasons, per resample and column; the same blocks are drawn for every column."""
    rng = np.random.default_rng(SEED)
    total = np.zeros((RESAMPLES, len(columns)))
    for _, season in daily.groupby("year"):
        y = np.log1p(season["events"].to_numpy(float))
        P = season[columns].to_numpy(float)
        # Sums per block are enough for a correlation, so each resample only adds up blocks.
        parts = np.column_stack([np.ones(len(y)), y, y * y, P, P * P, P * y[:, None]])
        blocks = pd.DataFrame(parts).groupby(season["block"].to_numpy()).sum().to_numpy()
        draws = rng.multinomial(len(blocks), np.full(len(blocks), 1 / len(blocks)), size=RESAMPLES)
        s = draws @ blocks
        k, n = len(columns), s[:, [0]]
        my, mp = s[:, [1]] / n, s[:, 3:3 + k] / n
        cov = s[:, 3 + 2 * k:] / n - mp * my
        total += cov / np.sqrt((s[:, [2]] / n - my ** 2) * (s[:, 3 + k:3 + 2 * k] / n - mp ** 2))
    return total / daily["year"].nunique()


def reading(difference: float, low: float, high: float) -> str:
    if low > 0 and difference >= MARGIN:
        return "better"
    if low > -MARGIN and high < MARGIN:
        return "about as good"
    return "unresolved"


def compare(daily: pd.DataFrame, first: str, second: str) -> dict:
    rows = daily.dropna(subset=[first, second])
    a, b = correlations(rows, first), correlations(rows, second)
    draws = resampled_means(rows, [first, second])
    low, high = np.quantile(draws[:, 0] - draws[:, 1], [0.025, 0.975])
    difference = float(np.mean(list(a.values())) - np.mean(list(b.values())))
    return {"days": len(rows), "difference": difference, "ci95": [float(low), float(high)],
            "by_season": {str(y): a[y] - b[y] for y in a}, "reading": reading(difference, low, high)}


def score(daily: pd.DataFrame, outages: list[str]) -> dict:
    models = ["panel", "spline", "spline_lags", *RUNS]
    kept = daily[~daily["date"].isin(outages)]

    def scores(rows: pd.DataFrame) -> dict:
        out = {}
        for m in models:
            pearson, spearman = correlations(rows, m), rank_correlations(rows, m)
            out[m] = {"pearson_log": {str(k): v for k, v in pearson.items()}, "pearson_log_mean": float(np.mean(list(pearson.values()))),
                      "spearman_mean": float(np.mean(list(spearman.values())))}
        return out

    return {"stage": "exploratory; seasons 2020-2025 all inspected before", "days": len(daily), "margin": MARGIN,
            "resamples": RESAMPLES, "scores": scores(daily),
            "comparisons": {f"{a}_minus_{b}": compare(daily, a, b) for a, b in COMPARISONS},
            "without_candidate_outages": {"days": len(kept), "scores": scores(kept),
                                          "comparisons": {f"{a}_minus_{b}": compare(kept, a, b) for a, b in COMPARISONS[:2]}}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=("table", "tabpfn", "score"))
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg", help="2026 inventory")
    parser.add_argument("--device", default="cpu", help="where TabPFN runs; the recorded run used the device in tabpfn_run.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage == "table":
        table(args.inventory).to_csv(TABLE, index=False, float_format="%.6f")
    elif args.stage == "tabpfn":
        tabpfn_stage(args.device)
    else:
        daily = pd.read_csv(TABLE).merge(pd.read_csv(PREDICTIONS).drop(columns="year"), on="date", validate="one_to_one")
        outages = json.loads(EXTENSIONS.read_text())["coverage"]["candidate_outage_days"]
        result = score(daily, outages)
        RESULT.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
