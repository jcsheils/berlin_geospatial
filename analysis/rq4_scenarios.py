"""RQ4: what scaling up, retargeting and funding volunteer watering could achieve.

Arithmetic from recorded results, not a forecast (docs/revised_research_design_2026_11.md).

Scale-up      100,000 participants giving 100-2,000 L a season: how much of young street trees' need
              that covers under today's pattern and if all of it went to them, what it adds to
              public supply, and how long the working pumps would run on the busiest day.
Retargeting   A quarter, half or all of the litres logged on street trees older than 20 years move to
              street trees aged 11-20, the gap after municipal watering ends.
Break-even    What avoided replacements are worth against the cost of watering, and how many avoided
              losses a yearly budget needs.

Litres come from the platform export, April-September 2020-2025. Age is season year minus planting
year in the 2025 inventory, which covers every logged street tree.

    PYTHONPATH=src:. python -m analysis.rq4_scenarios --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import rq1_hierarchical as rq1
from analysis import rq3_one_year_survival as one_year
from analysis import rq4_targeting_inputs as inputs
from analysis.build_feedback_benchmarks import ANNUAL_STREET_TREE_MORTALITY, BWB_WATER_SOLD_M3, ROOT, sha256

OUT = ROOT / "output/rq4_targeting/scenarios.json"
PARTICIPANTS = 100_000
LITRES_EACH = (100, 500, 1000, 2000)
# Drucksache 19/26121 (answer of 4 June 2026): emergency wells in working order and not, and average output.
PUMPS_WORKING, PUMPS_NOT_WORKING = 1536, 435
PUMP_L_PER_HOUR = 1500
NEED_L_PER_WEEK = (70, 100)
SHIFTS = (0.25, 0.5, 1.0)
FROM_OLDER_THAN, TO_AGES = 20, (11, 20)
WELL_WATERED_L = 500  # a season; the threshold of the survival analysis
YEARLY_COSTS = (50_000, 100_000, 200_000)
AGE_GROUPS = {"0-15": (0, 15), "11-20": (11, 20), "21 and older": (21, 500)}


def litres_by_tree_group(inventory: Path) -> tuple[pd.DataFrame, dict]:
    """Season litres per tree group and year, and the daily citywide totals."""
    trees, street_ids = rq1.street_trees(inventory)
    logs = one_year.load_raw_logs()
    logs = logs[logs["calendar_month"].between(4, 9)].copy()
    planted = trees.drop_duplicates("pitid").set_index("pitid")["planting_year"]
    logs["age"] = logs["year"] - logs["tree_id"].map(planted)
    logs["street"] = logs["tree_id"].isin(street_ids)
    total = logs.groupby("year")["recorded_litres"].sum()
    out = pd.DataFrame({"all": total, "street": logs[logs["street"]].groupby("year")["recorded_litres"].sum()})
    for name, (low, high) in AGE_GROUPS.items():
        rows = logs["street"] & logs["age"].between(low, high)
        out[name] = logs[rows].groupby("year")["recorded_litres"].sum()
    if logs.loc[logs["street"], "age"].isna().any():
        raise ValueError("a logged street tree has no planting year")
    out["0-15, trees"] = logs[logs["street"] & logs["age"].between(0, 15)].groupby("year")["tree_id"].nunique()
    days = logs.groupby("date")["recorded_litres"].sum()
    peak = {"busiest_day": str(days.idxmax()), "litres": float(days.max()),
            "busiest_day_by_season": {int(y): round(float(g.max() / (total[y] / n)), 1) for (y, g), n in zip(
                days.groupby([d.year for d in days.index]), season_lengths())}}
    return out.fillna(0.0), peak


def season_lengths() -> list[int]:
    dates = pd.to_datetime(pd.read_csv(rq1.PANEL, usecols=["date"])["date"].unique())
    return dates.year.value_counts().sort_index().tolist()


def scale_up(litres: pd.DataFrame, peak: dict, need_l: tuple, young_trees: int) -> dict:
    to_young = float(litres["0-15"].sum() / litres["all"].sum())
    days = float(np.mean(season_lengths()[1:]))  # full seasons; 2020 starts on 18 May
    factor = max(peak["busiest_day_by_season"].values())
    need = [young_trees * n for n in need_l]
    rows = {}
    for each in LITRES_EACH:
        total = PARTICIPANTS * each
        busiest = total / days * factor
        rows[str(each)] = {
            "million_l": round(total / 1e6, 1),
            "times_the_best_season_so_far": round(total / float(litres["all"].max())),
            "pct_of_young_need_at_todays_pattern": [round(100 * to_young * total / n, 1) for n in need[::-1]],
            "pct_of_young_need_if_all_went_there": [round(100 * total / n) for n in need[::-1]],
            "pct_of_public_supply": round(100 * total / 1000 / BWB_WATER_SOLD_M3, 4),
            "busiest_day_million_l": round(busiest / 1e6, 2),
            "pump_hours_on_the_busiest_day": round(busiest / (PUMPS_WORKING * PUMP_L_PER_HOUR), 1),
        }
    return {"participants": PARTICIPANTS, "share_of_litres_reaching_young_street_trees_today_pct": round(100 * to_young, 1),
            "by_litres_each": rows,
            "litres_each_to_meet_all_young_need": {
                "todays_pattern": [round(n / to_young / PARTICIPANTS) for n in need],
                "all_to_young_trees": [round(n / PARTICIPANTS) for n in need]},
            "ten_litre_cans_per_person_and_week_to_meet_all_young_need": [round(w * young_trees / PARTICIPANTS / 10, 1)
                                                                        for w in NEED_L_PER_WEEK]}


def pump_supply(young_near_pump: int) -> dict:
    """Minutes a working pump would run each week to water every young street tree within 200 m of one."""
    weekly = [young_near_pump * w / PUMPS_WORKING for w in NEED_L_PER_WEEK]
    return {"young_street_trees_within_200_m_2026": young_near_pump, "litres_per_pump_and_week": [round(w) for w in weekly],
            "minutes_per_pump_and_week": [round(60 * w / PUMP_L_PER_HOUR) for w in weekly]}


def retargeting(litres: pd.DataFrame, trees_in_gap: int, need_l: tuple, effects: dict) -> dict:
    older = litres["21 and older"]
    seasons = {"average season": float(older.mean()), "best season": float(older.max())}
    rows = {}
    for name, available in seasons.items():
        for share in SHIFTS:
            moved = share * available
            supplied = moved / WELL_WATERED_L
            rows[f"{name}, {round(100 * share)}%"] = {
                "litres_moved": round(moved),
                "trees_fully_supplied": [round(moved / n) for n in need_l[::-1]],
                "trees_with_500_l": round(supplied),
                "pct_of_trees_aged_11_20": round(100 * supplied / trees_in_gap, 1),
                "fewer_removals_a_year": {k: round(supplied * v / 100, 1) for k, v in effects.items()},
            }
    return {"street_trees_aged_11_20": trees_in_gap, "effect_points_at_500_l": effects,
            "share_of_street_litres_on_trees_older_than_20_pct": round(100 * float(older.sum() / litres["street"].sum()), 1),
            "rows": rows}


def break_even(removal_pct: float, effect: dict, watered_young: pd.Series) -> dict:
    price = inputs.REPLACEMENT_EUR
    contractor = [inputs.CONTRACTOR_EUR[0] * inputs.ROUNDS[0], inputs.CONTRACTOR_EUR[1] * inputs.ROUNDS[1]]
    worth = lambda points: round(points / 100 * price, 1)
    return {
        "replacement_eur": price, "contractor_eur_per_tree_and_year": contractor,
        "removal_rate_pct": round(removal_pct, 2),
        "worth_per_tree_and_year_eur": {
            "survival_estimate": worth(effect["estimate"]), "upper_end_of_its_interval": worth(effect["best_case"]),
            "if_watering_prevented_every_removal": worth(removal_pct),
            "the_same_at_published_loss_rates": [worth(100 * m) for m in ANNUAL_STREET_TREE_MORTALITY]},
        "points_fewer_removals_to_repay_a_contractor": [round(100 * c / price, 2) for c in contractor],
        "replacement_price_at_which_a_contractor_repays_eur": {
            k: [round(100 * c / effect[k], -2) for c in contractor] for k in ("estimate", "best_case")},
        "young_street_trees_logged_per_season": {"mean": round(float(watered_young.mean())), "max": int(watered_young.max())},
        "avoided_replacements_at_todays_reach_eur_a_year": {
            k: round(float(watered_young.mean()) * effect[k] / 100 * price, -2) for k in ("estimate", "best_case")},
        "by_yearly_cost": {str(c): {
            "avoided_losses_needed": round(c / price, 1),
            "trees_to_support_at_upper_end": round(100 * c / price / effect["best_case"]),
            "trees_to_support_at_estimate": round(100 * c / price / effect["estimate"])} for c in YEARLY_COSTS},
    }


def effects(analysis: dict) -> dict:
    """Points fewer removals a year: estimate and both ends of the bootstrap interval."""
    best, worst = analysis["ci95_pp_cluster_bootstrap"]
    return {"estimate": -analysis["risk_difference_pp"], "best_case": -best, "worst_case": -worst}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    args = parser.parse_args()
    benchmarks = json.loads(inputs.BENCHMARKS.read_text())
    survival = json.loads(inputs.SURVIVAL.read_text())["analyses"]
    need = tuple(benchmarks["water_budget"]["guidance_season_need_per_young_tree_l"])
    litres, peak = litres_by_tree_group(args.inventory)
    young = inputs.add_inputs(inputs.street_trees_aged(args.inventory, 0, 15))
    gap = inputs.street_trees_aged(args.inventory, *TO_AGES)
    result = {
        "note": "Scenario arithmetic from recorded results. Not a forecast.",
        "litres_by_season": {int(y): {k: round(float(v)) for k, v in row.items()} for y, row in litres.iterrows()},
        "busiest_day": peak,
        "scale_up": scale_up(litres, peak, need, benchmarks["inventory"]["street_age_le15_2025"]),
        "pumps": {"working": PUMPS_WORKING, "not_working": PUMPS_NOT_WORKING, "litres_per_hour": PUMP_L_PER_HOUR,
                  "source": "Drucksache 19/26121, answer of 4 June 2026", **pump_supply(int(young["near_pump"].sum()))},
        "retargeting": retargeting(litres, len(gap), need, effects(survival["s2_500_l_or_more_in_a_season"])),
        "break_even": break_even(100 * one_year.baseline_risks()["young"], effects(survival["primary_any_log_2020_2024_age_0_15"]),
                                 litres["0-15, trees"]),
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (inputs.BENCHMARKS, inputs.SURVIVAL, inputs.PUMPS, one_year.RAW_LOGS)}
        | {"inventory": sha256(args.inventory)},
    }
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
