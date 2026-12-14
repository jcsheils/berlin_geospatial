"""Write the tables of the two RQ2 reports and draw the reach figure from the recorded results.

Computes nothing new. The text around the tables is written by hand and kept as it is:

    PYTHONPATH=src:. python -m analysis.rq2_report
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REACH = ROOT / "output/rq2_reach"
LIMIT = ROOT / "output/rq2_care_limit"

CONTRASTS = {
    "high_heat": "High-heat against low-heat areas", "no_pump_nearby": "No working pump within 200 m against one",
    "municipal_watering_ended": "Municipal watering ended against still running",
    "low_status": "Low-status areas against the rest", "least_dense_fifth": "Least dense fifth against densest",
    "fewest_residents_per_tree": "Fewest residents per street tree against most",
}
ADJUSTED = {
    "pump: none within 200 m": "No working pump within 200 m", "heat: high": "High heat against low", "status: low": "Low status against the rest",
    "density: 1": "Least dense fifth against densest", "care: ended": "Municipal watering ended against still running",
}


def rows(header: list[str], body: list[list[str]]) -> str:
    return "\n".join([f"| {' | '.join(header)} |", f"| --- |{' ---: |' * (len(header) - 1)}", *(f"| {' | '.join(r)} |" for r in body)])


def signed(value: float) -> str:
    return f"{value:+.2f}".replace("-", "−")


def span(ci: list[float]) -> str:
    return f"{ci[0]:.2f} to {ci[1]:.2f}".replace("-", "−")


def contrast_table(r: dict) -> str:
    return rows(["Comparison", "Reached a season", "Ratio (95% interval)", "Smallest detectable ratio", "Reading"],
                [[label, f"{c['reached_pct'][0]:.1f}% against {c['reached_pct'][1]:.1f}%", f"{c['ratio']:.2f} ({span(c['ci95'])})",
                  f"{r['detectable_ratio'][key]:.1f}×", c["reading"]]
                 for key, label in CONTRASTS.items() for c in [r["contrasts"][key]]])


def adjusted_table(r: dict) -> str:
    return rows(["Comparison, all else in the model equal", "Ratio (95% interval)", "Reading"],
                [[label, f"{v['ratio']:.2f} ({span(v['ci95'])})", v["reading"]] for key, label in ADJUSTED.items() for v in [r["adjusted"]["ratios"][key]]])


def pump_table(r: dict) -> str:
    checks = r["pump_checks"]
    labels = {
        "same_planning_area": "No working pump against one, same planning area",
        "any_mapped_pump_same_planning_area": "No pump of any status against one, same planning area",
        "only_broken_against_working_same_planning_area": "Only a broken or locked pump against a working one, same planning area",
        "only_broken_against_none_same_planning_area": "Only a broken or locked pump against none, same planning area",
    }
    return rows(["Check", "Planning areas with both", "Ratio (95% interval)", "Reading"],
                [[label, str(checks[k]["planning_areas_with_both"]), f"{checks[k]['ratio']:.2f} ({span(checks[k]['ci95'])})", checks[k]["reading"]]
                 for k, label in labels.items()])


def need_table(r: dict) -> str:
    cell = {(x["heat"], x["pump"]): x for x in r["need_and_water"]}
    return rows(["Heat of the area", "Pump within 200 m", "No pump within 200 m"],
                [[h.capitalize(), *(f"{cell[h, p]['reached_pct']:.1f}%" for p in ("within 200 m", "none within 200 m"))] for h in ("high", "medium", "low")])


def profile_table(r: dict) -> str:
    names = {"all": "All young street trees", "watered_at_least_once": "Watered at least once", "watered_in_two_or_more_seasons": "Watered in two or more seasons",
             "regular_in_a_season": "Three or more log days in a season"}
    keys = ("high_heat_pct", "municipal_watering_ended_pct", "near_working_pump_pct", "low_status_pct")
    return rows(["Trees aged 5–19 in 2026", "Trees", "High heat", "Municipal watering ended", "Pump within 200 m", "Low status"],
                [[label, f"{v['trees']:,}", *(f"{v[k]:.0f}%" for k in keys)] for key, label in names.items() for v in [r["watered_young_trees"][key]]])


def around_table(r: dict) -> str:
    def when(i: int) -> str:
        return "Last year of municipal watering" if i == 0 else f"{abs(i)} year{'s' if abs(i) > 1 else ''} {'before' if i < 0 else 'after'}"
    return rows(["Season", "Trees and seasons", "Any log", "Three or more log days", "Litres per 100 trees"],
                [[when(x["years_past_limit"]), f"{x['tree_seasons']:,}", f"{x['watered_pct']:.1f}%", f"{x['three_days_pct']:.1f}%", f"{x['litres_per_100_trees']:,}"]
                 for x in r["around_the_limit"]])


def limit_table(r: dict) -> str:
    main, early, wide, checks = r["main"], r["placebo_two_years_earlier"], r["all_limits"]["any_log"], r["all_limits_checks"]
    return rows(["Estimate", "Change when municipal watering stops", "95% interval"], [
        ["**Main:** stop at 10 against go on to 12 years", f"{signed(main['estimate'])} points", span(main["ci95"])],
        ["Same comparison two years earlier (placebo)", f"{signed(early['estimate'])} points", span(early["ci95"])],
        ["All ten stated limits", f"{signed(wide['estimate'])} points", span(wide["ci95"])],
        ["All ten limits, as a ratio (added)", f"{checks['ratio']['estimate']:.2f}×", span(checks["ratio"]["ci95"])],
        ["False limits three years early (added)", f"{signed(checks['false_limit_three_years_early']['linear_pp'])} points; {checks['false_limit_three_years_early']['ratio']:.2f}×", "not computed"],
    ])


REACH_TABLES = {"contrasts": contrast_table, "adjusted": adjusted_table, "pumps": pump_table, "need": need_table, "profile": profile_table}
LIMIT_TABLES = {"around": around_table, "limit": limit_table}


def fill(text: str, tables: dict, result: dict) -> str:
    """Replace every table between its markers and leave the rest of the text alone."""
    for name, build in tables.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


def draw(result: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid, blue = "#191919", "#666666", "#d9d9d9", "#257de0"
    plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": ink})
    panels = (
        ("Nearest working pump", "band", [("0-100 m", "0–100 m"), ("100-200 m", "100–200 m"), ("200-300 m", "200–300 m"), ("300-500 m", "300–500 m"), ("over 500 m", "Over 500 m")]),
        ("Heat of the area", "heat", [("high", "High"), ("medium", "Medium"), ("low", "Low")]),
        ("Residents per km²", "density", [("5", "Densest fifth"), ("4", "Fourth"), ("3", "Third"), ("2", "Second"), ("1", "Least dense")]),
        ("Social status of the area", "status", [("low", "Low"), ("medium or high", "Medium or high")]),
    )
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.4))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.70, bottom=0.08, wspace=0.55)
    for ax, (title, column, levels) in zip(axes, panels):
        value = {x["group"]: x["reached_pct"] for x in result["groups"][column]}
        for y, (key, _) in enumerate(levels):
            ax.barh(y, value[key], height=0.52, color=blue, zorder=2)
            ax.text(value[key] + 0.1, y, f"{value[key]:.1f}", va="center", color=ink, zorder=3,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
        ax.set(xlim=(0, 5.3), ylim=(4.5, -0.5), xticks=[0, 2, 4])
        ax.set_yticks(range(len(levels)), [label for _, label in levels])
        ax.set_title(title, loc="left", fontsize=11.5, fontweight="bold", color=ink, pad=10)
        ax.grid(axis="x", color=grid, lw=0.7, zorder=0)
        ax.tick_params(length=0, colors=muted)
        ax.tick_params(axis="y", colors=ink, pad=6)
        ax.spines[:].set_visible(False)
    fig.text(0.012, 0.92, "Volunteers reach trees near working pumps, in dense and hot areas", fontsize=16, fontweight="bold")
    fig.text(0.012, 0.85, "Young street trees (5–19 years) with at least one logged watering a season, %, April–September 2020–2025. "
                          f"All: {result['population']['reached_pct']:.1f}%.", color=muted, fontsize=11.5)
    fig.savefig(path, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    reach = json.loads((REACH / "result.json").read_text())
    limit = json.loads((LIMIT / "result.json").read_text())
    for path, tables, result in ((REACH / "report.md", REACH_TABLES, reach), (LIMIT / "report.md", LIMIT_TABLES, limit)):
        path.write_text(fill(path.read_text(), tables, result))
    draw(reach, REACH / "reach.png")


if __name__ == "__main__":
    main()
