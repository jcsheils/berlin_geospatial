"""Exploratory RQ3 tests: where should watering show most clearly, if it helps?

These analyses were not in any plan written before the data were seen. Every test listed
below is run and reported, whatever its result, with Holm-adjusted p-values across the set.

Crown health (street trees aged 1-15 in 2020, fixed effects for planning area and planting
year x genus group, 95% intervals from resampling planning areas):

  x1_acute_2025     watered in the 2025 season before the August 2025 flight, against trees
                    never watered before it; change in sunlit NDVI 2020-2025
  x2_acute_2020     watered in the 2020 season before the first August 2020 flight, against
                    trees not watered before the last; change in sunlit NDVI 2015-2020
                    (trees planted 2005-2014)
  x3_acute_2023     watered in the 2023 season before the August 2023 flight, against trees
                    never watered before it; change in green share 2020-2023 (colour images)
  x4_litres         among trees watered between the 2020 and 2025 flights only: gain per
                    tenfold more litres logged; change in sunlit NDVI 2020-2025
  x5_youngest_1_5   the primary trend over levels of care, trees aged 1-5 in 2020

One-year survival (street trees in the 2025 inventory, removal by the 2026 inventory, exact
strata of district x planting year x genus group, logs April-September 2020-2024):

  x6_youngest_0_5   any log, trees aged 0-5 in 2025
  x7_three_days     three or more log days in one season, against never watered, ages 0-15
  x8_two_seasons    logs in two or more seasons, against never watered, ages 0-15

    PYTHONPATH=src:. python analysis/rq3_exploratory.py --tables DIR --inventory GPKG
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import rq3_crown_health_projection as crown
from analysis import rq3_crown_health_test as ct
from analysis import rq3_four_year_projection as four_year
from analysis import rq3_one_year_survival as one_year

OUT = one_year.ROOT / "output/rq3_exploratory"
REPS = 2000
SEASON_START = (4, 1)
YOUNG_CROWN = crown.YOUNG_AGES
FLIGHT_2020_START = dt.date(2020, 8, 1)


def season_logs(logs: pd.DataFrame, year: int, before: dt.date) -> set:
    start = dt.date(year, *SEASON_START)
    return set(logs.loc[(logs["date"] >= start) & (logs["date"] < before), "tree_id"])


def logged_before(logs: pd.DataFrame, before: dt.date) -> set:
    return set(logs.loc[logs["date"] < before, "tree_id"])


def sample(frame: pd.DataFrame, t: np.ndarray, earlier: str, later: str, measure: str) -> pd.DataFrame:
    """Change in the 2 m disc between two flights, for discs wholly inside both images."""
    y = frame[f"{measure}_2m_{later}"].to_numpy(float) - frame[f"{measure}_2m_{earlier}"].to_numpy(float)
    keep = np.isfinite(y) & frame[f"full_2m_{earlier}"].to_numpy(bool) & frame[f"full_2m_{later}"].to_numpy(bool)
    out = pd.DataFrame({"y": y, "t": t, "plr_id": frame["plr_id"].to_numpy(),
                        "planting_year": frame["planting_year"].to_numpy(), "genus_group": frame["genus_group"].to_numpy()})
    return out[keep].reset_index(drop=True)


def contrast(frame: pd.DataFrame, treated: pd.Series, control: pd.Series, earlier: str, later: str, measure: str) -> pd.DataFrame:
    chosen = frame[treated | control]
    return sample(chosen, treated[treated | control].to_numpy(float), earlier, later, measure)


def crown_samples(tables: Path) -> dict[str, tuple[pd.DataFrame, dict]]:
    trees = ct.tree_table(tables)
    logs = one_year.load_raw_logs()
    young = trees[trees["age_2020"].between(*YOUNG_CROWN)]
    out = {}

    clean = ~young["watered_before_baseline"]
    never_2025 = ~young["pitid"].isin(logged_before(logs, crown.OUTCOME_FLIGHT_START))
    acute_2025 = young["pitid"].isin(season_logs(logs, 2025, crown.OUTCOME_FLIGHT_START)) & clean
    out["x1_acute_2025"] = (contrast(young, acute_2025, never_2025, "2020", "2025", "veg_ndvi"),
                            {"estimand": "watered in the 2025 season minus never watered; sunlit NDVI change 2020-2025"})

    standing = trees[trees["planting_year"].between(crown.BASELINE_YEAR - YOUNG_CROWN[1], crown.PLACEBO_LAST_PLANTING)]
    acute_2020 = standing["pitid"].isin(logged_before(logs, FLIGHT_2020_START))
    never_2020 = ~standing["pitid"].isin(logged_before(logs, crown.BASELINE_FLIGHT_END + dt.timedelta(days=1)))
    out["x2_acute_2020"] = (contrast(standing, acute_2020, never_2020, "2015", "2020", "veg_ndvi"),
                            {"estimand": "watered in 2020 before the flight minus not watered; sunlit NDVI change 2015-2020"})

    never_2023 = ~young["pitid"].isin(logged_before(logs, ct.FLIGHT_2023_START))
    acute_2023 = young["pitid"].isin(season_logs(logs, 2023, ct.FLIGHT_2023_START)) & clean
    out["x3_acute_2023"] = (contrast(young, acute_2023, never_2023, "2020rgb", "2023", "gcc"),
                            {"estimand": "watered in the 2023 season minus never watered; green-share change 2020-2023"})

    between = logs[(logs["date"] > crown.BASELINE_FLIGHT_END) & (logs["date"] < crown.OUTCOME_FLIGHT_START)]
    litres = between.groupby("tree_id")["recorded_litres"].sum()
    watered = young[young["watered"]]
    out["x4_litres"] = (sample(watered, np.log10(watered["pitid"].map(litres).to_numpy(float)), "2020", "2025", "veg_ndvi"),
                        {"estimand": "gain per tenfold more litres, watered trees only; sunlit NDVI change 2020-2025"})

    out["x5_youngest_1_5"] = (ct.build(trees, {"ages": (1, 5)}),
                              {"estimand": "gain from no care to sustained care (3 x trend), ages 1-5"})
    return out


def crown_estimate(name: str, data: pd.DataFrame, meta: dict, reps: int) -> dict:
    trend = name == "x5_youngest_1_5"
    result = ct.estimate(data, {"ages": (1, 5)} if trend else {"treat": "custom"}, reps)
    if name == "x4_litres":
        result.update({"treated": len(data), "controls": 0,
                       "median_litres": float(10 ** np.median(data["t"]))})
    result["estimand"] = meta["estimand"]
    low, high = result["ci95_cluster_robust"]
    se = (high - low) / (2 * ct.Z95)
    result["p_cluster_robust"] = math.erfc(abs(result["difference"] / se) / math.sqrt(2)) if se > 0 else None
    result["favours_watering"] = result["difference"] > 0
    return result


def survival_rows(cohort: pd.DataFrame, logs: pd.DataFrame) -> dict[str, tuple[pd.DataFrame, str, str]]:
    """Cohort, exposure column and estimand of each survival test."""
    cohort = cohort.copy()
    exposure_logs = logs[logs["year"].between(*one_year.EXPOSURE_YEARS)]
    seasons = four_year.season_table(exposure_logs).groupby("tree_id").agg(days=("days", "max"), seasons=("year", "nunique"))
    cohort["three_days"] = cohort["watered"] & (cohort["pitid"].map(seasons["days"]).fillna(0) >= 3)
    cohort["two_seasons"] = cohort["watered"] & (cohort["pitid"].map(seasons["seasons"]).fillna(0) >= 2)
    young = cohort[cohort["age"].between(*one_year.YOUNG_AGES)]
    return {
        "x6_youngest_0_5": (cohort[cohort["age"].between(0, 5)], "watered", "any log 2020-2024 minus matched never watered, ages 0-5"),
        "x7_three_days": (young[young["watered"] == young["three_days"]], "three_days", "three or more log days in a season minus never watered"),
        "x8_two_seasons": (young[young["watered"] == young["two_seasons"]], "two_seasons", "logs in two or more seasons minus never watered"),
    }


def survival_estimates(inventory: Path, reps: int) -> dict:
    logs = one_year.load_raw_logs()
    cohort = one_year.attach_outcomes(one_year.add_exposure(one_year.load_cohort(), logs), inventory)
    p0 = one_year.baseline_risks()["young"]
    out = {}
    for name, (frame, treat, estimand) in survival_rows(cohort, logs).items():
        result = one_year.att(frame, treat, "removed", p0, bootstrap=reps)
        result["estimand"] = estimand + "; removal risk difference, percentage points"
        result["p_cluster_robust"] = result.pop("p_two_sided")
        result["favours_watering"] = result["risk_difference_pp"] < 0
        out[name] = result
    return out


def holm(p: dict[str, float]) -> dict[str, float]:
    order = sorted(p, key=p.get)
    adjusted, running = {}, 0.0
    for rank, name in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p[name]))
        adjusted[name] = running
    return adjusted


def run(tables: Path, inventory: Path, reps: int = REPS) -> dict:
    results = {name: crown_estimate(name, data, meta, reps) for name, (data, meta) in crown_samples(tables).items()}
    results.update(survival_estimates(inventory, reps))
    adjusted = holm({k: v["p_cluster_robust"] for k, v in results.items() if v.get("p_cluster_robust") is not None})
    for name, value in adjusted.items():
        results[name]["p_holm"] = value
    return {
        "stage": "exploratory; not in any plan written before the data were seen",
        "tests": len(results),
        "bootstrap": {"reps": reps, "seed": ct.SEED, "cluster": "planning area"},
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tables", type=Path, default=ct.DATA)
    parser.add_argument("--inventory", type=Path, default=ct.INVENTORY_2026)
    parser.add_argument("--reps", type=int, default=REPS)
    args = parser.parse_args()
    result = run(args.tables, args.inventory, args.reps)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: {f: v.get(f) for f in ("difference", "risk_difference_pp", "ci95_bootstrap", "ci95_pp_cluster_bootstrap",
                                                  "p_cluster_robust", "p_holm", "treated", "controls")}
                      for k, v in result["results"].items()}, indent=1))


if __name__ == "__main__":
    main()
