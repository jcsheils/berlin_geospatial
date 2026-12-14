"""RQ3: were young street trees removed less often near a working pump, or while the city still waters?

Exploratory. These are the two versions of the survival question that need no watering logs, so they
also cover water that nobody logged (docs/revised_research_design_2026_11.md).

Trees        Street trees of the 2025 inventory. Removed: gone from the 2026 inventory and not re-keyed.
Pumps        Trees with a working pump within 200 m on 1 April 2025 against trees without one, in the
             same planning area and of the same planting year. Ages 0-15.
             Checks: ages 16-40, which depend less on watering; trees past municipal watering; only a
             broken pump within 200 m against a working one; matching on genus group as well.
Care limit   Change in removals from ages 9-10 to ages 11-12 in districts that stop watering at 10 years,
             minus the same change in districts that go on to 12 years (as in rq2_care_limit.py).
             Checks: ages 8-10 against 11-13, the bands named in the November design; two years earlier.
Size         0.5 percentage points a year, as in the four-year survival plan.
Detectable   From sample sizes and the known overall removal rate, before removals are read by group.

    PYTHONPATH=src:. python -m analysis.rq3_levers --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import care_limits
from analysis import rq2_care_limit as limit_test
from analysis import rq2_pump_changes as pump_study
from analysis import rq3_one_year_survival as one_year
from analysis.build_feedback_benchmarks import INVENTORY_2025, ROOT, Z_80, sha256

OUT = ROOT / "output/rq3_levers/result.json"
DATE = pd.Timestamp("2025-04-01")
AREA_YEAR = ["plr_id", "planting_year"]
SIZE_PP = 0.5
REPS = 2000


def add_pumps(cohort: pd.DataFrame, pumps: pump_study.Pumps) -> pd.DataFrame:
    trees = cohort.rename(columns={"x_25833": "x", "y_25833": "y"}).reset_index(drop=True)
    tree, pump = pump_study.near_pairs(trees, pumps, pump_study.RADIUS_M)

    def has(flag: np.ndarray) -> np.ndarray:
        return np.bincount(tree[flag[pump]], minlength=len(trees)) > 0

    trees["near_working"] = has(pumps.throughout(pumps.works, DATE, DATE))
    trees["near_broken_only"] = has(pumps.throughout(pumps.out, DATE, DATE)) & ~trees["near_working"]
    trees["limit"] = [care_limits.in_season(d, 2025) for d in trees["district"]]
    trees["past_care"] = trees["age"] > trees["limit"].astype(float)
    return trees


def pump_tests(trees: pd.DataFrame, outcome: str | None, reps: int = REPS) -> dict:
    risk = one_year.baseline_risks()
    young, older = trees[trees["age"].between(0, 15)], trees[trees["age"].between(16, 40)]
    # `att` follows its first group, so "broken" is the group whose removals are asked about.
    pumped = young[young["near_working"] | young["near_broken_only"]]

    def run(data: pd.DataFrame, group: str, p0: float, strata: list[str] = AREA_YEAR) -> dict:
        out = one_year.att(data, group, outcome, p0, strata, reps if outcome else 0)
        # Matching inside planning areas leaves the linearised interval no width, so only the bootstrap is kept.
        return {k: v for k, v in out.items() if k not in ("ci95_pp", "p_two_sided")}

    return {
        "main_ages_0_15": run(young, "near_working", risk["young"]),
        "older_trees_16_40": run(older, "near_working", risk["placebo"]),
        "past_municipal_watering": run(young[young["past_care"]], "near_working", risk["young"]),
        "only_broken_against_working": run(pumped, "near_broken_only", risk["young"]),
        "matched_on_genus_too": run(young, "near_working", risk["young"], [*AREA_YEAR, "genus_group"]),
    }


def limit_design(trees: pd.DataFrame, younger: tuple, older: tuple) -> dict:
    size, _, district = limit_test.area_arrays(limit_test.cells(trees.assign(removed_pct=0.0), younger, older, "removed_pct"))
    p = one_year.baseline_risks()["young"]
    inverse = (1 / size.sum(axis=0)).sum()
    return {"trees_go_on_younger_older_stop_younger_older": [int(v) for v in size.sum(axis=0)], "districts": len(set(district)),
            "mde_pp_by_design_effect": {str(d): round(100 * Z_80 * math.sqrt(d * p * (1 - p) * inverse), 2) for d in (1, 2)}}


LIMIT_BANDS = {"main_9_10_to_11_12": ((9, 10), (11, 12)), "november_bands_8_10_to_11_13": ((8, 9, 10), (11, 12, 13)),
               "two_years_earlier_7_8_to_9_10": ((7, 8), (9, 10))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    parser.add_argument("--design-only", action="store_true")
    args = parser.parse_args()
    pumps = pump_study.Pumps(pd.read_csv(pump_study.REGISTER, low_memory=False), pd.read_csv(pump_study.CHANGES, low_memory=False))
    cohort = add_pumps(one_year.load_cohort(), pumps)
    young = cohort["age"].between(0, 15)
    plan = {"near_working_pump_pct": round(100 * float(cohort.loc[young, "near_working"].mean()), 1),
            "pumps": pump_tests(cohort, None), "care_limit": {k: limit_design(cohort, *v) for k, v in LIMIT_BANDS.items()}}
    if args.design_only:
        print(json.dumps(plan, indent=1))
        return
    cohort = one_year.attach_outcomes(cohort, args.inventory)
    cohort["removed_pct"] = 100.0 * cohort["removed"]
    limits = {k: limit_test.contrast(cohort, *v, outcome="removed_pct", reps=REPS) for k, v in LIMIT_BANDS.items()}
    result = {
        "note": "Exploratory. One year of removals, 2025 to 2026, for any reason.",
        "size_of_interest_pp": SIZE_PP, "design": plan,
        "pumps": pump_tests(cohort, "removed"), "care_limit": limits,
        "removed_by_age_pct": {f"{a}-{b}": round(float(cohort.loc[cohort["age"].between(a, b), "removed_pct"].mean()), 2)
                               for a, b in ((0, 3), (4, 6), (7, 8), (9, 10), (11, 12), (13, 15), (16, 40))},
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (pump_study.REGISTER, pump_study.CHANGES, INVENTORY_2025)}
        | {"inventory": sha256(args.inventory)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
