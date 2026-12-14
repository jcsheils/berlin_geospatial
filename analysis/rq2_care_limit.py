"""RQ2: do volunteers step in when a district stops watering its young street trees?

Exploratory. Until this run nobody had tabulated watering by tree age near the limits; citywide
shares for the broad bands 4-10 and 11-20 years were known (9 November 2026).

Population   Street trees of the 2026 inventory with a planting year, one row per tree and season
             2020-2025. Age is the season year minus the planting year.
Outcome      Any log in April-September. Also: at least three log days; litres per 100 trees.
Main         Change in the watered share from ages 9-10 to ages 11-12 in districts that stop at
             10 years, minus the same change in districts that go on to 12 years.
               stop at 10: Neukoelln, Treptow-Koepenick, Lichtenberg, Reinickendorf
               go on to 12: Friedrichshain-Kreuzberg; Tempelhof-Schoeneberg from 2023, when its
               limit rose from 10 to 12. Its earlier seasons are left out, and so is Pankow
               (12 years in 2022, 11 in 2023).
All limits   Linear model over ages 3-15 in the ten districts with a stated limit: watered share on
             "past the limit", with effects for each district-season and each year of age.
Placebo      The main contrast two years earlier (ages 7-8 to 9-10), when no district stops.
After run    Three checks of the all-limits model were added once its result was seen, because the
             placebo showed a gap of the same size as the main contrast: the same model for ratios
             (Poisson), since shares fall faster in points where they start higher; limits
             reassigned at random between districts; and false limits three years too early, using
             only trees still watered by their district.
Intervals    Bootstrap over planning areas within districts. Because only a few districts supply the
             contrast, every estimate is repeated leaving out one district at a time.
Size         1 percentage point: one in 100 trees that lose municipal watering is picked up.

    PYTHONPATH=src:. python -m analysis.rq2_care_limit --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio

from analysis import care_limits
from analysis import rq3_one_year_survival as one_year
from analysis.build_feedback_benchmarks import ROOT, Z_80, sha256

OUT = ROOT / "output/rq2_care_limit/result.json"
AREAS = ROOT / "data/spatial/lor_planungsraeume_2021.gpkg"
YEARS = tuple(range(2020, 2026))
STOP_AT_10 = ("Neukölln", "Treptow-Köpenick", "Lichtenberg", "Reinickendorf")
SIZE_PP = 1.0
REPS = 2000
SEED = 42
MODEL_AGES = (3, 15)
OUTCOMES = {"any_log": "percentage points", "three_days": "percentage points", "litres": "litres per 100 trees"}


# ---------------------------------------------------------------- data

def street_trees(inventory: Path) -> pd.DataFrame:
    """Street trees with planting year, district and planning area. Checks the frozen snapshot."""
    expected = json.loads((ROOT / "data/raw/tree_inventory/snapshot.json").read_text())["uncompressed_sha256"]
    if sha256(inventory) != expected:
        raise ValueError(f"{inventory} is not the frozen inventory snapshot")
    trees = pyogrio.read_dataframe(inventory, layer="Berlin_trees", columns=["pitid", "source_layer", "pflanzjahr", "bezirk"])
    trees = trees[trees["source_layer"].str.contains("strassenbaeume") & trees["pitid"].notna()]
    trees = trees.drop_duplicates("pitid").set_crs(25833, allow_override=True)
    trees["planted"] = pd.to_numeric(trees["pflanzjahr"], errors="coerce")
    trees = trees[trees["planted"].notna()]
    areas = gpd.read_file(AREAS).to_crs(25833)
    areas.columns = [c.lower() if c != "geometry" else c for c in areas.columns]
    trees = gpd.sjoin(trees, areas[["plr_id", "geometry"]], how="left", predicate="within").drop_duplicates("pitid")
    return pd.DataFrame(trees[["pitid", "planted", "bezirk", "plr_id"]]).rename(columns={"bezirk": "district"})


def season_care() -> pd.DataFrame:
    """Log days and litres per tree and April-September season, from the raw export."""
    logs = one_year.load_raw_logs()
    logs = logs[logs["calendar_month"].between(*one_year.SEASON_MONTHS)]
    return logs.groupby(["tree_id", "year"]).agg(days=("date", "nunique"), litres=("recorded_litres", "sum")).reset_index()


def tree_seasons(trees: pd.DataFrame, care: pd.DataFrame, ages: tuple[int, int]) -> pd.DataFrame:
    frames = [trees.assign(year=year, age=year - trees["planted"]) for year in YEARS]
    out = pd.concat(frames, ignore_index=True)
    out = out[out["age"].between(*ages)]
    out = out.merge(care, left_on=["pitid", "year"], right_on=["tree_id", "year"], how="left")
    out["any_log"] = out["days"].notna().astype(float) * 100
    out["three_days"] = (out["days"].fillna(0) >= 3).astype(float) * 100
    out["litres"] = out["litres"].fillna(0.0) * 100
    out["age"] = out["age"].astype(int)
    out["plr_id"] = out["plr_id"].fillna("none")
    limits = {(d, y): care_limits.in_season(d, y) for d in out["district"].unique() for y in YEARS}
    out["limit"] = [limits[key] for key in zip(out["district"], out["year"])]
    return out


# ---------------------------------------------------------------- contrast

def group(frame: pd.DataFrame) -> np.ndarray:
    """1 where municipal watering stops at 10 years, 0 where it goes on to 12, missing elsewhere."""
    stops = frame["district"].isin(STOP_AT_10)
    goes_on = frame["district"].eq("Friedrichshain-Kreuzberg") | (
        frame["district"].eq("Tempelhof-Schöneberg") & frame["limit"].eq(12))
    return np.select([stops, goes_on], [1.0, 0.0], np.nan)


def cells(frame: pd.DataFrame, younger: tuple, older: tuple, outcome: str) -> pd.DataFrame:
    """Trees and outcome total per planning area in the four cells of the contrast."""
    side = np.select([frame["age"].isin(younger), frame["age"].isin(older)], [0.0, 1.0], np.nan)
    data = pd.DataFrame({"district": frame["district"], "area": frame["district"] + "|" + frame["plr_id"], "stops": group(frame),
                         "older": side, "y": frame[outcome]}).dropna()
    return data.groupby(["district", "area", "stops", "older"])["y"].agg(["size", "sum"]).reset_index()


def difference(size: np.ndarray, total: np.ndarray) -> np.ndarray:
    """Contrast from arrays whose last axis holds (go on, young), (go on, old), (stop, young), (stop, old)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = total / size
    return (mean[..., 3] - mean[..., 2]) - (mean[..., 1] - mean[..., 0])


