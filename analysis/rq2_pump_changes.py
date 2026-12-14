"""RQ2: does logged watering change after a street pump is repaired or fails?

Exploratory. Uses the dates on which OpenStreetMap users recorded the change. The planned main
version needs official repair dates (docs/analysis_plan.md); this one shows what the open data can say.

Exposure     A tree has access while a working pump stands within 200 m (straight line). Only trees
             whose access changes count as affected: near the changed pump, with no other working pump.
Comparison   Repairs: trees near a pump that stays out of order, with no working pump, on the same dates.
             Failures: trees near a pump that keeps working, on the same dates.
Outcome      Waterings (tree-days with a log) of street trees, April-September 2020-2025. Also trees
             watered at least once in the window.
Estimate     Rate with a working pump divided by the rate without one. Each change compares its trees
             after and before, divided by the same ratio among the comparison trees. A failure enters
             upside down. Changes are pooled by maximum likelihood given each change's total count.
Short run    Up to 8 weeks before and after, inside one season, at least 2 weeks on each side.
Next season  The last full season before the change against the first full season after it.
Detectable   From changes assigned at random to pumps whose status stayed the same, on the true dates.
             This step reads no watering near a pump that changed.
Checks       Trees near the changed pump that keep another working pump; the same pumps 8 weeks too
             early; trees within 100 m; changes backed by a same-day check; comparison in the same district.
Size         1.25, the edge of the "about equal" band used for reach.
Intervals    Bootstrap over changed pumps.

    PYTHONPATH=src:. python -m analysis.rq2_pump_changes --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio
from scipy.spatial import cKDTree

from analysis import rq3_one_year_survival as one_year
from analysis.build_feedback_benchmarks import INVENTORY_2025, ROOT, Z_80, sha256

OUT = ROOT / "output/rq2_pump_changes/result.json"
REGISTER = ROOT / "data/processed/rq2_pumps/pump_register_osm.csv"
CHANGES = ROOT / "data/processed/rq2_pumps/pump_status_changes_osm.csv"
RADIUS_M = 200.0
WEEKS = 8
MIN_DAYS = 14
SEASONS = range(2020, 2026)
FIRST_DAY = pd.Timestamp("2020-05-18")
OUT_OF_ORDER = ("broken", "locked", "pump_absent", "disused", "removed")
REPS = 2000
SEED = 42
DAY = pd.Timedelta(days=1)


# ---------------------------------------------------------------- data

def season(year: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    return max(pd.Timestamp(year, 4, 1), FIRST_DAY), pd.Timestamp(year, 9, 30)


def street_trees(inventory: Path) -> pd.DataFrame:
    """Positions of street trees in the 2025 or the 2026 inventory, so removed trees stay in."""
    new = pyogrio.read_dataframe(inventory, layer="Berlin_trees", columns=["id", "pitid"])
    new = new[new["id"].str.startswith("strassenbaeume.") & new["pitid"].notna()]
    new = pd.DataFrame({"pitid": new["pitid"], "x": new.geometry.x, "y": new.geometry.y})
    old = pd.read_csv(INVENTORY_2025, usecols=["tree_id", "x_25833", "y_25833"], dtype={"tree_id": str})
    old = old[old["tree_id"].str.startswith("strassenbaeume.")]
    old = pd.DataFrame({"pitid": one_year.pitid(old["tree_id"]), "x": old["x_25833"], "y": old["y_25833"]})
    return pd.concat([new, old]).drop_duplicates("pitid").reset_index(drop=True)


def tree_days() -> pd.DataFrame:
    logs = one_year.load_raw_logs()
    logs = logs[logs["calendar_month"].between(*one_year.SEASON_MONTHS)]
    days = logs[["tree_id", "date"]].drop_duplicates()
    return days.assign(date=pd.to_datetime(days["date"]))


class Pumps:
    """Status of every pump over time, from the OpenStreetMap register and its dated changes."""

    def __init__(self, register: pd.DataFrame, changes: pd.DataFrame):
        self.ids = register["osm_id"].to_numpy()
        self.xy = register[["x_25833", "y_25833"]].to_numpy()
        self.district = register["district"].to_numpy()
        rows, start, end, state = [], [], [], []
        by_pump = dict(tuple(changes.sort_values("change_time_utc", kind="stable").groupby("osm_id")))
        for i, pump in enumerate(register.itertuples()):
            own = by_pump.get(pump.osm_id)
            mapped = pd.Timestamp(pump.first_mapped_utc).tz_localize(None).normalize()
            dates = [mapped] + ([] if own is None else list(pd.to_datetime(own["edit_date"])))
            states = [pump.status_at_snapshot_end if own is None else own["from_status"].iloc[0]] + ([] if own is None else list(own["to_status"]))
            for a, b, s in zip(dates, dates[1:] + [pd.Timestamp("2100-01-01")], states):
                rows.append(i); start.append(a); end.append(b - DAY); state.append(s)
        self.pump, self.start, self.end = np.array(rows), np.array(start, "datetime64[ns]"), np.array(end, "datetime64[ns]")
        state = np.array(state)
        self.works, self.out = state == "working", np.isin(state, OUT_OF_ORDER)

    def ever_works(self, a: pd.Timestamp, b: pd.Timestamp) -> np.ndarray:
        hit = self.works & (self.start <= np.datetime64(b)) & (self.end >= np.datetime64(a))
        return np.bincount(self.pump[hit], minlength=len(self.ids)) > 0

    def throughout(self, flag: np.ndarray, a: pd.Timestamp, b: pd.Timestamp) -> np.ndarray:
        """Pumps whose every segment between a and b has the flag, with the period fully covered."""
        overlap = (self.start <= np.datetime64(b)) & (self.end >= np.datetime64(a)) & (self.end >= self.start)
        bad = np.bincount(self.pump[overlap & ~flag], minlength=len(self.ids)) > 0
        begun = np.bincount(self.pump[overlap & (self.start <= np.datetime64(a))], minlength=len(self.ids)) > 0
        return begun & ~bad


def near_pairs(trees: pd.DataFrame, pumps: Pumps, radius: float) -> tuple[np.ndarray, np.ndarray]:
    found = cKDTree(trees[["x", "y"]].to_numpy()).query_ball_point(pumps.xy, radius)
    return np.concatenate([np.array(f, int) for f in found]), np.repeat(np.arange(len(found)), [len(f) for f in found])


def changes_table(changes: pd.DataFrame, pumps: Pumps) -> pd.DataFrame:
    out = changes[changes["change_type"].isin(["repair", "failure"]) & ~changes["reverted_within_14d"]].copy()
    out["date"] = pd.to_datetime(out["edit_date"])
    out["pump"] = pd.Index(pumps.ids).get_indexer(out["osm_id"])
    out["repair"] = out["change_type"].eq("repair")
    return out[["pump", "date", "repair", "check_date_backed_day"]].sort_values(["date", "pump"]).reset_index(drop=True)


# ---------------------------------------------------------------- periods

def short_run(date: pd.Timestamp, shift_weeks: int = 0) -> tuple | None:
    """Before and after, up to 8 weeks each, cut at the season. A shift moves the date earlier."""
    if date.year not in SEASONS:
        return None
    first, last = season(date.year)
    if not first <= date <= last:
        return None
    end = date - DAY if shift_weeks else last
    date = date - pd.Timedelta(weeks=shift_weeks)
    before = max(first, date - pd.Timedelta(weeks=WEEKS)), date - DAY
    after = date, min(end, date + pd.Timedelta(weeks=WEEKS) - DAY)
    if min((before[1] - before[0]).days, (after[1] - after[0]).days) + 1 < MIN_DAYS:
        return None
    return before, after


def next_season(date: pd.Timestamp) -> tuple | None:
    before = date.year if date > pd.Timestamp(date.year, 9, 30) else date.year - 1
    after = date.year if date < pd.Timestamp(date.year, 4, 1) else date.year + 1
    if before not in SEASONS or after not in SEASONS:
        return None
    return season(before), season(after)


# ---------------------------------------------------------------- counts per change

class Study:
    def __init__(self, trees: pd.DataFrame, days: pd.DataFrame, pumps: Pumps, radius: float = RADIUS_M):
        self.n, self.pumps = len(trees), pumps
        self.tree, self.pair_pump = near_pairs(trees, pumps, radius)
        index = pd.Index(trees["pitid"]).get_indexer(days["tree_id"])
        self.log_tree, self.log_date = index[index >= 0], days["date"].to_numpy()[index >= 0]

    def counts(self, period: tuple, distinct: bool) -> np.ndarray:
        rows = (self.log_date >= np.datetime64(period[0])) & (self.log_date <= np.datetime64(period[1]))
        out = np.bincount(self.log_tree[rows], minlength=self.n).astype(float)
        return (out > 0).astype(float) if distinct else out

    def has(self, pump_flag: np.ndarray) -> np.ndarray:
        """Trees with at least one flagged pump nearby."""
        return np.bincount(self.tree[pump_flag[self.pair_pump]], minlength=self.n) > 0

    def change(self, pump: int, repair: bool, before: tuple, after: tuple, distinct: bool = False, same_district: bool = False,
               keeps_access: bool = False, pseudo: bool = False) -> dict | None:
        """Counts before and after, for affected and comparison trees (and, if asked, for every unchanged pump)."""
        a, b = before[0], after[1]
        works_any = self.pumps.ever_works(a, b)
        steady = self.pumps.throughout(self.pumps.out if repair else self.pumps.works, a, b)
        steady[pump] = False
        changed = np.zeros(len(works_any), bool)
        changed[pump] = True
        others = works_any & ~changed
        near = self.has(changed)
        other_access = self.has(others)
        affected = near & (self.has(self.pumps.throughout(self.pumps.works, a, b) & ~changed) if keeps_access else ~other_access)
        switched = works_any & ~self.pumps.throughout(self.pumps.works, a, b)  # worked for part of the time only
        comparison = self.has(steady) & ~near & ~(other_access if repair else self.has(switched))
        pre, post = self.counts(before, distinct), self.counts(after, distinct)
        if same_district:
            comparison &= self.has(self.pumps.district == self.pumps.district[pump])
        c0, c1 = pre[comparison].sum(), post[comparison].sum()
        if affected.sum() == 0 or c0 == 0 or c1 == 0:
            return None
        out = {"pump": pump, "repair": repair, "trees": int(affected.sum()), "pre": pre[affected].sum(), "post": post[affected].sum(),
               "trend": c1 / c0, "comparison_trees": int(comparison.sum())}
        if pseudo:
            keep = comparison[self.tree] & steady[self.pair_pump]
            size = np.bincount(self.pair_pump[keep], minlength=len(steady))
            out["pseudo"] = np.column_stack([np.bincount(self.pair_pump[keep], weights=w[self.tree[keep]], minlength=len(steady)) for w in (pre, post)])[size > 0]
        return out


def collect(study: Study, changes: pd.DataFrame, periods, **kwargs) -> list[dict]:
    out = []
    for row in changes.itertuples():
        window = periods(row.date)
        if window is None:
            continue
        # The pump itself must hold one status before and the other one after.
        was, then = (study.pumps.out, study.pumps.works) if row.repair else (study.pumps.works, study.pumps.out)
        if not kwargs.get("false_date"):
            if not (study.pumps.throughout(was, *window[0])[row.pump] and study.pumps.throughout(then, *window[1])[row.pump]):
                continue
        result = study.change(row.pump, row.repair, *window, **{k: v for k, v in kwargs.items() if k != "false_date"})
        if result:
            out.append(result)
    return out


# ---------------------------------------------------------------- estimate

def pooled(pre: np.ndarray, post: np.ndarray, trend: np.ndarray, sign: np.ndarray) -> np.ndarray:
    """Log ratio that solves the binomial score, given each change's total. Last axis: changes."""
    total = pre + post
    low, high = np.full(pre.shape[:-1], -8.0), np.full(pre.shape[:-1], 8.0)
    for _ in range(50):
        mid = (low + high) / 2
        odds = trend * np.exp(sign * mid[..., None])
        score = (sign * (post - total * odds / (1 + odds))).sum(axis=-1)
        low, high = np.where(score > 0, mid, low), np.where(score > 0, high, mid)
    return (low + high) / 2


