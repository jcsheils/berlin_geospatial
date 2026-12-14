"""RQ4: compare rules for placing a fixed amount of support for volunteer watering.

Seven rules each support the same number of street trees aged 5-19. Every result is an expected
value: trees with the same score have the same chance of support, so nothing depends on a random
draw. The rules, the budget and the checks are set in docs/rq4_targeting_design.md.

Logs are read only as totals per planning area, for trees of every age. They are never tabulated
by tree age, because the RQ2 care-limit test depends on that comparison staying unseen.

    PYTHONPATH=src:. python -m analysis.rq4_targeting --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import drought_grades
from analysis import rq1_hierarchical as rq1
from analysis import rq4_targeting_inputs as inputs
from analysis.build_feedback_benchmarks import ROOT, sha256

OUT = ROOT / "output/rq4_targeting/comparison.json"
AREA_TABLE = ROOT / "output/rq4_targeting/areas.csv"
BUDGET = 2000
COST_OF_MISSING_WATER = (1, 2, 3)
RULES = ("today", "even", "need_first", "water_nearby_first", "water_missing_first", "equity_first", "combined")
MIN_TREES = 10  # smallest planning area that is ranked
TOP_SHARE = 0.10
STABLE_SHARE = 0.80
HEAT_SCORE = {"low": 0.0, "medium": 0.5, "high": 1.0}
STATUS_SCORE = {"hoch": 0.0, "mittel": 1 / 3, "niedrig": 2 / 3, "sehr niedrig": 1.0}


# ---------------------------------------------------------------- placing the support

def by_score(score: np.ndarray, budget: float, cost: np.ndarray) -> np.ndarray:
    """Chance of support when the highest score comes first and equal scores share what is left."""
    chance = np.zeros(len(score))
    left = float(budget)
    levels = np.round(score, 9)
    for level in np.unique(levels)[::-1]:
        group = levels == level
        price = cost[group].sum()
        chance[group] = min(1.0, left / price)
        left -= price
        if left <= 0:
            break
    return chance


def by_weight(weight: np.ndarray, budget: float, cost: np.ndarray) -> np.ndarray:
    """Chance of support in proportion to a weight, at most one per tree; the excess is shared out again."""
    usable = cost[weight > 0].sum()
    if budget >= usable:
        return (weight > 0).astype(float)
    low, high = 0.0, 1.0 / weight[weight > 0].min()
    for _ in range(200):
        middle = (low + high) / 2
        if (cost * np.minimum(1.0, middle * weight)).sum() < budget:
            low = middle
        else:
            high = middle
    return np.minimum(1.0, high * weight)


def place(rule: str, trees: pd.DataFrame, budget: float, cost: np.ndarray | None = None) -> np.ndarray:
    cost = np.ones(len(trees)) if cost is None else cost
    if rule == "today":
        return by_weight(trees["logs_per_young_tree"].to_numpy(float), budget, cost)
    if rule == "even":
        return by_weight(np.ones(len(trees)), budget, cost)
    return by_score(scores(trees)[rule], budget, cost)


def scores(trees: pd.DataFrame) -> dict:
    need = trees["need"].to_numpy(float)
    near = trees["near"].to_numpy(float)
    equity = trees["equity"].to_numpy(float)
    return {"need_first": need, "water_nearby_first": near, "water_missing_first": 1 - near,
            "equity_first": equity, "combined": (need + near + equity) / 3}


def with_minimum(rule: str, trees: pd.DataFrame, budget: float, share: float) -> np.ndarray:
    """Reserve a share of support for low-status areas where the rule alone gives them less."""
    chance = place(rule, trees, budget)
    low = trees["low"].to_numpy(bool)
    if chance[low].sum() >= share * budget:
        return chance
    out = np.zeros(len(trees))
    out[low] = place(rule, trees[low], share * budget)
    out[~low] = place(rule, trees[~low], (1 - share) * budget)
    return out


# ---------------------------------------------------------------- what a rule reaches

def percent(part: float, whole: float) -> float | None:
    """Two decimals, so that tables can round once."""
    return round(100 * float(part) / float(whole), 2) if whole else None


def prepare(trees: pd.DataFrame, area_logs: pd.Series, *, radius: int = inputs.RADIUS_M, pump: str = "m_to_working",
            unstated_limit: int | None = None, mitte_limit: int | None = None, need: str = "both", heat_high_only: bool = False,
            status_steps: bool = False, drought_unrated: float = 0.5) -> pd.DataFrame:
    """Inputs of the rules. The defaults are the design's main definitions."""
    out = trees.copy()
    heat = out["heat"].map(HEAT_SCORE).fillna(0.0)
    if heat_high_only:
        heat = (heat == 1).astype(float)
    limit = out["care_limit"] if unstated_limit is None else out["care_limit"].fillna(unstated_limit)
    if mitte_limit is not None:
        limit = limit.where(out["bezirk"] != "Mitte", mitte_limit)
    past = (out["age"] > limit).astype(float)
    sensitive = out["drought_grade"].map(drought_grades.SCORE).astype(float).fillna(drought_unrated)
    out["need"] = {"both": (heat + past) / 2, "heat": heat, "past_care": past, "with_drought": (heat + past + sensitive) / 3}[need]
    out["near"] = (out[pump] <= radius).astype(float)
    out["low"] = out["si_v"].isin(inputs.LOW_STATUS)
    out["equity"] = out["si_v"].map(STATUS_SCORE).fillna(0.0) if status_steps else out["low"].astype(float)
    young = out["plr_id"].map(out["plr_id"].value_counts())
    out["logs_per_young_tree"] = (out["plr_id"].map(area_logs).fillna(0.0) / young).fillna(0.0)
    return out


