"""RQ1: does volunteer effort build or fade as a drought goes on?

Exploratory, 15 December 2026. The November design (docs/revised_research_design_2026_11.md, RQ1
additions) asked for the response across long dry spells, "to see whether citizen effort builds or
fades as deficits accumulate". The main events model (rq1_hierarchical.py) cannot show it: its
dry-spell spline has its last knot at 11 days, so the curve is straight beyond that.

Each variant changes one thing in the main events model and keeps its data, random effects and
sandwich intervals over 14-day blocks:

  L1 shape   the dry-spell spline is replaced by straight segments for days 0-7, 7-14 and beyond 14.
             Fading: the slope beyond 14 days lies below the slope from 7 to 14 days.
  L2 slow    rain over the previous 30 days (days t-30 to t-1) is added. A slow drought builds effort
             if less rain over the month raises logging beyond the current dry spell.
  L3 heat    hot days (Tmax 30 C or more) in the previous 14 days are added, with their interaction
             with today's heat. Fatigue: the heat response weakens after a hot fortnight.

The three tests (L1 slope difference, L2 rain term, L3 interaction) are Holm-adjusted. A
description follows: logs against the main model's fitted values, week by week, in the longest
dry spells of the panel.

    PYTHONPATH=src:. python -m analysis.rq1_long_drought --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import glmm
from analysis import rq1_hierarchical as h
from analysis.build_feedback_benchmarks import sha256
from analysis.rq2_report import rows

OUT = h.ROOT / "output/rq1_long_drought"
HOT_C = 30.0
HOT_WINDOW = 14
RAIN_WINDOW = 30
LONG_SPELL_DAYS = 18
SEGMENTS = (7, 14)


class PiecewiseDry(h.Spec):
    """The main specification with straight dry-spell segments in place of the spline."""

    def fixed(self, frame: pd.DataFrame, weather: bool = True, linear_heat_by_year: bool = False,
              shift: float = 0.0, stock_column: bool = False, lags: str = "main") -> tuple[np.ndarray, list[str]]:
        X, names = super().fixed(frame, weather, linear_heat_by_year, shift, stock_column, lags)
        if not weather:
            return X, names
        keep = [not (n.startswith("dry_") and n[4:].isdigit()) for n in names]
        X, names = X[:, keep], [n for n, k in zip(names, keep) if k]
        return np.column_stack([X, *segments(frame["antecedent_dry_days"].to_numpy(float)).T]), names + SEGMENT_NAMES


SEGMENT_NAMES = ["dry_week_0_7", "dry_week_7_14", "dry_week_after_14"]


def segments(days: np.ndarray) -> np.ndarray:
    a, b = SEGMENTS
    return np.column_stack([np.minimum(days, a), np.clip(days - a, 0, b - a), np.maximum(days - b, 0)]) / 7


def add_history(frame: pd.DataFrame) -> pd.DataFrame:
    weather = pd.read_csv(h.WEATHER, parse_dates=["date"]).sort_values("date")
    if not (weather["date"].diff().dropna().dt.days == 1).all():
        raise ValueError("weather calendar has gaps; row windows would be wrong")
    rain = weather["rainfall_mm"].shift(1).rolling(RAIN_WINDOW, min_periods=RAIN_WINDOW - 2).sum()
    hot = (weather["air_temperature_max_c"] >= HOT_C).astype(float).shift(1).rolling(HOT_WINDOW).sum()
    history = pd.DataFrame({"date": weather["date"].dt.date, "rain_previous_30d_10mm": rain / 10, "hot_days_previous_14d": hot})
    out = frame.merge(history, on="date", how="left")
    out["heat_x_hot_days"] = (out["air_temperature_max_c"] - h.REFERENCE_TMAX) / 5 * out["hot_days_previous_14d"]
    return out


def p_value(c: dict) -> float:
    return math.erfc(abs(c["log"] / c["se"]) / math.sqrt(2))


def fit(frame: pd.DataFrame, spec: h.Spec, extra: list[str]) -> tuple[glmm.Design, glmm.Fit, pd.DataFrame]:
    rows_ = frame.dropna(subset=extra).reset_index(drop=True)
    spec.extra = extra
    d, f = h.fit_model(rows_, spec, "events")
    spec.extra = []
    return d, f, rows_


def heat(spec: h.Spec, f: glmm.Fit) -> dict:
    return {k: h.contrast(f, *v) for k, v in {"30C": (h.spline_terms(f, "tmax"), basis(spec, 30.0)),
                                                "35C": (h.spline_terms(f, "tmax"), basis(spec, 35.0))}.items()}


def basis(spec: h.Spec, t: float) -> np.ndarray:
    return glmm.natural_spline(np.array([t / 5]), spec.tmax_knots, center=h.REFERENCE_TMAX / 5)[0]


def shape(frame: pd.DataFrame, base: h.Spec, main: glmm.Fit) -> dict:
    spec = PiecewiseDry(frame)
    d, f, used = fit(frame, spec, [])
    one = lambda n: h.contrast(f, [n], np.array([1.0]))
    days = used.drop_duplicates("date")["antecedent_dry_days"]
    out = {"rows": int(len(d.y)), "converged": f.converged,
           "season_days_by_dry_days": {"0-7": int((days <= 7).sum()), "8-14": int(days.between(8, 14).sum()),
                                       "15-21": int(days.between(15, 21).sum()), "22-30": int((days > 21).sum())},
           "rate_ratio_per_week": {n: one(n) for n in SEGMENT_NAMES},
           "after_14_minus_7_14": h.contrast(f, SEGMENT_NAMES[1:], np.array([-1.0, 1.0])),
           "against_no_dry_day": {f"{k}_days": h.contrast(f, SEGMENT_NAMES, segments(np.array([float(k)]))[0]) for k in (7, 14, 21, 28)},
           "main_spline_for_comparison": h.dry_curve(base, main),
           "tmax_rate_ratio": heat(spec, f)}
    out["test"] = {"term": "slope beyond 14 days minus slope 7-14 days", "p": p_value(out["after_14_minus_7_14"])}
    return out


def slow(frame: pd.DataFrame, spec: h.Spec) -> dict:
    d, f, used = fit(frame, spec, ["rain_previous_30d_10mm"])
    term = h.contrast(f, ["rain_previous_30d_10mm"], np.array([1.0]))
    rain = used.drop_duplicates("date")["rain_previous_30d_10mm"] * 10
    return {"rows": int(len(d.y)), "converged": f.converged, "rain_previous_30d_mm_quartiles": [float(q) for q in rain.quantile([0.25, 0.5, 0.75])],
            "per_10_mm": term, "30_mm_less": h.contrast(f, ["rain_previous_30d_10mm"], np.array([-3.0])),
            "dry_spell_rate_ratio": h.dry_curve(spec, f), "tmax_rate_ratio": heat(spec, f),
            "test": {"term": "rain over the previous 30 days", "p": p_value(term)}}


def fatigue(frame: pd.DataFrame, spec: h.Spec) -> dict:
    d, f, used = fit(frame, spec, ["hot_days_previous_14d", "heat_x_hot_days"])
    names = h.spline_terms(f, "tmax")
    per5 = basis(spec, 30.0)  # 30 C against 25 C on the spline, plus the interaction at the same 5 C

    def at(hot: float) -> dict:
        return h.contrast(f, names + ["heat_x_hot_days"], np.concatenate([per5, [hot]]))

    interaction = h.contrast(f, ["heat_x_hot_days"], np.array([1.0]))
    hot = used.drop_duplicates("date")["hot_days_previous_14d"]
    return {"rows": int(len(d.y)), "converged": f.converged,
            "season_days_by_hot_days_previous_14d": {str(k): int(v) for k, v in hot.value_counts().sort_index().items()},
            "hot_day_previous_14d": h.contrast(f, ["hot_days_previous_14d"], np.array([1.0])),
            "interaction_per_hot_day": interaction,
            "30C_vs_25C_after_0_3_6_hot_days": {str(k): at(float(k)) for k in (0, 3, 6)},
            "dry_spell_rate_ratio": h.dry_curve(spec, f),
            "test": {"term": "today's heat x hot days in the previous 14 days", "p": p_value(interaction)}}


def spells(frame: pd.DataFrame, d: glmm.Design, f: glmm.Fit) -> dict:
    """Observed against fitted logs by week of the longest dry spells, from the main events model."""
    fitted = np.exp(glmm.linear_predictor(d, f.beta, f.gamma))
    days = frame.assign(fitted=fitted).groupby("date").agg(observed=("events", "sum"), fitted=("fitted", "sum"),
                                                           dry=("antecedent_dry_days", "first"), tmax=("air_temperature_max_c", "first")).reset_index()
    days["date"] = pd.to_datetime(days["date"])
    days["spell"] = ((days["dry"] <= days["dry"].shift(1)) | (days["date"].diff().dt.days != 1)).cumsum()
    longest = days.groupby("spell")["dry"].max()
    out, pooled = [], {}
    for spell in longest[longest >= LONG_SPELL_DAYS].index:
        part = days[(days["spell"] == spell) & (days["dry"] >= 1)].copy()
        part["week"] = np.minimum(np.ceil(part["dry"] / 7), 4).astype(int)
        weeks = part.groupby("week").agg(days=("date", "size"), observed=("observed", "sum"), fitted=("fitted", "sum"), tmax=("tmax", "mean"))
        out.append({"first_day": str(part["date"].min().date()), "last_day": str(part["date"].max().date()), "longest_dry_days": int(part["dry"].max()),
                    "by_week": {str(w): {"days": int(r.days), "observed": int(r.observed), "fitted": round(float(r.fitted), 1),
                                         "observed_over_fitted": round(float(r.observed / r.fitted), 2), "mean_tmax_c": round(float(r.tmax), 1)}
                                for w, r in weeks.iterrows()}})
        for w, r in weeks.iterrows():
            o, e = pooled.get(int(w), (0.0, 0.0))
            pooled[int(w)] = (o + r.observed, e + r.fitted)
    return {"spells_of_at_least_days": LONG_SPELL_DAYS, "spells": out,
            "pooled_observed_over_fitted_by_week": {str(w): round(o / e, 2) for w, (o, e) in sorted(pooled.items())},
            "note": "week 4 holds day 22 onwards"}


def holm(p: dict[str, float]) -> dict[str, float]:
    order = sorted(p, key=p.get)
    adjusted, running = {}, 0.0
    for rank, name in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p[name]))
        adjusted[name] = running
    return adjusted


def run(inventory: Path) -> dict:
    logs, trees, _ = h.street_logs(inventory)
    frame = h.region_days(logs, trees)
    complete = frame[["air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days"]].notna().all(axis=1)
    frame = add_history(frame[complete & (frame["stock"] > 0)].reset_index(drop=True))
    spec = h.Spec(frame)
    d, main = h.fit_model(frame, spec, "events")
    result = {"stage": "exploratory; seasons 2020-2025 all inspected before this fit",
              "main_model": "events model of rq1_hierarchical.py, refitted on the same rows",
              "main_heat_and_dry_spell": {"tmax_rate_ratio": heat(spec, main), "dry_spell_rate_ratio": h.dry_curve(spec, main)},
              "L1_shape": shape(frame, spec, main), "L2_slow_drought": slow(frame, spec), "L3_heat_fatigue": fatigue(frame, spec),
              "long_spells": spells(frame, d, main)}
    p = {k: result[k]["test"]["p"] for k in ("L1_shape", "L2_slow_drought", "L3_heat_fatigue")}
    for k, v in holm(p).items():
        result[k]["test"]["p_holm"] = v
    result["inputs_sha256"] = {str(p_.relative_to(h.ROOT)): sha256(p_) for p_ in (h.PANEL, h.WEATHER, h.CROSSWALK, h.one_year.RAW_LOGS)} | {"inventory": sha256(inventory)}
    return result


# ---------------------------------------------------------------- report tables

def ratio(c: dict) -> str:
    return f"{c['ratio']:.2f} ({c['ci95'][0]:.2f}–{c['ci95'][1]:.2f})"


def p_text(p: float) -> str:
    return "<0.001" if p < 0.001 else f"{p:.3f}" if p < 0.01 else f"{p:.2f}"


def tests_table(r: dict) -> str:
    l1, l2, l3 = r["L1_shape"], r["L2_slow_drought"], r["L3_heat_fatigue"]
    body = [[label, ratio(c), p_text(t["p"]), p_text(t["p_holm"])] for label, c, t in (
        ("L1. Slope beyond 14 dry days against the slope from 7 to 14 (ratio of weekly ratios)", l1["after_14_minus_7_14"], l1["test"]),
        ("L2. 30 mm less rain over the previous 30 days", l2["30_mm_less"], l2["test"]),
        ("L3. Heat response per hot day in the previous 14 days", l3["interaction_per_hot_day"], l3["test"]))]
    return rows(["Test", "Rate ratio (95%)", "p", "Holm p"], body)


def shape_table(r: dict) -> str:
    l1 = r["L1_shape"]
    main = l1["main_spline_for_comparison"]
    body = [[f"{k} dry days against none", ratio(l1["against_no_dry_day"][f"{k}_days"]), ratio(main[f"{k}_dry_days_vs_0"]) if f"{k}_dry_days_vs_0" in main else "—"]
            for k in (7, 14, 21, 28)]
    body += [[f"Per week, {label}", ratio(l1["rate_ratio_per_week"][n]), "—"]
             for n, label in zip(SEGMENT_NAMES, ("days 0–7", "days 7–14", "beyond 14 days"))]
    return rows(["Logs", "Straight segments (L1)", "Main model's spline"], body)


def fatigue_table(r: dict) -> str:
    l3 = r["L3_heat_fatigue"]
    return rows(["Hot days in the previous 14 days", "Logs at 30 °C against 25 °C (95%)", "Season days with this many"],
                [[k, ratio(v), f"{l3['season_days_by_hot_days_previous_14d'].get(str(float(k)), 0)}"] for k, v in l3["30C_vs_25C_after_0_3_6_hot_days"].items()])


def spells_table(r: dict) -> str:
    body = []
    for s in r["long_spells"]["spells"]:
        weeks = s["by_week"]
        body.append([f"{s['first_day']} to {s['last_day']} ({s['longest_dry_days']} days)",
                     *[f"{weeks[w]['observed_over_fitted']:.2f}" if w in weeks else "—" for w in ("1", "2", "3", "4")]])
    pooled = r["long_spells"]["pooled_observed_over_fitted_by_week"]
    body.append(["**All of them**", *[f"**{pooled[w]:.2f}**" if w in pooled else "—" for w in ("1", "2", "3", "4")]])
    return rows(["Dry spell", "Week 1", "Week 2", "Week 3", "Day 22 on"], body)


TABLES = {"tests": tests_table, "shape": shape_table, "fatigue": fatigue_table, "spells": spells_table}


def update(text: str, result: dict) -> str:
    for name, build in TABLES.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inventory", type=Path, default=h.ROOT / "data/Berlin_trees.gpkg", help="2026 inventory")
    parser.add_argument("--report", action="store_true", help="only rewrite the report tables from result.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.report:
        (OUT / "result.json").write_text(json.dumps(run(args.inventory), indent=1) + "\n")
    report = OUT / "report.md"
    if report.exists():
        report.write_text(update(report.read_text(), json.loads((OUT / "result.json").read_text())))


if __name__ == "__main__":
    main()
