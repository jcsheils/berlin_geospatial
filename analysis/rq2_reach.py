"""RQ2: does logged care reach the young street trees with the greatest need and the least water?

Exploratory: reach by density, heat and social status had been described for trees of all ages
before this run. It describes places and trees, not volunteers, and shows no causal effect of a pump.

Population   Street trees of the 2026 inventory aged 5-19 in the season, one row per tree and season
             2020-2025, in planning areas with a heat and a status class.
Measure      Reached: any log in April-September. Also: regular care (at least three log days).
Groups       heat of the planning area; municipal watering ended (districts with a stated limit);
             working pump within 200 m; social status; residents per km2 and residents per street
             tree, in fifths of planning areas.
Contrast     Ratio of seasonal reach between two groups. Between 0.80 and 1.25 counts as about equal
             (the four-fifths convention). "Equal" or "unequal" is only said when the whole 95%
             interval lies inside or outside that band; otherwise the contrast is unresolved.
Adjusted     Poisson model with all groups together, year of age, season and district.
Intervals    Bootstrap over planning areas.
Pump checks  Added after the first run, because pumps stand in denser areas and platform users may
             report pump status themselves: near and far trees of the same planning area; any
             mapped pump whatever its status; and trees whose only pump within 200 m is broken or
             locked, or of unknown status.
Also         Reach by pump distance in bands, and need against water access. Who the trees watered
             at least once in 2020-2025 are, for the trees used in RQ4 (aged 5-19 in 2026).

    PYTHONPATH=src:. python -m analysis.rq2_reach --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from analysis import care_limits
from analysis import rq2_care_limit as limit_test
from analysis import rq4_targeting_inputs as inputs
from analysis.build_feedback_benchmarks import ROOT, Z_80, sha256

OUT = ROOT / "output/rq2_reach/result.json"
AGES = (5, 19)
EQUAL = (0.80, 1.25)
REPS = 2000
SEED = 42
BANDS = (0, 100, 200, 300, 500, np.inf)
CONTRASTS = {  # name: (column, group asked about, compared with)
    "high_heat": ("heat", "high", "low"),
    "municipal_watering_ended": ("care", "ended", "goes on"),
    "no_pump_nearby": ("pump", "none within 200 m", "within 200 m"),
    "low_status": ("status", "low", "medium or high"),
    "least_dense_fifth": ("density", "1", "5"),
    "fewest_residents_per_tree": ("residents_per_tree", "1", "5"),
}


# ---------------------------------------------------------------- data

def fifths(areas: pd.Series) -> pd.Series:
    return pd.qcut(areas, 5, labels=["1", "2", "3", "4", "5"]).astype("string")


def tree_table(inventory: Path) -> pd.DataFrame:
    """All street trees aged 5-19 in at least one season or in 2026, with the groups that do not change."""
    raw = limit_test.street_trees(inventory)
    stock = raw.groupby("plr_id").size()
    oldest, youngest = 2020 - AGES[1], inputs.REFERENCE_YEAR - AGES[0]
    wide = inputs.add_inputs(inputs.street_trees_aged(inventory, inputs.REFERENCE_YEAR - youngest, inputs.REFERENCE_YEAR - oldest))
    areas = gpd.read_file(inputs.AREAS).to_crs(25833)
    areas.columns = [c.lower() if c != "geometry" else c for c in areas.columns]
    people = pd.read_csv(inputs.AREA_INDICATORS, dtype={"plr_id": str}, usecols=["plr_id", "mss_population"]).set_index("plr_id")
    table = pd.DataFrame({"km2": areas.set_index("plr_id").area / 1e6}).join(people).join(stock.rename("stock"))
    table = table[table["mss_population"].gt(0) & table["stock"].ge(50)]
    table["density"] = fifths(table["mss_population"] / table["km2"])
    table["residents_per_tree"] = fifths(table["mss_population"] / table["stock"])
    wide = wide.join(table[["density", "residents_per_tree"]], on="plr_id")
    wide["status"] = np.where(wide["si_v"].isna(), None, np.where(wide["si_v"].isin(inputs.LOW_STATUS), "low", "medium or high"))
    wide["pump"] = np.where(wide["near_pump"], "within 200 m", "none within 200 m")
    radius = inputs.RADIUS_M
    wide["any_pump"] = np.where(wide[["m_to_working_or_unknown", "m_to_not_working"]].min(axis=1) <= radius, "within 200 m", "none within 200 m")
    wide["nearest_status"] = np.select(
        [wide["near_pump"], wide["m_to_not_working"] <= radius, wide["m_to_working_or_unknown"] <= radius],
        ["working", "only broken or locked", "only unknown status"], "none")
    wide["band"] = pd.cut(wide["m_to_working"], BANDS, right=True, include_lowest=True,
                          labels=["0-100 m", "100-200 m", "200-300 m", "300-500 m", "over 500 m"]).astype("string")
    wide["planted"] = inputs.REFERENCE_YEAR - wide["age"]
    return wide[["pitid", "planted", "age", "bezirk", "plr_id", "heat", "status", "pump", "band", "any_pump", "nearest_status", "density", "residents_per_tree",
                 "care_limit"]].rename(columns={"age": "age_2026", "bezirk": "district"})


def season_rows(trees: pd.DataFrame, care: pd.DataFrame) -> pd.DataFrame:
    rows = limit_test.tree_seasons(trees, care, AGES)
    rows = rows[rows["heat"].notna() & rows["status"].notna()].copy()
    rows["care"] = np.where(rows["limit"].isna(), None, np.where(rows["age"] > rows["limit"].astype(float), "ended", "goes on"))
    return rows


# ---------------------------------------------------------------- reach by group

def shares(rows: pd.DataFrame, column: str) -> list[dict]:
    table = rows.dropna(subset=[column]).groupby(column).agg(
        size=("any_log", "size"), reached=("any_log", "mean"), regular=("three_days", "mean"), litres=("litres", "mean"))
    return [{"group": str(i), "tree_seasons": int(r["size"]), "share_of_tree_seasons_pct": round(100 * r["size"] / table["size"].sum(), 1),
             "reached_pct": round(r.reached, 2), "regular_pct": round(r.regular, 2), "litres_per_100_trees": round(r.litres)}
            for i, r in table.iterrows()]


def read(low: float, high: float) -> str:
    if low >= EQUAL[0] and high <= EQUAL[1]:
        return "about equal"
    if high < EQUAL[0]:
        return "reached less"
    if low > EQUAL[1]:
        return "reached more"
    return "unresolved"


def ratio(rows: pd.DataFrame, column: str, asked: str, compared: str, outcome: str = "any_log", reps: int = REPS) -> dict:
    data = rows[rows[column].isin([asked, compared])]
    areas = pd.Index(data["plr_id"].unique())
    size, total = np.zeros((len(areas), 2)), np.zeros((len(areas), 2))
    at = areas.get_indexer(data["plr_id"]), data[column].eq(asked).to_numpy().astype(int)
    np.add.at(size, at, 1.0)
    np.add.at(total, at, data[outcome].to_numpy())
    draws = np.random.default_rng(SEED).multinomial(len(areas), np.full(len(areas), 1 / len(areas)), size=reps)

    def value(n: np.ndarray, y: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            return (y[..., 1] / n[..., 1]) / (y[..., 0] / n[..., 0])

    sample = value(draws @ size, draws @ total)
    low, high = np.quantile(sample[np.isfinite(sample)], [0.025, 0.975])
    mean = total.sum(axis=0) / size.sum(axis=0)
    return {"asked": asked, "compared_with": compared, "reached_pct": [round(float(mean[1]), 2), round(float(mean[0]), 2)],
            "ratio": round(float(value(size.sum(axis=0), total.sum(axis=0))), 2), "ci95": [round(float(low), 2), round(float(high), 2)],
            "reading": read(low, high)}


def detectable_ratio(rows: pd.DataFrame, column: str, asked: str, compared: str) -> float:
    """Smallest detectable ratio above 1, from group sizes, the pooled share and its clustering by area."""
    share = rows["any_log"].mean() / 100
    by_area = rows.groupby("plr_id")["any_log"].agg(["size", "mean"])
    spread = (by_area["size"] * (by_area["mean"] / 100 - share) ** 2).sum() / (len(by_area) - 1)
    total = by_area["size"].sum()
    per_area = (total - (by_area["size"] ** 2).sum() / total) / (len(by_area) - 1)
    icc = max(0.0, (spread - share * (1 - share)) / (spread + (per_area - 1) * share * (1 - share)))
    variance = 0.0
    for name in (asked, compared):
        n = rows.loc[rows[column].eq(name)].groupby("plr_id").size()
        variance += share * (1 - share) * (1 + ((n ** 2).sum() / n.sum() - 1) * icc) / n.sum()
    return round(float(1 + Z_80 * np.sqrt(variance) / share), 2)


def within_areas(rows: pd.DataFrame, column: str, asked: str, compared: str, reps: int = REPS) -> dict:
    """Mantel-Haenszel ratio: trees of the two groups are compared inside the same planning area and season."""
    data = rows[rows[column].isin([asked, compared])].assign(side=lambda d: d[column].eq(asked))
    cell = data.groupby(["plr_id", "year", "side"])["any_log"].agg(["size", "sum"]).unstack("side").dropna()
    n1, n0 = cell[("size", True)], cell[("size", False)]
    parts = pd.DataFrame({"top": cell[("sum", True)] * n0 / (n0 + n1), "bottom": cell[("sum", False)] * n1 / (n0 + n1)})
    by_area = parts.groupby("plr_id").sum().to_numpy()
    draws = np.random.default_rng(SEED).multinomial(len(by_area), np.full(len(by_area), 1 / len(by_area)), size=reps) @ by_area
    low, high = np.quantile(draws[:, 0] / draws[:, 1], [0.025, 0.975])
    top, bottom = by_area.sum(axis=0)
    return {"asked": asked, "compared_with": compared, "planning_areas_with_both": len(by_area), "tree_seasons": int((n0 + n1).sum()),
            "ratio": round(float(top / bottom), 2), "ci95": [round(float(low), 2), round(float(high), 2)], "reading": read(low, high)}


def pump_checks(rows: pd.DataFrame) -> dict:
    near, far = "within 200 m", "none within 200 m"
    return {
        "note": "Added after the first run.",
        "same_planning_area": within_areas(rows, "pump", far, near),
        "any_mapped_pump": ratio(rows, "any_pump", far, near),
        "any_mapped_pump_same_planning_area": within_areas(rows, "any_pump", far, near),
        "by_status_of_pumps_within_200_m": shares(rows, "nearest_status"),
        "only_broken_against_working": ratio(rows, "nearest_status", "only broken or locked", "working"),
        "only_broken_against_working_same_planning_area": within_areas(rows, "nearest_status", "only broken or locked", "working"),
        "only_broken_against_none_same_planning_area": within_areas(rows, "nearest_status", "only broken or locked", "none"),
    }


# ---------------------------------------------------------------- all groups together

ADJUSTED_COLUMNS = ["heat", "care", "pump", "status", "density", "residents_per_tree"]
ADJUSTED_BASE = {"heat": "low", "care": "goes on", "pump": "within 200 m", "status": "medium or high", "density": "5", "residents_per_tree": "5"}


def adjusted(rows: pd.DataFrame, reps: int = REPS, columns: list[str] | None = None, base: dict | None = None) -> dict:
    """Rate ratios with every group in one model. Trees without a stated care limit keep their own level.

    `columns` and `base` add groups to the model (analysis/rq2_votes.py); the defaults are the reach model.
    """
    columns = ADJUSTED_COLUMNS if columns is None else columns
    base = ADJUSTED_BASE if base is None else base
    data = rows.dropna(subset=["density", "residents_per_tree"]).assign(care=lambda d: d["care"].fillna("not stated"))
    keys = ["plr_id", "year", "age", "care", "pump"]
    cell = data.groupby(keys + [c for c in columns if c not in keys] + ["district"])["any_log"].agg(["size", "sum"]).reset_index()
    parts, names = [], []
    for column in columns:
        for level in sorted(set(cell[column]) - {base[column]}):
            parts.append(cell[column].eq(level).to_numpy(float))
            names.append(f"{column}: {level}")
    fixed = [pd.get_dummies(cell["district"]).to_numpy(float), pd.get_dummies(cell["year"]).to_numpy(float)[:, 1:],
             pd.get_dummies(cell["age"]).to_numpy(float)[:, 1:]]
    x = np.column_stack([*parts, *fixed])
    n, y = cell["size"].to_numpy(float), cell["sum"].to_numpy(float) / 100
    areas = pd.Index(cell["plr_id"].unique())
    at = areas.get_indexer(cell["plr_id"])

    def fit(weight: np.ndarray, start: np.ndarray | None = None) -> np.ndarray:
        beta = np.zeros(x.shape[1]) if start is None else start.copy()
        if start is None:
            beta[len(parts):len(parts) + fixed[0].shape[1]] = np.log(y.sum() / n.sum())
        for _ in range(50):
            mean = n * weight * np.exp(np.clip(x @ beta, -25, 10))
            step = np.linalg.lstsq(x.T @ (x * mean[:, None]), x.T @ (y * weight - mean), rcond=None)[0]
            beta += np.clip(step, -2, 2)
            if np.abs(step[:len(parts)]).max() < 1e-6:
                break
        return beta

    beta = fit(np.ones(len(cell)))
    rng = np.random.default_rng(SEED)
    sample = np.array([fit(rng.multinomial(len(areas), np.full(len(areas), 1 / len(areas)))[at].astype(float), beta)[:len(parts)]
                       for _ in range(reps)])
    out = {}
    for i, name in enumerate(names):
        low, high = np.exp(np.quantile(sample[:, i], [0.025, 0.975]))
        out[name] = {"ratio": round(float(np.exp(beta[i])), 2), "ci95": [round(float(low), 2), round(float(high), 2)], "reading": read(low, high)}
    return {"compared_with": base, "reps": reps, "ratios": out}


# ---------------------------------------------------------------- need against water, and RQ4

def need_and_water(rows: pd.DataFrame) -> list[dict]:
    table = rows.groupby(["heat", "pump"]).agg(size=("any_log", "size"), reached=("any_log", "mean"))
    order = [(h, p) for h in ("high", "medium", "low") for p in ("within 200 m", "none within 200 m")]
    return [{"heat": h, "pump": p, "tree_seasons": int(table.loc[(h, p), "size"]), "reached_pct": round(table.loc[(h, p), "reached"], 2)}
            for h, p in order]


def watered_trees(trees: pd.DataFrame, care: pd.DataFrame) -> dict:
    """Groups of the RQ4 trees (aged 5-19 in 2026): all of them, and those watered at least once."""
    young = trees[trees["age_2026"].between(*AGES)].copy()
    seasons = care[care["year"].between(2020, 2025)].groupby("tree_id").agg(seasons=("year", "nunique"), days=("days", "max"))
    young = young.join(seasons, on="pitid")
    young["ended"] = young["age_2026"] > young["care_limit"]
    classed = young["heat"].notna() & young["status"].notna()

    def profile(group: pd.DataFrame) -> dict:
        known = group[classed.reindex(group.index)]
        return {"trees": len(group), "high_heat_pct": round(100 * known["heat"].eq("high").mean(), 1),
                "municipal_watering_ended_pct": round(100 * group["ended"].mean(), 1),
                "near_working_pump_pct": round(100 * group["pump"].eq("within 200 m").mean(), 1),
                "low_status_pct": round(100 * known["status"].eq("low").mean(), 1), "planning_areas": int(group["plr_id"].nunique())}

    return {"all": profile(young), "watered_at_least_once": profile(young[young["seasons"].notna()]),
            "watered_in_two_or_more_seasons": profile(young[young["seasons"].ge(2)]),
            "regular_in_a_season": profile(young[young["days"].ge(3)])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    parser.add_argument("--design-only", action="store_true")
    args = parser.parse_args()
    trees, care = tree_table(args.inventory), limit_test.season_care()
    rows = season_rows(trees, care)
    detectable = {name: detectable_ratio(rows, *c) for name, c in CONTRASTS.items()}
    if args.design_only:
        print(json.dumps({"tree_seasons": len(rows), "pooled_reached_pct": round(rows["any_log"].mean(), 2), "detectable_ratio": detectable}, indent=1))
        return
    result = {
        "note": "Exploratory. Logged platform care only; groups describe places, not volunteers.",
        "population": {"tree_seasons": len(rows), "trees": int(rows["pitid"].nunique()), "planning_areas": int(rows["plr_id"].nunique()),
                       "reached_pct": round(rows["any_log"].mean(), 2), "regular_pct": round(rows["three_days"].mean(), 2)},
        "equal_band": list(EQUAL), "detectable_ratio": detectable,
        "groups": {c: shares(rows, c) for c in ("heat", "care", "pump", "band", "status", "density", "residents_per_tree")},
        "contrasts": {name: ratio(rows, *c) for name, c in CONTRASTS.items()},
        "contrasts_regular_care": {name: ratio(rows, *c, outcome="three_days") for name, c in CONTRASTS.items()},
        "contrasts_2025": {name: ratio(rows[rows["year"] == 2025], *c) for name, c in CONTRASTS.items()},
        "pump_checks": pump_checks(rows),
        "adjusted": adjusted(rows),
        "need_and_water": need_and_water(rows),
        "watered_young_trees": watered_trees(trees, care),
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (inputs.PUMPS, inputs.AREAS, inputs.AREA_INDICATORS)}
        | {"raw_logs": sha256(limit_test.one_year.RAW_LOGS), "inventory": sha256(args.inventory)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
