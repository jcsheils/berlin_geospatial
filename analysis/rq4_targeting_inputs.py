"""Count the inputs of the RQ4 targeting comparison. No watering data is read.

For street trees aged 5-19 in 2026 the script counts heat exposure, social status, distance to
a working street pump and whether the tree is past its district's municipal-care age. It also
restates the scale of logged water, the water and contractor cost of a supported tree, and the
break-even cost per tree, from results already recorded.

No tree is ranked and no area is prioritised here: the design fixes the rules first
(docs/rq4_targeting_design.md). Watering is never tabulated by tree age, because the RQ2
care-limit test depends on that comparison staying unseen.

    PYTHONPATH=src:. python -m analysis.rq4_targeting_inputs --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
from scipy.spatial import cKDTree

from analysis import care_limits, drought_grades
from analysis.build_feedback_benchmarks import ROOT, sha256

OUT = ROOT / "output/rq4_targeting/inputs.json"
PUMPS = ROOT / "data/processed/rq2_pumps/pump_register_osm.csv"
AREAS = ROOT / "data/spatial/lor_planungsraeume_2021.gpkg"
AREA_INDICATORS = ROOT / "output/equity/tables/lor_watering_equity_metrics.csv"
BENCHMARKS = ROOT / "output/feedback_benchmarks/benchmarks.json"
RQ1 = ROOT / "output/rq1_hierarchical/results.json"
SURVIVAL = ROOT / "output/rq3_one_year_survival/corrected.json"

AGES = (5, 19)
REFERENCE_YEAR = 2026
RADII_M = (100, 200, 300)
RADIUS_M = 200
BUDGETS = (500, 1000, 2000, 4000)
NOT_WORKING = ("broken", "locked")
LOW_STATUS = ("niedrig", "sehr niedrig")
HEAT = {"gering": "low", "mittel": "medium", "hoch": "high"}
REPLACEMENT_EUR = 3000  # new street tree with about three years of care (Drucksache 19/13426)
CONTRACTOR_EUR = (7, 12)  # per tree-watering, from the benchmarks
ROUNDS = (10, 13)  # waterings a season in the district programmes behind those prices


def percent(part: float, whole: float) -> float | None:
    return round(100 * float(part) / float(whole), 1) if whole else None


def nearest(points: np.ndarray, targets: np.ndarray) -> np.ndarray:
    return cKDTree(targets).query(points)[0]


def young_street_trees(inventory: Path) -> pd.DataFrame:
    return street_trees_aged(inventory, *AGES)


def street_trees_aged(inventory: Path, youngest: int, oldest: int) -> pd.DataFrame:
    expected = json.loads((ROOT / "data/raw/tree_inventory/snapshot.json").read_text())["uncompressed_sha256"]
    if sha256(inventory) != expected:
        raise ValueError(f"{inventory} is not the frozen inventory snapshot")
    trees = pyogrio.read_dataframe(
        inventory, layer="Berlin_trees", columns=["pitid", "source_layer", "pflanzjahr", "bezirk", "art_bot"]
    )
    trees = trees[trees["source_layer"].str.contains("strassenbaeume") & trees["pitid"].notna()]
    trees = trees.drop_duplicates("pitid").set_crs(25833, allow_override=True)
    trees["age"] = REFERENCE_YEAR - pd.to_numeric(trees["pflanzjahr"], errors="coerce")
    return trees[trees["age"].between(youngest, oldest)].copy()


def add_inputs(trees: gpd.GeoDataFrame) -> pd.DataFrame:
    pumps = pd.read_csv(PUMPS, low_memory=False)
    points = np.c_[trees.geometry.x, trees.geometry.y]
    groups = {
        "working": pumps["status_at_snapshot_end"].eq("working"),
        "working_or_unknown": pumps["status_at_snapshot_end"].isin(["working", "unknown"]),
        "not_working": pumps["status_at_snapshot_end"].isin(NOT_WORKING),
    }
    for name, rows in groups.items():
        trees[f"m_to_{name}"] = nearest(points, pumps.loc[rows, ["x_25833", "y_25833"]].to_numpy())
    areas = gpd.read_file(AREAS).to_crs(25833)
    areas.columns = [c.lower() if c != "geometry" else c for c in areas.columns]
    trees = gpd.sjoin(trees, areas[["plr_id", "geometry"]], how="left", predicate="within")
    trees = trees.drop_duplicates("pitid").drop(columns="index_right")
    # Only the area's heat and status columns are read; its watering columns are left out.
    indicators = pd.read_csv(AREA_INDICATORS, dtype={"plr_id": str}, usecols=["plr_id", "thermal_burden", "si_v"])
    trees = pd.DataFrame(trees.drop(columns="geometry")).merge(indicators, on="plr_id", how="left")
    trees["heat"] = trees["thermal_burden"].map(HEAT)
    trees["low_status"] = trees["si_v"].isin(LOW_STATUS).where(trees["si_v"].notna())
    trees["near_pump"] = trees["m_to_working"] <= RADIUS_M
    trees["care_limit"] = trees["bezirk"].map(care_limits.CURRENT)
    trees["drought_grade"] = drought_grades.grade(trees["art_bot"])
    return trees


def describe(group: pd.DataFrame) -> dict:
    return {"trees": len(group), "near_working_pump_pct": percent(group["near_pump"].sum(), len(group))}


def count_inputs(trees: pd.DataFrame) -> dict:
    n = len(trees)
    known = trees.dropna(subset=["heat", "low_status"])
    high = known["heat"].eq("high")
    low = known["low_status"].astype(bool)
    stated = trees["care_limit"].notna()
    past = trees["age"] > trees["care_limit"]
    only_broken = (trees["m_to_not_working"] <= RADIUS_M) & ~trees["near_pump"]
    per_area = trees.dropna(subset=["heat", "low_status"]).groupby("plr_id").agg(
        near_pump=("near_pump", "mean"), heat=("heat", "first"), status=("si_v", "first")
    )
    ranks = pd.DataFrame({
        "pump_access": per_area["near_pump"],
        "heat": per_area["heat"].map({"low": 1, "medium": 2, "high": 3}),
        "low_social_status": per_area["status"].map({"hoch": 1, "mittel": 2, "niedrig": 3, "sehr niedrig": 4}),
    })
    rho = ranks.corr("spearman").round(2)
    return {
        "trees": n,
        "trees_without_heat_or_status_class": n - len(known),
        "by_heat": {k: describe(known[known["heat"] == k]) for k in ("low", "medium", "high")},
        "by_status": {"low_or_very_low": describe(known[low]), "medium_or_high": describe(known[~low])},
        "high_heat_and_low_status": {
            **describe(known[high & low]),
            "pct_of_high_heat_trees": percent((high & low).sum(), high.sum()),
            "pct_of_low_status_trees": percent((high & low).sum(), low.sum()),
        },
        "pump_access": {
            "within_m_of_working_pump_pct": {str(r): percent((trees["m_to_working"] <= r).sum(), n) for r in RADII_M},
            "within_m_counting_unknown_as_working_pct": {
                str(r): percent((trees["m_to_working_or_unknown"] <= r).sum(), n) for r in RADII_M
            },
            "only_a_broken_or_locked_pump_within_200_m": int(only_broken.sum()),
        },
        "municipal_care": {
            "limit_stated_for_district": int(stated.sum()),
            "limit_not_stated": int((~stated).sum()),
            "past_the_stated_limit": int((past & stated).sum()),
            "past_the_stated_limit_pct_of_stated": percent((past & stated).sum(), stated.sum()),
        },
        "drought_grade_of_species_pct": {
            **{str(g): percent(trees["drought_grade"].eq(g).sum(), n) for g in (1, 2, 3, 4)},
            "not_graded": percent(trees["drought_grade"].isna().sum(), n),
        },
        "planning_areas": {
            "with_young_street_trees_and_classes": len(per_area),
            "spearman": {
                "pump_access_and_heat": float(rho.loc["pump_access", "heat"]),
                "pump_access_and_low_social_status": float(rho.loc["pump_access", "low_social_status"]),
                "heat_and_low_social_status": float(rho.loc["heat", "low_social_status"]),
            },
        },
    }


def scale(benchmarks: dict, logged_litres_per_day: float, survival: dict) -> dict:
    trees = benchmarks["inventory"]["street_age_le15_2025"]
    need_low, need_high = benchmarks["heat_response_in_litres"]["street_age_le15_need_l_per_day"]
    season_low, season_high = benchmarks["water_budget"]["guidance_season_need_per_young_tree_l"]
    logged = [v for v in benchmarks["water_budget"]["logged_season_million_l"].values()]
    reached = sorted(s["watered_trees"] for s in benchmarks["per_season_apr_sep"].values())
    effect = survival["analyses"]["primary_any_log_2020_2024_age_0_15"]
    best, worst = effect["ci95_pp_cluster_bootstrap"]
    fewer = {"estimate": -effect["risk_difference_pp"], "best_case": -best, "worst_case": -worst}
    return {
        "logged_l_per_season_day": round(logged_litres_per_day),
        "young_street_trees_le15": trees,
        "trees_whose_reference_need_all_logs_would_meet": [
            round(logged_litres_per_day / (need_high / trees)), round(logged_litres_per_day / (need_low / trees))
        ],
        "trees_watered_per_season": {"min": reached[0], "median": float(np.median(reached)), "max": reached[-1]},
        "budgets": {
            str(k): {
                "reference_need_million_l": [round(k * season_low / 1e6, 2), round(k * season_high / 1e6, 2)],
                "times_the_water_logged_in_a_season": [
                    round(k * season_low / 1e6 / max(logged), 1), round(k * season_high / 1e6 / min(logged), 1)
                ],
                "contractor_cost_eur": [k * CONTRACTOR_EUR[0] * ROUNDS[0], k * CONTRACTOR_EUR[1] * ROUNDS[1]],
                "fewer_removals_a_year": {name: round(k * pp / 100, 1) for name, pp in fewer.items()},
            }
            for k in BUDGETS
        },
        "break_even_eur_per_tree_and_year": {
            name: round(pp / 100 * REPLACEMENT_EUR, 2) for name, pp in fewer.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    args = parser.parse_args()
    rq1 = json.loads(RQ1.read_text())
    result = {
        "note": "Input counts only. No watering data read, no tree ranked.",
        "population": f"Street trees aged {AGES[0]}-{AGES[1]} in {REFERENCE_YEAR}, 2026 inventory",
        "pump_status_date": "2026-07-27 (OpenStreetMap)",
        "radius_m": RADIUS_M,
        "inputs": count_inputs(add_inputs(young_street_trees(args.inventory))),
        "scale": scale(json.loads(BENCHMARKS.read_text()), rq1["warmer_day"]["observed_mean_daily"]["litres"], json.loads(SURVIVAL.read_text())),
        "inputs_sha256": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in (PUMPS, AREAS, AREA_INDICATORS, BENCHMARKS, RQ1, SURVIVAL)
        } | {"inventory": sha256(args.inventory)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