def reached(chance: np.ndarray, trees: pd.DataFrame) -> dict:
    """What one rule reaches, always measured with the main definitions in `trees`."""
    total = chance.sum()
    classed = trees["heat"].notna().to_numpy() & trees["si_v"].notna().to_numpy()
    high = trees["heat"].eq("high").to_numpy()
    past = (trees["age"] > trees["care_limit"]).to_numpy()
    missed = pd.Series(np.log1p(-np.minimum(chance, 1 - 1e-12))).groupby(trees["plr_id"].to_numpy()).sum()
    district = pd.Series(chance).groupby(trees["bezirk"].to_numpy()).sum().sort_values(ascending=False)
    return {
        "trees": round(float(total), 1),
        "high_heat_pct": percent(chance[high & classed].sum(), chance[classed].sum()),
        "past_municipal_care_pct": percent(chance[past].sum(), total),
        "near_working_pump_pct": percent(chance[trees["near"].to_numpy() == 1].sum(), total),
        "drought_sensitive_species_pct": percent(chance[trees["drought_grade"].ge(3).fillna(False).to_numpy(bool)].sum(), total),
        "low_status_pct": percent(chance[trees["low"].to_numpy(bool) & classed].sum(), chance[classed].sum()),
        "planning_areas_reached": round(float((1 - np.exp(missed)).sum())),
        "largest_district": district.index[0],
        "largest_district_pct": percent(district.iloc[0], total),
    }


def common(a: np.ndarray, b: np.ndarray) -> float:
    """Share of support that goes to the same units, if ties are broken alike."""
    return percent(np.minimum(a, b).sum(), min(a.sum(), b.sum()))


def overlaps(chances: dict, areas: np.ndarray) -> dict:
    totals = {rule: pd.Series(c).groupby(areas).sum().to_numpy() for rule, c in chances.items()}
    pairs = [(a, b) for i, a in enumerate(RULES) for b in RULES[i + 1:]]
    return {
        "same_trees_pct": {f"{a}|{b}": common(chances[a], chances[b]) for a, b in pairs},
        "same_planning_areas_pct": {f"{a}|{b}": common(totals[a], totals[b]) for a, b in pairs},
    }


def beaten(results: dict) -> dict:
    """Rules that another rule matches on every measure and beats on one, under each reading of water access."""
    def values(row: dict, near_is_good: bool) -> np.ndarray:
        near = row["near_working_pump_pct"]
        return np.array([row["high_heat_pct"], row["past_municipal_care_pct"], near if near_is_good else -near,
                         row["low_status_pct"], row["planning_areas_reached"], -row["largest_district_pct"]])
    out = {}
    for name, near_is_good in (("near_pump_is_good", True), ("near_pump_is_bad", False)):
        v = {rule: values(row, near_is_good) for rule, row in results.items()}
        out[name] = {b: [a for a in v if a != b and (v[a] >= v[b]).all() and (v[a] > v[b]).any()] for b in v}
        out[name] = {b: by for b, by in out[name].items() if by}
    out["set_aside"] = sorted(set(out["near_pump_is_good"]) & set(out["near_pump_is_bad"]))
    return out


AIMS = ("high_heat_pct", "past_municipal_care_pct", "near_working_pump_pct", "low_status_pct")


def mixes_matching_today(by_mix: list[dict], today: dict) -> dict:
    """Added after the first run: weight mixes at least as good as today's pattern on all four aims."""
    good = [row for row in by_mix if all(row[k] >= today[k] for k in AIMS)]
    def span(key: str) -> list:
        return [min(row[key] for row in good), max(row[key] for row in good)] if good else []
    return {
        "note": "Not in the design; added after the first run.", "mixes": len(good),
        "weights": [[row["need"], row["water_nearby"], row["equity"]] for row in good],
        "planning_areas_reached": span("planning_areas_reached"), "largest_district_pct": span("largest_district_pct"),
    }


