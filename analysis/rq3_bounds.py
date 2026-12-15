"""RQ3: what the survival and crown results rule out, and how much unlogged and municipal water could hide.

Exploratory, 15 December 2026. The November design (docs/revised_research_design_2026_11.md) asked for
equivalence statements ("Inference") and for sensitivity to unlogged care (principle 4); neither had run.

Ruled out
    Every survival comparison already reported is rerun with its own seed, which reproduces the archived
    95% interval, and read with the two tests of the four-year plan (docs/rq3_four_year_survival_protocol.md):
      A  the 95% interval lies wholly on the side of fewer removals;
      B  the 90% interval excludes a reduction of delta = 0.5 points a year or more.
    Rows: the one-year test (output/rq3_one_year_survival/corrected.json), survival near pumps and at the
    care limit (output/rq3_levers/result.json) and the exploratory survival tests x6-x8
    (output/rq3_exploratory/results.json). Crown rows read their archived 90% intervals
    (output/rq3_crown_health/outcome.json), with delta = 0.0019 NDVI, half a year of crown development.
    All values are turned so that positive means fewer removals or a greener crown with care or a pump.

Unlogged care
    If a share u of the never-logged comparison trees received the same care without logging it, a
    contrast of logged against never-logged trees shrinks by the factor 1 - u. Estimates and bounds are
    divided by 1 - u for u = 0.1, 0.25 and 0.5. Also given: the share at which the point estimate would
    reach delta, and up to which share test B still holds.

Past municipal care
    Logged care where it is the main extra water. The one-year test among young trees past their
    district's municipal watering age in 2025, and the crown trend among trees past it in every season
    2020-2025, each against the remaining trees of districts that state an age. Spandau and
    Marzahn-Hellersdorf state none and are left out. Four new tests, Holm-adjusted.

    PYTHONPATH=src:. python -m analysis.rq3_bounds --inventory data/Berlin_trees.gpkg --tables data/processed/rq3_crown_health
    PYTHONPATH=src:. python -m analysis.rq3_bounds --report    # rewrite the tables in the report only
"""
from __future__ import annotations

import argparse
import json
import math
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import care_limits
from analysis import rq2_care_limit as limit_test
from analysis import rq2_pump_changes as pump_study
from analysis import rq3_crown_health_test as ct
from analysis import rq3_exploratory as exploratory
from analysis import rq3_levers as levers
from analysis import rq3_one_year_survival as one_year
from analysis.build_feedback_benchmarks import sha256
from analysis.rq2_report import rows

ROOT = one_year.ROOT
OUT = ROOT / "output/rq3_bounds"
DELTA_PP = 0.5
SHARES = (0.1, 0.25, 0.5)
QUANTILES = (0.025, 0.975, 0.05, 0.95)
REPS = 2000
CROWN_SEASONS = range(2020, 2026)
ARCHIVE = {
    "one_year": ROOT / "output/rq3_one_year_survival/corrected.json",
    "levers": ROOT / "output/rq3_levers/result.json",
    "exploratory": ROOT / "output/rq3_exploratory/results.json",
    "crown": ROOT / "output/rq3_crown_health/outcome.json",
}
SEED = tomllib.loads(one_year.CONFIG.read_text())["project"]["random_seed"]


# ---------------------------------------------------------------- reading

def turn(estimate: float, ci95: list[float], ci90: list[float], sign: int) -> tuple[float, list[float], list[float]]:
    """Values with positive meaning benefit; sign is -1 where the source counts fewer removals as negative."""
    if sign > 0:
        return estimate, list(ci95), list(ci90)
    return -estimate, [-ci95[1], -ci95[0]], [-ci90[1], -ci90[0]]


def read(benefit: float, ci95: list[float], ci90: list[float], delta: float) -> dict:
    """Tests A and B of the four-year plan, on values where positive means benefit."""
    a, b = ci95[0] > 0, ci90[1] < delta
    if ci95[1] < 0:
        text = "Worse with care"
    elif a:
        text = "Better with care, by less than Δ" if b else "Better with care; whether by Δ or more stays open"
    elif b:
        text = "No benefit detected; a benefit of Δ or more is ruled out"
    else:
        text = "Inconclusive"
    return {"benefit": benefit, "ci95": ci95, "ci90": ci90, "test_a_benefit": a, "test_b_benefit_of_delta_ruled_out": b,
            "harm_of_delta_ruled_out": ci90[0] > -delta, "largest_benefit_not_ruled_out": ci90[1], "reading": text}