def arrays(rows: list[dict]) -> tuple:
    pre, post, trend = (np.array([r[k] for r in rows], float) for k in ("pre", "post", "trend"))
    return pre, post, trend, np.where([r["repair"] for r in rows], 1.0, -1.0)


def estimate(rows: list[dict], reps: int = REPS) -> dict:
    if not rows or sum(r["pre"] + r["post"] for r in rows) == 0:
        return {"changes": len(rows), "waterings": 0}
    pre, post, trend, sign = arrays(rows)
    value = float(pooled(pre, post, trend, sign))
    groups = pd.factorize(np.array([r["pump"] for r in rows]))[0]
    k = groups.max() + 1
    draws = np.random.default_rng(SEED).multinomial(k, np.full(k, 1 / k), size=reps)[:, groups]
    sample = pooled(pre * draws, post * draws, trend, sign)
    sample = sample[(np.abs(sample) < 7.9)]
    low, high = np.quantile(sample, [0.025, 0.975])
    return {"changes": len(rows), "pumps": int(k), "trees": int(sum(r["trees"] for r in rows)),
            "before_after": [int(pre.sum()), int(post.sum())], "changes_with_any_log": int(((pre + post) > 0).sum()),
            "largest_change_share_pct": round(100 * float((pre + post).max() / (pre + post).sum())),
            "expected_after_without_effect": round(float((pre * trend).sum()), 1),
            "ratio_with_against_without_pump": round(float(np.exp(value)), 2), "ci95": [round(float(np.exp(v)), 2) for v in (low, high)],
            "standard_error_log": round(float(sample.std(ddof=1)), 3)}


