"""RQ2, optional lever: do public appeals to water street trees raise logged watering?

Exploratory, 17 December 2026. The November design (docs/revised_research_design_2026_11.md, RQ2
item 3) lets dated appeals from the Senate and the districts enter the RQ1 daily panel as events,
with weather held fixed, and warns that identification is weak because appeals follow heat.

Appeals come from data/raw/watering_appeals/press_releases_2020_2025.csv, screened and coded by hand
from the Berlin press portal (see the README there). Appeals before the platform's first log
(18 May 2020) cannot be used.

Two designs:

  M  model    The RQ1 events model (rq1_hierarchical.py) with three indicators added: days 0-6 after
              a district appeal, in that district's Bezirksregionen; days -7 to -1 before it, as a
              lead; and days 0-6 after the Senate appeal, everywhere. Weather, season, weekday,
              holidays and region effects stay as in the main model, with sandwich intervals over
              14-day blocks.
  W  same     Each district appeal against the same days in the rest of the city. Logs on street
     days     trees in the issuing district in the week after the appeal (days 0-6) and the two weeks
              before (days -14 to -1) are set against the same windows in all other districts and
              pooled over appeals with the Mantel-Haenszel rate ratio, so citywide weather and news
              cancel. A district with an appeal of its own within 20 days is left out of the rest of
              the city. Inference uses placebo dates for the same district in the same season, at
              least 21 days from its own appeals: 2,000 draws of one placebo date per appeal. The
              detectable effect (80% power, 5% two-sided) is 2.8 standard deviations of the placebo
              log ratio.

The three tests (M district window, M Senate window, W) are Holm-adjusted. Checks: W for explicit
appeals only, W's lead (days -7 to -1 against -21 to -8) and the ratio day by day around appeals.

    PYTHONPATH=src:. python -m analysis.rq2_appeals --inventory data/Berlin_trees.gpkg --design
    PYTHONPATH=src:. python -m analysis.rq2_appeals --inventory data/Berlin_trees.gpkg

The first call writes design.json (counts and detectable effects, no estimates); the second writes
result.json and the figure.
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
from analysis.build_feedback_benchmarks import sha256
from analysis.rq1_long_drought import holm, p_text, p_value, ratio
from analysis.rq2_report import rows

OUT = h.ROOT / "output/rq2_appeals"
APPEALS = h.ROOT / "data/raw/watering_appeals/press_releases_2020_2025.csv"
APPEAL = ("appeal_explicit", "appeal_soft")
ACTION = APPEAL + ("event",)  # releases that may move logging; placebo dates and comparisons keep clear of them
POST, PRE = (0, 6), (-14, -1)
LEAD_POST, LEAD_PRE = (-7, -1), (-21, -8)
PROFILE = (-14, 13)
SPAN = 20      # another district's appeal this close (days) is left out of the rest of the city
EXCLUDE = 21   # placebo dates keep this distance (days) from the district's own appeals
REPS = 2000
SEED = 42
POWER_Z = 2.8  # 1.96 + 0.84: 80% power at 5% two-sided
EXTRA = ["appeal_window", "appeal_lead", "senate_window"]


# ---------------------------------------------------------------- inputs

def load_appeals(path: Path = APPEALS) -> pd.DataFrame:
    a = pd.read_csv(path, dtype=str, keep_default_na=False)
    a["date"] = pd.to_datetime(a["date"]).dt.date
    return a


def district_names() -> dict[int, str]:
    panel = pd.read_csv(h.PANEL, usecols=["bzr_id", "district"]).drop_duplicates()
    if panel["bzr_id"].duplicated().any():
        raise ValueError("a Bezirksregion sits in two districts")
    return dict(zip(panel["bzr_id"].astype(int), panel["district"]))


def district_days(frame: pd.DataFrame, names: dict[int, str]) -> pd.DataFrame:
    """Street-tree logs per calendar day and district; days outside the panel's seasons are missing."""
    d = frame.assign(district=frame["bzr_id"].map(names)).groupby(["date", "district"])["events"].sum().unstack("district")
    return d.reindex(pd.date_range(min(d.index), max(d.index)).date)