def unlogged(reading: dict, delta: float) -> dict:
    """The same reading if a share u of the comparison trees had unlogged care like the logged trees."""
    out = {}
    for u in SHARES:
        f = 1 / (1 - u)
        out[str(u)] = read(reading["benefit"] * f, [v * f for v in reading["ci95"]], [v * f for v in reading["ci90"]], delta)
    b, high = reading["benefit"], reading["ci90"][1]
    reach = 0.0 if b >= delta else (1 - b / delta if b > 0 else None)
    holds = None if high >= delta else (1.0 if high <= 0 else 1 - high / delta)
    return {"by_share": out, "share_at_which_estimate_reaches_delta": reach, "test_b_holds_up_to_share": holds}


# ---------------------------------------------------------------- survival

def survival(frame: pd.DataFrame, treat: str, outcome: str, strata: list[str], reps: int) -> dict:
    data, _ = one_year.matched(frame, treat, strata)
    point = one_year.att(frame, treat, outcome, None, strata)
    q = one_year.cluster_bootstrap(data, treat, data[outcome].astype(float).to_numpy(), strata, reps, SEED, QUANTILES)
    return {"treated": point["treated"], "removals_treated": point["removals_treated"], "estimate": point["risk_difference_pp"],
            "ci95": q[:2], "ci90": q[2:], "p_cluster_robust": point["p_two_sided"]}


def limit(frame: pd.DataFrame, bands: tuple, reps: int) -> dict:
    size, total, district = limit_test.area_arrays(limit_test.cells(frame, *bands, "removed_pct"))
    draws = limit_test.area_draws(district, reps, np.random.default_rng(limit_test.SEED))
    values = limit_test.difference(draws @ size, draws @ total)
    q = np.quantile(values[np.isfinite(values)], QUANTILES)
    return {"tree_seasons": int(size.sum()), "estimate": round(float(limit_test.difference(size.sum(axis=0), total.sum(axis=0))), 2),
            "ci95": [round(float(v), 2) for v in q[:2]], "ci90": [round(float(v), 2) for v in q[2:]]}


def past_care_2025(cohort: pd.DataFrame) -> pd.Series:
    """True past the district's stated age in 2025, False under it, missing where no age is stated."""
    age_limit = cohort["district"].map(lambda d: care_limits.in_season(d, 2025)).astype(float)
    return (cohort["age"] > age_limit).where(age_limit.notna())


