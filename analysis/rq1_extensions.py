"""RQ1 extensions: school holidays, planning-area pooling and a platform-coverage check.

Exploratory, like the main models in rq1_hierarchical.py (all seasons were inspected first).
Each variant changes one thing against the main models and reports the heat curve, the
dry-spell curve and the 5 C warmer-day result next to the main values.

Platform coverage
  No outage calendar exists, so a zero means no log. The main events model is refitted; the
  check lists citywide days with no street-tree log, the model's probability of a citywide
  zero on each (independent negative-binomial Bezirksregion-days given the random effects),
  and days far below the model. The events model is then refitted with the improbable days
  masked.

School holidays
  Berlin school holidays from the KMK tables "Ferien im Schuljahr 2019/2020" to "2024/2025"
  (Berlin row; first and last day, school-free days included). Two indicators enter all three
  models: summer holidays, and the other in-season holidays and free days (Easter, the Friday
  after Ascension, Whitsun, 2 May 2025).

Planning areas
  The events and two-part volume models with partial pooling over Planungsräume instead of
  Bezirksregionen, with street-tree stock per planning area as the offset.

    PYTHONPATH=src:. python analysis/rq1_extensions.py --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import rq1_hierarchical as h

OUT = h.ROOT / "output/rq1_extensions"
IMPROBABLE_ZERO = 1e-3  # model probability of a citywide zero below which a zero day is a candidate outage
LOW_SHARE, LOW_EXPECTED = 0.1, 20.0  # or a day with at most 10% of at least 20 expected logs

# KMK, "Ferien im Schuljahr <y-1>/<y> in den Ländern in der Bundesrepublik Deutschland", Berlin row.
SCHOOL_HOLIDAYS = {
    2020: {"summer": [("2020-06-25", "2020-08-07")],
           "other": [("2020-04-06", "2020-04-17"), ("2020-05-22", "2020-05-22")]},
    2021: {"summer": [("2021-06-24", "2021-08-06")],
           "other": [("2021-03-29", "2021-04-10"), ("2021-05-14", "2021-05-14")]},
    2022: {"summer": [("2022-07-07", "2022-08-19")],
           "other": [("2022-04-11", "2022-04-23"), ("2022-05-27", "2022-05-27"), ("2022-06-07", "2022-06-07")]},
    2023: {"summer": [("2023-07-13", "2023-08-25")],
           "other": [("2023-04-03", "2023-04-14"), ("2023-05-19", "2023-05-19"), ("2023-05-30", "2023-05-30")]},
    2024: {"summer": [("2024-07-18", "2024-08-30")],
           "other": [("2024-03-25", "2024-04-05"), ("2024-05-10", "2024-05-10")]},
    2025: {"summer": [("2025-07-24", "2025-09-06")],
           "other": [("2025-04-14", "2025-04-25"), ("2025-05-02", "2025-05-02"), ("2025-05-30", "2025-05-30"),
                     ("2025-06-10", "2025-06-10")]},
}


def school_holidays(kind: str) -> set[dt.date]:
    out = set()
    for spans in SCHOOL_HOLIDAYS.values():
        for first, last in spans[kind]:
            out |= {d.date() for d in pd.date_range(first, last)}
    return out


def citywide_zero_log_probability(mu: np.ndarray, theta: float, day: np.ndarray) -> pd.Series:
    """Log probability that no unit logs anything on a day, for independent NB(mu, theta) unit-days."""
    term = theta * (math.log(theta) - np.logaddexp(math.log(theta), np.log(mu)))
    return pd.Series(term).groupby(day).sum()


def longest_zero_run(observed: pd.Series) -> int:
    """Longest run of consecutive calendar days with no log."""
    zero = sorted(observed.index[observed == 0])
    best = run = 0
    for previous, current in zip([None] + zero[:-1], zero):
        run = run + 1 if previous is not None and (current - previous).days == 1 else 1
        best = max(best, run)
    return best


def prepare(frame: pd.DataFrame) -> pd.DataFrame:
    complete = frame[["air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days"]].notna().all(axis=1)
    frame = frame[complete & (frame["stock"] > 0)].reset_index(drop=True)
    frame["school_summer"] = frame["date"].isin(school_holidays("summer"))
    frame["school_other"] = frame["date"].isin(school_holidays("other"))
    return frame


def curves(spec: h.Spec, fits: dict) -> dict:
    out = {"tmax_rate_ratio_events": h.tmax_curve(spec, fits["events"][1]),
           "dry_spell_rate_ratio_events": h.dry_curve(spec, fits["events"][1])}
    if "any" in fits:
        out["tmax_odds_ratio_any"] = h.tmax_curve(spec, fits["any"][1])
        out["tmax_ratio_litres_when_positive"] = h.tmax_curve(spec, fits["litres"][1])
    return out


def all_three(frame: pd.DataFrame, spec: h.Spec, need: list[float]) -> tuple[dict, dict]:
    fits = {k: h.fit_model(frame, spec, k) for k in ("events", "any", "litres")}
    d, f = fits["litres"]
    f.smear = float(np.mean(np.exp(d.y - f.eta)))
    result = {"models": {k: h.summary(v[1]) for k, v in fits.items()}, "smearing_factor_litres": f.smear,
              **curves(spec, fits), "warmer_day": h.warmer_day(frame, spec, fits, need)}
    return fits, result


# ---------------------------------------------------------------- variants

def coverage(frame: pd.DataFrame, spec: h.Spec) -> dict:
    d, f = h.fit_model(frame, spec, "events")
    days = frame["date"].to_numpy()
    mu = np.exp(f.eta)
    city = pd.DataFrame({"observed": frame.groupby("date")["events"].sum(),
                         "expected": pd.Series(mu).groupby(days).sum(),
                         "log_p_zero": citywide_zero_log_probability(mu, f.scale, days)})
    zero = city[city["observed"] == 0]
    improbable = zero[zero["log_p_zero"] < math.log(IMPROBABLE_ZERO)]
    low = city[(city["observed"] > 0) & (city["observed"] <= LOW_SHARE * city["expected"]) & (city["expected"] >= LOW_EXPECTED)]
    candidates = sorted(set(improbable.index) | set(low.index))
    panel = pd.read_csv(h.PANEL, usecols=["date", "events"])
    all_logs = panel.groupby("date")["events"].sum()
    out = {
        "main_events_refit": {"converged": f.converged, "tmax_rate_ratio": h.tmax_curve(spec, f)},
        "street_zero_log_days": {str(k): {"expected": float(r["expected"]), "p_citywide_zero": float(math.exp(r["log_p_zero"]))}
                                 for k, r in zero.iterrows()},
        "street_zero_log_days_by_year": {str(y): int(((city["observed"] == 0) & (pd.to_datetime(city.index).year == y)).sum())
                                         for y in h.YEARS},
        "longest_street_zero_run_days": longest_zero_run(city["observed"]),
        "all_linked_log_zero_days": sorted(all_logs.index[all_logs == 0].tolist()),
        "low_days": {str(k): {"observed": int(r["observed"]), "expected": float(r["expected"])} for k, r in low.iterrows()},
        "rules": {"improbable_zero_below": IMPROBABLE_ZERO, "low_share": LOW_SHARE, "low_expected_at_least": LOW_EXPECTED},
        "candidate_outage_days": [str(c) for c in candidates],
        "expected_logs_on_candidates": float(city.loc[candidates, "expected"].sum()) if candidates else 0.0,
    }
    if candidates:
        masked = frame[~frame["date"].isin(candidates)]
        _, g = h.fit_model(masked, spec, "events")
        out["masked_refit"] = {"rows": int(len(masked)), "converged": g.converged,
                               "tmax_rate_ratio": h.tmax_curve(spec, g), "dry_spell_rate_ratio": h.dry_curve(spec, g)}
    return out


def school(frame: pd.DataFrame, spec: h.Spec, need: list[float]) -> dict:
    spec.extra = ["school_summer", "school_other"]
    try:
        fits, result = all_three(frame, spec, need)
    finally:
        spec.extra = []
    result["school_holiday_effects"] = {
        k: {term: h.contrast(fits[k][1], [term], np.array([1.0])) for term in ("school_summer", "school_other", "holiday")}
        for k in fits}
    result["days"] = {"school_summer": int(frame.drop_duplicates("date")["school_summer"].sum()),
                      "school_other": int(frame.drop_duplicates("date")["school_other"].sum())}
    return result


def planning_areas(logs: pd.DataFrame, trees: pd.DataFrame, need: list[float]) -> dict:
    """Pool over Planungsräume. The pooling-unit column keeps the name bzr_id so the main code applies."""
    crosswalk = pd.read_csv(h.CROSSWALK, dtype={"tree_id": str, "plr_id": str}).set_index("tree_id")["plr_id"]
    plr = logs["tree_id"].map(crosswalk).fillna(logs["tree_id"].map(trees.set_index("pitid")["plr_id"]))
    logs = logs.assign(bzr_id=pd.to_numeric(plr, errors="coerce"))
    unmatched = int(logs["bzr_id"].isna().sum())
    logs = logs.dropna(subset=["bzr_id"])
    trees = trees.assign(bzr_id=trees["plr_id"])
    frame = prepare(h.region_days(logs, trees))
    h.log(f"planning-area frame: {len(frame)} rows, {frame['bzr_id'].nunique()} areas")
    spec = h.Spec(frame)
    fits, result = all_three(frame, spec, need)
    totals = frame.groupby("bzr_id")["events"].sum()
    result["units"] = {"planning_areas": int(frame["bzr_id"].nunique()), "rows": int(len(frame)),
                       "logs_modelled": int(frame["events"].sum()), "logs_without_planning_area": unmatched,
                       "areas_without_logs": int((totals == 0).sum()),
                       "areas_below_30_logs": int((totals < h.WEAK_EVENTS).sum())}
    result["regions"] = h.region_summary(frame, fits)
    return result


def run(inventory: Path) -> dict:
    logs, trees, audit = h.street_logs(inventory)
    frame = prepare(h.region_days(logs, trees))
    h.log(f"frame built: {len(frame)} region-days")
    spec = h.Spec(frame)
    need = json.loads(h.BENCHMARKS.read_text())["heat_response_in_litres"]["street_age_le15_need_l_per_day"]
    result = {"stage": "exploratory extensions of the RQ1 main models; seasons 2020-2025 all inspected before these fits",
              "audit": {"street_events_modelled": int(frame["events"].sum()), "region_days": int(len(frame)),
                        "days": int(frame["date"].nunique())}}
    OUT.mkdir(parents=True, exist_ok=True)

    def save():
        (OUT / "results.json").write_text(json.dumps(result, indent=2, default=str) + "\n")

    result["coverage"] = coverage(frame, spec); save()
    result["school_holidays"] = school(frame, spec, need); save()
    result["planning_areas"] = planning_areas(logs, trees, need); save()
    h.log("done")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inventory", type=Path, default=h.ROOT / "data/Berlin_trees.gpkg", help="2026 inventory")
    run(parser.parse_args().inventory)


if __name__ == "__main__":
    main()