# ---------------------------------------------------------------- weights

def mixes() -> list[tuple[float, float, float]]:
    """Weights on need, water nearby and equity in steps of 0.1."""
    return [(a / 10, b / 10, (10 - a - b) / 10) for a in range(11) for b in range(11 - a)]


def top_group(score: pd.Series) -> pd.Series:
    """Membership in the top tenth; areas tied at the edge share the places that are left."""
    return pd.Series(by_score(score.to_numpy(), round(TOP_SHARE * len(score)), np.ones(len(score))), score.index)


def weight_check(trees: pd.DataFrame, budget: float) -> tuple[dict, pd.DataFrame]:
    parts = trees[["need", "near", "equity"]].to_numpy(float)
    size = trees.groupby("plr_id").size()
    ranked = size.index[size >= MIN_TREES]
    membership, rows = [], []
    for mix in mixes():
        score = parts @ np.array(mix)
        means = pd.Series(score).groupby(trees["plr_id"].to_numpy()).mean().reindex(ranked)
        membership.append(top_group(means))
        rows.append(reached(by_score(score, budget, np.ones(len(trees))), trees))
    share = pd.concat(membership, axis=1).mean(axis=1)
    group = pd.Series("never", share.index)
    group[share > 0] = "depends on the weights"
    group[share >= STABLE_SHARE - 1e-9] = "stable"
    interior = [i for i, mix in enumerate(mixes()) if min(mix) > 0]
    measures = [k for k in rows[0] if k.endswith("_pct") or k == "planning_areas_reached"]
    spread = {k: {"all_mixes": [min(r[k] for r in rows), max(r[k] for r in rows)],
                  "every_weight_above_zero": [min(rows[i][k] for i in interior), max(rows[i][k] for i in interior)]}
              for k in measures}
    return {
        "mixes": len(rows), "areas_ranked": len(ranked), "top_group_size": round(TOP_SHARE * len(ranked)),
        "areas": {k: int((group == k).sum()) for k in ("stable", "depends on the weights", "never")},
        "areas_in_every_mix": int((share > 1 - 1e-9).sum()),
        "areas_in_at_least_half_the_mixes": int((share >= 0.5).sum()),
        "range_of_measures": spread,
        "by_mix": [{"need": m[0], "water_nearby": m[1], "equity": m[2], **r} for m, r in zip(mixes(), rows)],
    }, pd.DataFrame({"share_of_mixes_in_top_group": share.round(3), "group": group})


# ---------------------------------------------------------------- run

ALTERNATIVES = {
    "heat_high_only": ({"heat_high_only": True}, ("need_first", "combined")),
    "unstated_care_limit_10_years": ({"unstated_limit": 10}, ("need_first", "combined")),
    "unstated_care_limit_12_years": ({"unstated_limit": 12}, ("need_first", "combined")),
    "mitte_waters_to_10_years": ({"mitte_limit": 10}, ("need_first", "combined")),
    "need_is_heat_only": ({"need": "heat"}, ("need_first", "combined")),
    "need_is_past_care_only": ({"need": "past_care"}, ("need_first", "combined")),
    "need_with_drought_sensitivity": ({"need": "with_drought"}, ("need_first", "combined")),
    "the_same_ungraded_species_sensitive": ({"need": "with_drought", "drought_unrated": 1.0}, ("need_first", "combined")),
    "pump_within_100_m": ({"radius": 100}, ("water_nearby_first", "water_missing_first", "combined")),
    "pump_within_300_m": ({"radius": 300}, ("water_nearby_first", "water_missing_first", "combined")),
    "unknown_pumps_work": ({"pump": "m_to_working_or_unknown"},
                           ("water_nearby_first", "water_missing_first", "combined")),
    "status_in_four_steps": ({"status_steps": True}, ("equity_first", "combined")),
}


def area_totals(inventory: Path) -> tuple[dict, dict]:
    """Season logs on street trees of every age, summed by planning area."""
    logs, trees, _ = rq1.street_logs(inventory)
    crosswalk = pd.read_csv(rq1.CROSSWALK, dtype=str).set_index("tree_id")["plr_id"]
    located = trees.dropna(subset=["plr_id"]).drop_duplicates("pitid").set_index("pitid")["plr_id"]
    plr = logs["tree_id"].map(crosswalk).fillna(logs["tree_id"].map(located)).astype("string").str.zfill(8)
    logs = logs.assign(plr_id=plr)
    kept = logs.dropna(subset=["plr_id"])
    return {
        "logs_2020_2025": kept.groupby("plr_id").size(),
        "logs_2025": kept[kept["year"] == 2025].groupby("plr_id").size(),
        "watered_trees_2020_2025": kept.groupby("plr_id")["tree_id"].nunique(),
    }, {"street_tree_logs": len(logs), "with_planning_area": len(kept)}