def usable(appeals: pd.DataFrame, first_day: dt.date) -> tuple[pd.DataFrame, pd.DataFrame]:
    """District and citywide appeals on or after the first panel day."""
    a = appeals[appeals["category"].isin(APPEAL) & (appeals["date"] >= first_day)]
    return a[a["scope"] == "district"].reset_index(drop=True), a[a["scope"] == "citywide"].reset_index(drop=True)


# ---------------------------------------------------------------- design W: same days, rest of the city

def days(t0: dt.date, span: tuple[int, int]) -> list[dt.date]:
    return [t0 + dt.timedelta(days=k) for k in range(span[0], span[1] + 1)]


def rest_of_city(counts: pd.DataFrame, appeals: pd.DataFrame, district: str, t0: dt.date) -> list[str]:
    near = appeals[(appeals["scope"] == "district") & (appeals["district"] != district) & appeals["category"].isin(ACTION)
                   & appeals["date"].map(lambda t: abs((t - t0).days) <= SPAN)]
    return [c for c in counts.columns if c != district and c not in set(near["district"])]


def table(counts: pd.DataFrame, appeals: pd.DataFrame, district: str, t0: dt.date,
          post: tuple[int, int], pre: tuple[int, int]) -> np.ndarray | None:
    """[district after, district before, rest after, rest before], or None if a window leaves the panel."""
    rest = rest_of_city(counts, appeals, district, t0)
    out = []
    for span in (post, pre):
        part = counts.reindex(days(t0, span))[[district] + rest]
        if part.isna().any().any():
            return None
        out.append((float(part[district].sum()), float(part[rest].to_numpy().sum())))
    (a1, a0), (b1, b0) = out
    return np.array([a1, b1, a0, b0])


def mantel_haenszel(tables: np.ndarray) -> np.ndarray:
    """Pooled rate ratio over the second-last axis; tables[..., :] = [a1, b1, a0, b0]."""
    a1, b1, a0, b0 = np.moveaxis(tables, -1, 0)
    n = tables.sum(axis=-1)
    return np.sum(a1 * b0 / n, axis=-1) / np.sum(b1 * a0 / n, axis=-1)


def placebo_dates(counts: pd.DataFrame, appeals: pd.DataFrame, district: str, t0: dt.date,
                  post: tuple[int, int], pre: tuple[int, int]) -> list[dt.date]:
    own = appeals[(appeals["district"] == district) & (appeals["scope"] == "district") & appeals["category"].isin(ACTION)]["date"].tolist()
    lo, hi = min(post[0], pre[0]), max(post[1], pre[1])
    season = [t for t in counts.index if t.year == t0.year]
    ok = []
    for t in season:
        window = days(t, (lo, hi))
        if counts.reindex(window).isna().all(axis=1).any():
            continue
        if own and min(abs((t - o).days) for o in own) <= EXCLUDE:
            continue
        ok.append(t)
    return ok