def survival_rows(cohort: pd.DataFrame, logs: pd.DataFrame, pumped: pd.DataFrame) -> list[dict]:
    """Every reported survival comparison, with the archived 95% interval it must reproduce."""
    archive = {k: json.loads(p.read_text()) for k, p in ARCHIVE.items()}
    s = one_year.STRATUM
    young, older = cohort[cohort["age"].between(*one_year.YOUNG_AGES)], cohort[cohort["age"].between(*one_year.PLACEBO_AGES)]
    planned = archive["one_year"]["analyses"]
    out = [
        dict(name="one_year_primary", label="**Any log 2020–2024, ages 0–15 (one-year test)**", kind="logged", args=(young, "watered", "removed", s),
             archived=planned["primary_any_log_2020_2024_age_0_15"]["ci95_pp_cluster_bootstrap"]),
        dict(name="one_year_s1_identifier_absent", label="S1. Any missing identifier counted as removed", kind="logged",
             args=(young, "watered", "absent", s), archived=planned["s1_identifier_absent_without_rekey_correction"]["ci95_pp_cluster_bootstrap"]),
        dict(name="one_year_s2_500_l", label="S2. 500 L or more in a season", kind="logged",
             args=(young[young["watered"] == young["high_dose"]], "high_dose", "removed", s), archived=planned["s2_500_l_or_more_in_a_season"]["ci95_pp_cluster_bootstrap"]),
        dict(name="one_year_s3_older_16_40", label="S3. Check: older trees, 16–40", kind="check", args=(older, "watered", "removed", s),
             archived=planned["s3_placebo_age_16_40"]["ci95_pp_cluster_bootstrap"]),
        dict(name="one_year_s4_within_planning_area", label="S4. Matched within planning area", kind="logged",
             args=(young, "watered", "removed", one_year.LOCAL_STRATUM), archived=planned["s4_matched_within_planning_area"]["ci95_pp_cluster_bootstrap"]),
    ]
    for name, (frame, treat, _) in exploratory.survival_rows(cohort, logs).items():
        label = {"x6_youngest_0_5": "x6. Any log, ages 0–5", "x7_three_days": "x7. Three or more log days in a season",
                 "x8_two_seasons": "x8. Logs in two or more seasons"}[name]
        out.append(dict(name=name, label=label, kind="logged", args=(frame, treat, "removed", s),
                        archived=archive["exploratory"]["results"][name]["ci95_pp_cluster_bootstrap"]))
    py = pumped[pumped["age"].between(0, 15)]
    area_year = levers.AREA_YEAR
    for name, label, kind, frame, treat, strata, sign in (
        ("main_ages_0_15", "**Working pump within 200 m, ages 0–15**", "lever", py, "near_working", area_year, -1),
        ("matched_on_genus_too", "The same, also matched on genus group", "lever", py, "near_working", [*area_year, "genus_group"], -1),
        ("past_municipal_watering", "The same, only trees past municipal watering", "lever", py[py["past_care"]], "near_working", area_year, -1),
        ("older_trees_16_40", "Check: the same, ages 16–40", "check", pumped[pumped["age"].between(16, 40)], "near_working", area_year, -1),
        ("only_broken_against_working", "Working pump against only a broken one, ages 0–15", "lever",
         py[py["near_working"] | py["near_broken_only"]], "near_broken_only", area_year, +1),
    ):
        out.append(dict(name=f"pump_{name}", label=label, kind=kind, sign=sign, args=(frame, treat, "removed", strata),
                        archived=archive["levers"]["pumps"][name]["ci95_pp_cluster_bootstrap"]))
    labels = {"main_9_10_to_11_12": "**Care limit: ages 9–10 to 11–12**", "november_bands_8_10_to_11_13": "Care limit: ages 8–10 to 11–13",
              "two_years_earlier_7_8_to_9_10": "Check: care limit two years early, ages 7–8 to 9–10"}
    for name, bands in levers.LIMIT_BANDS.items():
        out.append(dict(name=f"limit_{name}", label=labels[name], kind="check" if name.startswith("two") else "lever", sign=+1,
                        limit=bands, archived=archive["levers"]["care_limit"][name]["ci95"]))
    return out


def run_survival(cohort: pd.DataFrame, logs: pd.DataFrame, pumped: pd.DataFrame, reps: int) -> dict:
    out = {}
    for row in survival_rows(cohort, logs, pumped):
        if "limit" in row:
            r = limit(pumped.assign(removed_pct=100.0 * pumped["removed"]), row["limit"], reps)
        else:
            r = survival(*row["args"], reps)
        if r["ci95"] != row["archived"]:
            raise SystemExit(f"{row['name']}: 95% interval {r['ci95']} does not reproduce the archived {row['archived']}")
        sign = row.get("sign", -1)
        reading = read(*turn(r["estimate"], r["ci95"], r["ci90"], sign), DELTA_PP)
        entry = {"label": row["label"], "kind": row["kind"], "source_sign_of_benefit": sign, **r,
                 "reproduces_archived_ci95": True, "reading": reading}
        if row["kind"] == "logged":
            entry["unlogged"] = unlogged(reading, DELTA_PP)
        out[row["name"]] = entry
    return out


# ---------------------------------------------------------------- crown

CROWN_ROWS = {"primary": ("**Trend over levels of care (primary)**", "logged"), "placebo_2015_2020": ("Check: change before the platform, 2015–2020", "check"),
              "older_16_40": ("Check: older trees, 16–40", "check"), "s3_sustained": ("S3. Sustained care only", "logged"),
              "s4_any_log": ("S4. Any log", "logged"), "s5_500_l_or_more": ("S5. 500 L or more in a season", "logged"),
              "s6_logs_in_dry_2022": ("S6. Logs in the dry 2022 season", "logged")}