def detectable(rows: list[dict], reps: int = REPS) -> dict:
    """Spread of the estimate when each change is given to a random pump whose status stayed the same."""
    rng = np.random.default_rng(SEED)
    _, _, trend, sign = arrays(rows)
    draws = np.stack([r["pseudo"][rng.integers(len(r["pseudo"]), size=reps)] for r in rows], axis=1)
    sample = pooled(draws[..., 0], draws[..., 1], trend, sign)
    sample = sample[np.abs(sample) < 7.9]
    spread = float(sample.std(ddof=1))
    return {"changes": len(rows), "draws_used": len(sample), "waterings_expected": round(float(draws.sum(axis=(1, 2)).mean())),
            "centre_ratio": round(float(np.exp(np.median(sample))), 2), "spread_log": round(spread, 3),
            "smallest_detectable_ratio": round(float(np.exp(Z_80 * spread)), 2),
            "middle_95_pct": [round(float(np.exp(q)), 2) for q in np.quantile(sample, [0.025, 0.975])]}


def profile(study: Study, changes: pd.DataFrame) -> list[dict]:
    """Four-week steps around the change, each against the four weeks just before it."""
    out = []
    for step in (-3, -2, 0, 1, 2):
        def window(date: pd.Timestamp, step: int = step) -> tuple | None:
            first, last = season(date.year) if date.year in SEASONS else (None, None)
            if first is None:
                return None
            reference = date - pd.Timedelta(weeks=4), date - DAY
            other = date + pd.Timedelta(weeks=4 * step), date + pd.Timedelta(weeks=4 * step + 4) - DAY
            inside = reference[0] >= first and other[0] >= first and max(reference[1], other[1]) <= last
            return (reference, other) if inside else None
        rows = []
        for row in changes.itertuples():
            periods = window(row.date)
            if periods is None:
                continue
            early, late = sorted(periods)
            result = study.change(row.pump, row.repair, early, late)
            if result:
                if periods[0] != early:  # the reference comes second: turn the comparison round
                    result.update(pre=result["post"], post=result["pre"], trend=1 / result["trend"])
                rows.append(result)
        out.append({"weeks_from_change": [4 * step, 4 * step + 4], **estimate(rows)})
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    parser.add_argument("--design-only", action="store_true")
    args = parser.parse_args()
    register, raw = pd.read_csv(REGISTER, low_memory=False), pd.read_csv(CHANGES, low_memory=False)
    pumps = Pumps(register, raw)
    changes = changes_table(raw, pumps)
    trees, days = street_trees(args.inventory), tree_days()
    study = Study(trees, days, pumps)
    plan = {"short_run": detectable(collect(study, changes, short_run, pseudo=True)),
            "next_season": detectable(collect(study, changes, next_season, pseudo=True))}
    print(json.dumps(plan, indent=1))
    if args.design_only:
        return
    main_rows, season_rows = collect(study, changes, short_run), collect(study, changes, next_season)
    early = lambda date: short_run(date, WEEKS)
    backed = changes[changes["check_date_backed_day"].eq(True)]
    close = Study(trees, days, pumps, 100.0)
    result = {
        "note": "Exploratory. Dates are those on which OpenStreetMap users recorded the change, not official repair dates.",
        "size_of_interest_ratio": 1.25, "radius_m": RADIUS_M, "weeks": WEEKS, "detectable": plan,
        "short_run": {
            "all": estimate(main_rows), "repairs": estimate([r for r in main_rows if r["repair"]]),
            "failures": estimate([r for r in main_rows if not r["repair"]]),
            "trees_watered_instead_of_waterings": estimate(collect(study, changes, short_run, distinct=True)),
        },
        "next_season": {
            "all": estimate(season_rows), "repairs": estimate([r for r in season_rows if r["repair"]]),
            "failures": estimate([r for r in season_rows if not r["repair"]]),
            "trees_watered_instead_of_waterings": estimate(collect(study, changes, next_season, distinct=True)),
        },
        "checks_short_run": {
            "another_working_pump_stays": estimate(collect(study, changes, short_run, keeps_access=True)),
            "same_pumps_8_weeks_too_early": estimate(collect(study, changes, early, false_date=True)),
            "within_100_m": estimate(collect(close, changes, short_run)),
            "backed_by_same_day_check": estimate(collect(study, backed, short_run)),
            "comparison_in_same_district": estimate(collect(study, changes, short_run, same_district=True)),
        },
        "checks_next_season": {
            "another_working_pump_stays": estimate(collect(study, changes, next_season, keeps_access=True)),
            "within_100_m": estimate(collect(close, changes, next_season)),
            "comparison_in_same_district": estimate(collect(study, changes, next_season, same_district=True)),
        },
        "profile_four_week_steps": profile(study, changes),
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (REGISTER, CHANGES, INVENTORY_2025)}
        | {"raw_logs": sha256(one_year.RAW_LOGS), "inventory": sha256(args.inventory)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