def within(counts: pd.DataFrame, appeals: pd.DataFrame, events: pd.DataFrame, post=POST, pre=PRE,
           estimate: bool = True) -> dict:
    rng = np.random.default_rng(SEED)
    kept, dropped, actual, candidates = [], [], [], []
    for _, e in events.iterrows():
        t = table(counts, appeals, e["district"], e["date"], post, pre)
        dates = placebo_dates(counts, appeals, e["district"], e["date"], post, pre)
        tabs = [x for x in (table(counts, appeals, e["district"], p, post, pre) for p in dates) if x is not None]
        reason = "a window leaves the panel" if t is None else "no placebo date" if not tabs else "no district log before" if t[1] == 0 else None
        if reason:
            dropped.append(f"{e['date']} {e['district']}: {reason}")
            continue
        kept.append(e)
        actual.append(t)
        candidates.append(np.array(tabs))
    actual = np.array(actual)
    draws = np.stack([c[rng.integers(0, len(c), REPS)] for c in candidates], axis=1)  # REPS x appeals x 4
    null = np.log(mantel_haenszel(draws))
    m, sd = float(null.mean()), float(null.std(ddof=1))
    out = {"appeals": len(kept), "dropped": dropped, "placebo_dates_per_appeal": [len(c) for c in candidates],
           "placebo": {"mean_log": m, "sd_log": sd, "ratio_q025": float(np.exp(np.quantile(null, 0.025))),
                       "ratio_q975": float(np.exp(np.quantile(null, 0.975)))},
           "detectable_rate_ratio": float(math.exp(POWER_Z * sd))}
    if not estimate:
        return out
    log_rr = float(np.log(mantel_haenszel(actual)))
    boot = np.log(mantel_haenszel(actual[rng.integers(0, len(actual), (REPS, len(actual)))]))
    out |= {"rate_ratio": math.exp(log_rr),
            "ci95_bootstrap_over_appeals": [float(np.exp(np.quantile(boot, 0.025))), float(np.exp(np.quantile(boot, 0.975)))],
            "rate_ratio_against_placebo_mean": math.exp(log_rr - m),
            "p": float((1 + np.sum(np.abs(null - m) >= abs(log_rr - m))) / (1 + REPS)),
            "by_appeal": [{"date": str(e["date"]), "district": e["district"], "category": e["category"],
                           "district_logs_per_day_before": t[1] / (pre[1] - pre[0] + 1),
                           "district_logs_per_day_after": t[0] / (post[1] - post[0] + 1),
                           "rest_logs_per_day_before": t[3] / (pre[1] - pre[0] + 1),
                           "rest_logs_per_day_after": t[2] / (post[1] - post[0] + 1),
                           "ratio": float(t[0] * t[3] / (t[1] * t[2])) if t[1] * t[2] else None}
                          for e, t in zip(kept, actual)]}
    return out


def profile(counts: pd.DataFrame, appeals: pd.DataFrame, events: pd.DataFrame) -> dict:
    """Ratio for each single day k against days -14 to -1, pooled over appeals, with a placebo band."""
    rng = np.random.default_rng(SEED)
    out = {}
    for k in range(PROFILE[0], PROFILE[1] + 1):
        actual, candidates = [], []
        for _, e in events.iterrows():
            t = table(counts, appeals, e["district"], e["date"], (k, k), PRE)
            dates = placebo_dates(counts, appeals, e["district"], e["date"], (PROFILE[0], PROFILE[1]), PRE)
            tabs = [x for x in (table(counts, appeals, e["district"], p, (k, k), PRE) for p in dates) if x is not None]
            if t is None or not tabs or t[1] == 0:
                continue
            actual.append(t)
            candidates.append(np.array(tabs))
        draws = np.stack([c[rng.integers(0, len(c), REPS)] for c in candidates], axis=1)
        null = mantel_haenszel(draws)
        out[str(k)] = {"appeals": len(actual), "ratio": float(mantel_haenszel(np.array(actual))),
                       "placebo_q025": float(np.quantile(null, 0.025)), "placebo_q975": float(np.quantile(null, 0.975))}
    return out


# ---------------------------------------------------------------- design M: the RQ1 events model