def area_arrays(table: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    areas = pd.Index(table["area"].unique())
    size, total = np.zeros((len(areas), 4)), np.zeros((len(areas), 4))
    at = areas.get_indexer(table["area"]), (2 * table["stops"] + table["older"]).astype(int)
    np.add.at(size, at, table["size"])
    np.add.at(total, at, table["sum"])
    district = table.drop_duplicates("area").set_index("area")["district"].reindex(areas).to_numpy()
    return size, total, district


def area_draws(district: np.ndarray, reps: int, rng: np.random.Generator) -> np.ndarray:
    """How often each planning area is drawn, resampling areas within their district."""
    draws = np.zeros((reps, len(district)))
    for name in pd.unique(district):
        rows = np.flatnonzero(district == name)
        draws[:, rows] = rng.multinomial(len(rows), np.full(len(rows), 1 / len(rows)), size=reps)
    return draws


def summary(estimate: float, draws: np.ndarray) -> dict:
    draws = draws[np.isfinite(draws)]
    return {"estimate": round(float(estimate), 2), "ci95": [round(float(q), 2) for q in np.quantile(draws, [0.025, 0.975])],
            "standard_error": round(float(draws.std(ddof=1)), 3)}


def contrast(frame: pd.DataFrame, younger: tuple, older: tuple, outcome: str = "any_log", reps: int = REPS) -> dict:
    size, total, district = area_arrays(cells(frame, younger, older, outcome))
    estimate = difference(size.sum(axis=0), total.sum(axis=0))
    draws = area_draws(district, reps, np.random.default_rng(SEED))
    mean = total.sum(axis=0) / size.sum(axis=0)
    without = {name: round(float(difference(size[district != name].sum(axis=0), total[district != name].sum(axis=0))), 2)
               for name in sorted(set(district)) }
    return {
        "unit": OUTCOMES.get(outcome, "percentage points"),
        "stop_at_10": {"younger": round(float(mean[2]), 2), "older": round(float(mean[3]), 2)},
        "go_on_to_12": {"younger": round(float(mean[0]), 2), "older": round(float(mean[1]), 2)},
        "tree_seasons": [int(v) for v in size.sum(axis=0)], "planning_areas": len(size),
        **summary(estimate, difference(draws @ size, draws @ total)),
        "leaving_out_one_district": without,
    }


# ---------------------------------------------------------------- all stated limits

def linear_effect(x: np.ndarray, n: np.ndarray, y: np.ndarray) -> float:
    """Effect of the first column on the mean, in the units of the outcome."""
    return float(np.linalg.lstsq(x.T @ (x * n[:, None]), x.T @ y, rcond=None)[0][0])


def ratio_effect(x: np.ndarray, n: np.ndarray, y: np.ndarray, rounds: int = 60) -> float:
    """Rate ratio of the first column from a Poisson model for totals y over n trees."""
    used = n > 0
    x, n, y = x[used], n[used], y[used]
    x = x[:, np.abs(x).sum(axis=0) > 0]
    beta = np.linalg.lstsq(x, np.log((y + 0.5) / (n + 1)), rcond=None)[0]
    for _ in range(rounds):
        mean = n * np.exp(np.clip(x @ beta, -25, 25))
        step = np.linalg.lstsq(x.T @ (x * mean[:, None]), x.T @ (y - mean), rcond=None)[0]
        step = np.clip(step, -2, 2)
        beta = beta + step
        if np.abs(step[0]) < 1e-8:
            break
    return float(np.exp(beta[0]))


def effects(keys: pd.DataFrame) -> np.ndarray:
    return np.column_stack([pd.get_dummies(keys["district"] + keys["year"].astype(str)).to_numpy(float),
                            pd.get_dummies(keys["age"]).to_numpy(float)[:, 1:]])


def after_run_checks(frame: pd.DataFrame, reps: int = REPS) -> dict:
    """Added after the first run, to test the all-limits result."""
    data = frame[frame["limit"].notna() & frame["age"].between(*MODEL_AGES)]
    table = data.groupby(["district", "year", "age", "limit"])["any_log"].agg(["size", "sum"]).reset_index()
    n, y, fixed = table["size"].to_numpy(float), table["sum"].to_numpy(float), effects(table)

    def both(limit: np.ndarray) -> tuple[float, float]:
        x = np.column_stack([(table["age"].to_numpy() > limit).astype(float), fixed])
        return linear_effect(x, n, y), ratio_effect(x, n, y / 100)

    real = both(table["limit"].to_numpy(float))
    rng, names = np.random.default_rng(SEED), sorted(care_limits.CURRENT)
    shuffled = []
    for _ in range(reps):
        swap = dict(zip(names, rng.permutation(names)))
        shuffled.append(both(np.array([care_limits.in_season(swap[d], t) for d, t in zip(table["district"], table["year"])], float)))
    shuffled = np.array(shuffled)
    p_linear = float((np.abs(shuffled[:, 0]) >= abs(real[0]) - 1e-12).mean())
    p_ratio = float((np.abs(np.log(shuffled[:, 1])) >= abs(np.log(real[1])) - 1e-12).mean())
    still = table["age"] <= table["limit"]
    x = np.column_stack([(table["age"] > table["limit"] - 3).astype(float), fixed])[still]
    x = x[:, np.abs(x).sum(axis=0) > 0]
    return {
        "note": "Added after the first run.",
        "linear": {"estimate_pp": round(real[0], 2), "share_of_random_reassignments_at_least_as_large": round(p_linear, 3)},
        "ratio": {**model(frame, "any_log", reps, as_ratio=True),
                  "share_of_random_reassignments_at_least_as_large": round(p_ratio, 3)},
        "false_limit_three_years_early": {"linear_pp": round(linear_effect(x, n[still], y[still]), 2),
                                          "ratio": round(ratio_effect(x, n[still], y[still] / 100), 2)},
        "reassignments": reps,
    }


def model(frame: pd.DataFrame, outcome: str = "any_log", reps: int = REPS, as_ratio: bool = False) -> dict:
    data = frame[frame["limit"].notna() & frame["age"].between(*MODEL_AGES)]
    data = data.assign(past=(data["age"] > data["limit"]).astype(float), area=data["district"] + "|" + data["plr_id"])
    cell = data.groupby(["district", "year", "age", "past"]).ngroup()
    keys = data.assign(cell=cell).drop_duplicates("cell").sort_values("cell")
    x = np.column_stack([keys["past"], effects(keys)])
    areas = pd.Index(data["area"].unique())
    size, total = np.zeros((len(areas), len(keys))), np.zeros((len(areas), len(keys)))
    at = areas.get_indexer(data["area"]), cell.to_numpy()
    np.add.at(size, at, 1.0)
    np.add.at(total, at, data[outcome].to_numpy())
    district = data.drop_duplicates("area").set_index("area")["district"].reindex(areas).to_numpy()

    def fit(weight: np.ndarray) -> float:
        n, y = weight @ size, weight @ total
        return ratio_effect(x, n, y / 100) if as_ratio else linear_effect(x, n, y)

    draws = area_draws(district, reps, np.random.default_rng(SEED))
    return {
        "unit": "ratio of watered shares" if as_ratio else OUTCOMES[outcome], "tree_seasons": len(data), "districts": len(set(district)), "ages": list(MODEL_AGES),
        **summary(fit(np.ones(len(areas))), np.array([fit(w) for w in draws])),
        "leaving_out_one_district": {name: round(fit((district != name).astype(float)), 2) for name in sorted(set(district))},
    }


# ---------------------------------------------------------------- description and size

def around_the_limit(frame: pd.DataFrame) -> list[dict]:
    """Watered share by years since the limit, all districts with a stated limit."""
    data = frame[frame["limit"].notna()]
    data = data.assign(since=(data["age"] - data["limit"]).astype(int))
    table = data[data["since"].between(-4, 5)].groupby("since").agg(
        trees=("any_log", "size"), watered=("any_log", "mean"), three_days=("three_days", "mean"), litres=("litres", "mean"))
    return [{"years_past_limit": int(i), "tree_seasons": int(r.trees), "watered_pct": round(r.watered, 2),
             "three_days_pct": round(r.three_days, 2), "litres_per_100_trees": round(r.litres)} for i, r in table.iterrows()]


def design(frame: pd.DataFrame) -> dict:
    """Detectable effect from cell sizes, the pooled share and its clustering by area. No split by age."""
    data = cells(frame, (9, 10), (11, 12), "any_log")
    size, _, _ = area_arrays(data)
    inside = frame[np.isfinite(group(frame)) & frame["age"].between(9, 12)]
    share = inside["any_log"].mean() / 100
    by_area = inside.groupby(inside["district"] + inside["plr_id"])["any_log"].agg(["size", "mean"])
    spread = (by_area["size"] * (by_area["mean"] / 100 - share) ** 2).sum() / (len(by_area) - 1)
    per_area = (by_area["size"].sum() - (by_area["size"] ** 2).sum() / by_area["size"].sum()) / (len(by_area) - 1)
    within = share * (1 - share)
    icc = max(0.0, (spread - within) / (spread + (per_area - 1) * within))
    inverse = (1 / size.sum(axis=0)).sum()
    return {"tree_seasons": [int(v) for v in size.sum(axis=0)], "pooled_watered_share_pct": round(100 * share, 2),
            "icc_planning_area": round(float(icc), 3),
            "mde_pp_by_design_effect": {str(d): round(100 * Z_80 * math.sqrt(d * within * inverse), 2) for d in (1, 2)},
            "note": "Both ages share an area, so part of the clustering cancels; the standard error of the estimate is the better guide."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    parser.add_argument("--design-only", action="store_true")
    args = parser.parse_args()
    trees = street_trees(args.inventory)
    frame = tree_seasons(trees, season_care(), (0, 20))
    plan = design(frame)
    if args.design_only:
        print(json.dumps(plan, indent=1))
        return
    result = {
        "note": "Exploratory. Logged platform care only; the inventory lacks trees removed before 2026.",
        "size_of_interest_pp": SIZE_PP, "design": plan,
        "main": contrast(frame, (9, 10), (11, 12)),
        "main_other_outcomes": {k: contrast(frame, (9, 10), (11, 12), k) for k in ("three_days", "litres")},
        "placebo_two_years_earlier": contrast(frame, (7, 8), (9, 10)),
        "all_limits": {k: model(frame, k) for k in OUTCOMES},
        "all_limits_checks": after_run_checks(frame),
        "around_the_limit": around_the_limit(frame),
        "limits": {"current": care_limits.CURRENT, "earlier": care_limits.EARLIER},
        "inputs_sha256": {"raw_logs": sha256(one_year.RAW_LOGS), "areas": sha256(AREAS), "inventory": sha256(args.inventory)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