def compare(raw: pd.DataFrame, totals: dict) -> tuple[dict, pd.DataFrame]:
    trees = prepare(raw, totals["logs_2020_2025"]).reset_index(drop=True)
    raw = raw.reset_index(drop=True)
    areas = trees["plr_id"].fillna("none").to_numpy()
    chances = {rule: place(rule, trees, BUDGET) for rule in RULES}
    main = {rule: reached(c, trees) for rule, c in chances.items()}
    classed = trees["heat"].notna() & trees["si_v"].notna()
    floor = float(trees.loc[classed, "low"].mean())
    near = trees["near"].to_numpy() == 1

    alternatives = {}
    for name, (options, rules) in ALTERNATIVES.items():
        changed = prepare(raw, totals["logs_2020_2025"], **options)
        alternatives[name] = {}
        for rule in rules:
            chance = place(rule, changed, BUDGET)
            alternatives[name][rule] = {"support_unchanged_pct": common(chance, chances[rule]), **reached(chance, trees)}
    for name in ("logs_2025", "watered_trees_2020_2025"):
        chance = place("today", prepare(raw, totals[name]), BUDGET)
        alternatives[name] = {"today": {"support_unchanged_pct": common(chance, chances["today"]), **reached(chance, trees)}}

    weights, stability = weight_check(trees, BUDGET)
    result = {
        "budget": BUDGET,
        "all_young_street_trees": reached(np.ones(len(trees)), trees),
        "rules": main,
        "candidates_with_the_top_score": {
            rule: int((np.round(s, 9) == np.round(s, 9).max()).sum()) for rule, s in scores(trees).items()
        },
        "overlap": overlaps(chances, areas),
        "beaten": beaten(main),
        "other_budgets": {
            str(b): {rule: reached(place(rule, trees, b), trees) for rule in RULES} for b in inputs.BUDGETS if b != BUDGET
        },
        "cost_of_missing_water": {
            str(m): {rule: reached(place(rule, trees, BUDGET, np.where(near, 1.0, float(m))), trees) for rule in RULES}
            for m in COST_OF_MISSING_WATER
        },
        "minimum_for_low_status_areas": {
            "share_reserved_pct": round(100 * floor, 1),
            "rules": {rule: reached(with_minimum(rule, trees, BUDGET, floor), trees) for rule in RULES},
        },
        "weights": weights,
        "mixes_matching_today_on_four_aims": mixes_matching_today(weights["by_mix"], main["today"]),
        "alternative_definitions": alternatives,
    }
    table = trees.groupby("plr_id").agg(
        district=("bezirk", "first"), young_street_trees=("pitid", "size"), heat=("heat", "first"),
        social_status=("si_v", "first"), near_working_pump_pct=("near", lambda s: round(100 * s.mean(), 1)),
    )
    for rule, chance in chances.items():
        table[f"supported_{rule}"] = pd.Series(chance).groupby(trees["plr_id"]).sum().round(2)
    return result, table.join(stability)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    args = parser.parse_args()
    trees = inputs.add_inputs(inputs.young_street_trees(args.inventory))
    totals, audit = area_totals(args.inventory)
    result, table = compare(trees, totals)
    logs = totals["logs_2020_2025"]
    audit["in_areas_with_young_street_trees"] = int(logs[logs.index.isin(trees["plr_id"].dropna())].sum())
    names = pd.read_csv(inputs.AREA_INDICATORS, dtype={"plr_id": str}, usecols=["plr_id", "plr_name"])
    table.insert(0, "plr_name", table.index.map(names.set_index("plr_id")["plr_name"]))
    record = {
        "note": "Exploratory. Expected values; no random draw. Logs enter only as totals per planning area.",
        "population": f"{len(trees)} street trees aged {inputs.AGES[0]}-{inputs.AGES[1]} in {inputs.REFERENCE_YEAR}",
        "logs": audit, **result,
        "inputs_sha256": {
            str(p.relative_to(ROOT)): sha256(p) for p in (inputs.PUMPS, inputs.AREAS, inputs.AREA_INDICATORS, rq1.CROSSWALK)
        } | {"inventory": sha256(args.inventory)},
    }
    OUT.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    table.to_csv(AREA_TABLE)


if __name__ == "__main__":
    main()