def crown_archive() -> tuple[dict, float]:
    record = json.loads(ARCHIVE["crown"].read_text())
    delta = record["delta"]
    out = {}
    for name, (label, kind) in CROWN_ROWS.items():
        r = record["primary"] if name == "primary" else record["secondary"][name]
        reading = read(r["difference"], r["ci95_bootstrap"], r["ci90_bootstrap"], delta)
        entry = {"label": label, "kind": kind, "treated": r["treated"], "estimate": r["difference"], "ci95": r["ci95_bootstrap"],
                 "ci90": r["ci90_bootstrap"], "reading": reading}
        if kind == "logged":
            entry["unlogged"] = unlogged(reading, delta)
        out[name] = entry
    return out, delta


def past_care_throughout(trees: pd.DataFrame) -> pd.Series:
    """True past the district's stated age in every season 2020-2025, False otherwise, missing where none is stated."""
    flags = []
    for year in CROWN_SEASONS:
        age_limit = trees["district"].map(lambda d, y=year: care_limits.in_season(d, y)).astype(float)
        flags.append((year - trees["planting_year"]) > age_limit)
    stated = trees["district"].map(lambda d: care_limits.in_season(d, 2025)).notna()
    return pd.concat(flags, axis=1).all(axis=1).where(stated)


# ---------------------------------------------------------------- municipal care

def municipal(cohort: pd.DataFrame, tables: Path, reps: int, delta_crown: float) -> dict:
    young = cohort[cohort["age"].between(*one_year.YOUNG_AGES)].copy()
    young["past"] = past_care_2025(young)
    out = {}
    for name, label, frame in (("survival_past_care", "One-year test, trees past municipal watering in 2025", young[young["past"].eq(True)]),
                               ("survival_under_care", "One-year test, trees still under it in 2025", young[young["past"].eq(False)])):
        r = survival(frame, "watered", "removed", one_year.STRATUM, reps)
        out[name] = {"label": label, "measure": "removal risk, points", **r,
                     "reading": read(*turn(r["estimate"], r["ci95"], r["ci90"], -1), DELTA_PP)}
    trees = ct.tree_table(tables)
    trees["past"] = past_care_throughout(trees)
    for name, label, mask in (("crown_past_care", "Crown trend, trees past municipal watering in every season 2020–2025", trees["past"].eq(True)),
                              ("crown_under_care", "Crown trend, the other trees of the same districts", trees["past"].eq(False))):
        sample = ct.build(trees[mask], "primary")
        r = ct.estimate(sample, "primary", reps)
        low, high = r["ci95_cluster_robust"]
        se = (high - low) / (2 * ct.Z95)
        out[name] = {"label": label, "measure": "NDVI", "treated": r["treated"], "by_level": r["by_level"], "estimate": r["difference"],
                     "ci95": r["ci95_bootstrap"], "ci90": r["ci90_bootstrap"],
                     "p_cluster_robust": math.erfc(abs(r["difference"] / se) / math.sqrt(2)) if se > 0 else None,
                     "reading": read(r["difference"], r["ci95_bootstrap"], r["ci90_bootstrap"], delta_crown)}
    for name, value in exploratory.holm({k: v["p_cluster_robust"] for k, v in out.items()}).items():
        out[name]["p_holm"] = value
    return out


# ---------------------------------------------------------------- report tables

def pp(v: float) -> str:
    return f"{v:+.2f}".replace("-", "−")


def ndvi(v: float) -> str:
    return f"{v:+.4f}".replace("-", "−")


def interval(ci: list[float], fmt) -> str:
    return f"{fmt(ci[0])} to {fmt(ci[1])}"


def yes(flag: bool) -> str:
    return "yes" if flag else "no"