def indicators(frame: pd.DataFrame, names: dict[int, str], district_appeals: pd.DataFrame,
               citywide: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    district = out["bzr_id"].map(names).to_numpy()
    stamp = pd.to_datetime(out["date"])
    for c in EXTRA:
        out[c] = 0.0
    for _, a in district_appeals.iterrows():
        k = (stamp - pd.Timestamp(a["date"])).dt.days.to_numpy()
        here = district == a["district"]
        out.loc[here & (k >= POST[0]) & (k <= POST[1]), "appeal_window"] = 1.0
        out.loc[here & (k >= LEAD_POST[0]) & (k <= LEAD_POST[1]), "appeal_lead"] = 1.0
    for _, a in citywide.iterrows():
        k = (stamp - pd.Timestamp(a["date"])).dt.days.to_numpy()
        out.loc[(k >= POST[0]) & (k <= POST[1]), "senate_window"] = 1.0
    out.loc[out["appeal_window"] == 1.0, "appeal_lead"] = 0.0
    return out


def model(frame: pd.DataFrame, spec: h.Spec, estimate: bool = True) -> dict:
    spec.extra = EXTRA
    try:
        d, f = h.fit_model(frame, spec, "events")
    finally:
        spec.extra = []
    out = {"rows": int(len(d.y)), "converged": f.converged,
           "region_days": {c: int(frame[c].sum()) for c in EXTRA}}
    for c in EXTRA:
        term = h.contrast(f, [c], np.array([1.0]))
        out[c] = {"se_log": term["se"], "detectable_rate_ratio": math.exp(POWER_Z * term["se"])}
        if estimate:
            out[c] |= term | {"p": p_value(term)}
    return out


# ---------------------------------------------------------------- run

def run(inventory: Path, estimate: bool = True) -> dict:
    appeals = load_appeals()
    logs, trees, _ = h.street_logs(inventory)
    every_day = h.region_days(logs, trees)
    every_day = every_day[every_day["stock"] > 0].reset_index(drop=True)
    complete = every_day[["air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days"]].notna().all(axis=1)
    frame = every_day[complete].reset_index(drop=True)  # the model needs weather; design W does not
    names = district_names()
    missing = sorted(set(every_day["bzr_id"]) - set(names))
    if missing:
        raise ValueError(f"Bezirksregionen without a district: {missing[:5]}")
    counts = district_days(every_day, names)
    if set(appeals.loc[appeals["scope"] == "district", "district"]) - set(counts.columns):
        raise ValueError("an appeal names a district the panel does not have")
    first_day = min(every_day["date"])
    district_appeals, citywide = usable(appeals, first_day)
    frame = indicators(frame, names, district_appeals, citywide)
    spec = h.Spec(frame)
    explicit = district_appeals[district_appeals["category"] == "appeal_explicit"].reset_index(drop=True)
    result = {
        "stage": "exploratory; seasons 2020-2025 all inspected before; appeals coded from press releases before any log was tabulated against them",
        "appeals": {"screened": int(len(appeals)), "by_category": {k: int(v) for k, v in appeals["category"].value_counts().sort_index().items()},
                    "district_usable": int(len(district_appeals)), "district_explicit_usable": int(len(explicit)),
                    "citywide_usable": [str(t) for t in citywide["date"]],
                    "before_first_log": [f"{r.date} {r.district}" for r in appeals[appeals["category"].isin(APPEAL) & (appeals["date"] < first_day)].itertuples()],
                    "first_panel_day": str(first_day)},
        "days_without_weather_left_out_of_M": sorted(str(t) for t in set(every_day["date"]) - set(frame["date"])),
        "windows": {"post": POST, "pre": PRE, "lead_post": LEAD_POST, "lead_pre": LEAD_PRE, "span": SPAN, "exclude": EXCLUDE,
                    "reps": REPS, "seed": SEED, "power_z": POWER_Z},
        "M_model": model(frame, spec, estimate),
        "W_same_days": within(counts, appeals, district_appeals, estimate=estimate),
        "W_explicit_only": within(counts, appeals, explicit, estimate=estimate),
        "W_lead": within(counts, appeals, district_appeals, LEAD_POST, LEAD_PRE, estimate=estimate),
    }
    if estimate:
        result["W_profile"] = profile(counts, appeals, district_appeals)
        p = {"M_district_window": result["M_model"]["appeal_window"]["p"], "M_senate_window": result["M_model"]["senate_window"]["p"],
             "W_same_days": result["W_same_days"]["p"]}
        result["holm"] = holm(p)
    result["inputs_sha256"] = {str(p_.relative_to(h.ROOT)): sha256(p_) for p_ in (h.PANEL, h.WEATHER, h.CROSSWALK, h.one_year.RAW_LOGS, APPEALS)} | {"inventory": sha256(inventory)}
    return result


# ---------------------------------------------------------------- figure and report

def draw(result: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    prof = result["W_profile"]
    k = np.array(sorted(int(x) for x in prof))
    r = np.array([prof[str(x)]["ratio"] for x in k])
    lo = np.array([prof[str(x)]["placebo_q025"] for x in k])
    hi = np.array([prof[str(x)]["placebo_q975"] for x in k])
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
    ax.fill_between(k, lo, hi, color="#cce3fd", lw=0, label="95% of placebo dates")
    ax.axhline(1, color="#8a8f98", lw=1)
    ax.axvline(-0.5, color="#8a8f98", lw=1, ls=(0, (3, 3)))
    ax.plot(k, r, color="#1b64be", lw=2, marker="o", ms=4, label="Appeals")
    ax.set_xlabel("Days from the appeal")
    ax.set_ylabel("Logs in the district against the rest\nof the city, relative to days −14 to −1")
    ax.set_xticks(range(PROFILE[0], PROFILE[1] + 1, 7))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e6e8eb", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")
    n = prof["0"]["appeals"]
    ax.set_title(f"{n} district appeals to water street trees, 2020–2025", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def tests_table(r: dict) -> str:
    m, w = r["M_model"], r["W_same_days"]
    body = [
        ["M. Days 0–6 after a district appeal, in its Bezirksregionen (RQ1 model)", ratio(m["appeal_window"]),
         f"{m['appeal_window']['detectable_rate_ratio']:.2f}", p_text(m["appeal_window"]["p"]), p_text(r["holm"]["M_district_window"])],
        ["M. Days 0–6 after the Senate appeal, citywide (RQ1 model)", ratio(m["senate_window"]),
         f"{m['senate_window']['detectable_rate_ratio']:.2f}", p_text(m["senate_window"]["p"]), p_text(r["holm"]["M_senate_window"])],
        ["W. District against the rest of the city, week after against two weeks before",
         f"{w['rate_ratio']:.2f} ({w['ci95_bootstrap_over_appeals'][0]:.2f}–{w['ci95_bootstrap_over_appeals'][1]:.2f})",
         f"{w['detectable_rate_ratio']:.2f}", p_text(w["p"]), p_text(r["holm"]["W_same_days"])]]
    return rows(["Test", "Rate ratio (95%)", "Detectable", "p", "Holm p"], body)


def checks_table(r: dict) -> str:
    def line(label, w):
        return [label, str(w["appeals"]), f"{w['rate_ratio']:.2f} ({w['ci95_bootstrap_over_appeals'][0]:.2f}–{w['ci95_bootstrap_over_appeals'][1]:.2f})",
                f"{w['placebo']['ratio_q025']:.2f}–{w['placebo']['ratio_q975']:.2f}", p_text(w["p"])]
    m = r["M_model"]["appeal_lead"]
    body = [line("W, all district appeals", r["W_same_days"]), line("W, explicit appeals only", r["W_explicit_only"]),
            line("W lead: days −7 to −1 against −21 to −8", r["W_lead"]),
            ["M lead: days −7 to −1 before a district appeal", "—", ratio(m), "—", p_text(m["p"])]]
    return rows(["Check", "Appeals", "Rate ratio (95%)", "Placebo dates, 95%", "p"], body)


def appeals_table(r: dict) -> str:
    body = [[a["date"], a["district"], a["category"].replace("appeal_", ""),
             f"{a['district_logs_per_day_before']:.1f}", f"{a['district_logs_per_day_after']:.1f}",
             f"{a['rest_logs_per_day_before']:.0f}", f"{a['rest_logs_per_day_after']:.0f}",
             f"{a['ratio']:.2f}" if a["ratio"] is not None else "—"] for a in r["W_same_days"]["by_appeal"]]
    return rows(["Date", "District", "Appeal", "District, before", "District, after", "Rest, before", "Rest, after", "Ratio"], body)


TABLES = {"tests": tests_table, "checks": checks_table, "appeals": appeals_table}


def update(text: str, result: dict) -> str:
    for name, build in TABLES.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        if start not in text:
            continue
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inventory", type=Path, default=h.ROOT / "data/Berlin_trees.gpkg", help="2026 inventory")
    parser.add_argument("--design", action="store_true", help="write counts and detectable effects only")
    parser.add_argument("--report", action="store_true", help="only rewrite the report tables from result.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.design:
        (OUT / "design.json").write_text(json.dumps(run(args.inventory, estimate=False), indent=1, default=str) + "\n")
        return
    if not args.report:
        result = run(args.inventory)
        (OUT / "result.json").write_text(json.dumps(result, indent=1, default=str) + "\n")
        draw(result, OUT / "appeals_by_day.png")
    report = OUT / "report.md"
    if report.exists():
        report.write_text(update(report.read_text(), json.loads((OUT / "result.json").read_text())))


if __name__ == "__main__":
    main()