def ruled_out_table(rows_: dict, fmt) -> str:
    body = []
    for r in rows_.values():
        x = r["reading"]
        body.append([r["label"], f"{fmt(x['benefit'])} ({interval(x['ci95'], fmt)})", interval(x["ci90"], fmt),
                     yes(x["test_a_benefit"]), yes(x["test_b_benefit_of_delta_ruled_out"]), fmt(x["largest_benefit_not_ruled_out"]), x["reading"]])
    return rows(["Comparison", "Benefit (95%)", "90% interval", "A: benefit shown", "B: benefit of Δ ruled out", "Largest benefit not ruled out", "Reading"], body)


def unlogged_table(rows_: dict, fmt) -> str:
    body = []
    for r in rows_.values():
        if "unlogged" not in r:
            continue
        u, x = r["unlogged"], r["reading"]
        reach = u["share_at_which_estimate_reaches_delta"]
        body.append([r["label"], f"{fmt(x['benefit'])} ({interval(x['ci95'], fmt)})",
                     *[f"{fmt(v['benefit'])} ({interval(v['ci95'], fmt)})" for v in u["by_share"].values()],
                     "never" if reach is None else ("already" if reach == 0 else f"{reach:.0%}")])
    return rows(["Comparison", "As observed (95%)", *[f"If {s:.0%} of controls had unlogged care" for s in SHARES], "Share for the estimate to reach Δ"], body)


def municipal_table(r: dict) -> str:
    body = []
    for x in r["municipal_care"].values():
        fmt = ndvi if x["measure"] == "NDVI" else pp
        y = x["reading"]
        body.append([x["label"], f"{x['treated']:,}", f"{fmt(y['benefit'])} ({interval(y['ci95'], fmt)})",
                     f"{x['p_cluster_robust']:.3f}", f"{x['p_holm']:.3f}", y["reading"]])
    return rows(["Comparison", "Trees with care", "Benefit (95%)", "p", "Holm p", "Reading"], body)


TABLES = {
    "survival": lambda r: ruled_out_table(r["survival"], pp),
    "crown": lambda r: ruled_out_table(r["crown"], ndvi),
    "unlogged survival": lambda r: unlogged_table(r["survival"], pp),
    "unlogged crown": lambda r: unlogged_table(r["crown"], ndvi),
    "municipal": municipal_table,
}


def update(text: str, result: dict) -> str:
    for name, build in TABLES.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


# ---------------------------------------------------------------- main

def run(inventory: Path, tables: Path, reps: int = REPS) -> dict:
    logs = one_year.load_raw_logs()
    cohort = one_year.attach_outcomes(one_year.add_exposure(one_year.load_cohort(), logs), inventory)
    pumps = pump_study.Pumps(pd.read_csv(pump_study.REGISTER, low_memory=False), pd.read_csv(pump_study.CHANGES, low_memory=False))
    pumped = levers.add_pumps(cohort, pumps)
    crown, delta_crown = crown_archive()
    return {
        "stage": "exploratory; reading of recorded results plus four new tests (municipal care)",
        "delta": {"survival_pp_a_year": DELTA_PP, "crown_ndvi": delta_crown},
        "tests": {"A": "95% interval wholly on the side of benefit", "B": "90% interval excludes a benefit of delta or more (one-sided 5%)"},
        "orientation": "positive = fewer removals or greener crowns with care or a working pump",
        "unlogged_model": "observed contrast = true contrast x (1 - u), u = share of never-logged comparison trees with the same care unlogged",
        "bootstrap": {"reps": reps, "seed_survival": SEED, "seed_care_limit": limit_test.SEED, "crown": "archived, 5,000 draws"},
        "survival": run_survival(cohort, logs, pumped, reps),
        "crown": crown,
        "municipal_care": municipal(cohort, tables, 5000, delta_crown),
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (*ARCHIVE.values(), one_year.RAW_LOGS, one_year.INVENTORY_2025)}
        | {"inventory": sha256(inventory)},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    parser.add_argument("--tables", type=Path, default=ct.DATA)
    parser.add_argument("--report", action="store_true", help="only rewrite the report tables from result.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.report:
        result = run(args.inventory, args.tables)
        (OUT / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    report = OUT / "report.md"
    if report.exists():
        report.write_text(update(report.read_text(), json.loads((OUT / "result.json").read_text())))


if __name__ == "__main__":
    main()
