"""Write the tables of output/rq4_targeting/comparison.md and draw its figure from comparison.json.

Computes nothing new. The text around the tables is written by hand and kept as it is. Run it
after any change to comparison.json:

    PYTHONPATH=src:. python -m analysis.rq4_targeting_report
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "output/rq4_targeting/comparison.json"
REPORT = ROOT / "output/rq4_targeting/comparison.md"
FIGURE = ROOT / "output/rq4_targeting/comparison.png"

NAMES = {
    "today": "Today's pattern", "even": "Even spread", "need_first": "Need first",
    "water_nearby_first": "Water nearby first", "water_missing_first": "Water missing first",
    "equity_first": "Equity first", "combined": "Combined, equal weights",
}
ALTERNATIVES = {
    "heat_high_only": "Only high heat counts", "unstated_care_limit_10_years": "Unstated care limit is 10 years",
    "unstated_care_limit_12_years": "Unstated care limit is 12 years", "mitte_waters_to_10_years": "Mitte waters to 10 years",
    "need_is_heat_only": "Need is heat alone",
    "need_is_past_care_only": "Need is past municipal care alone",
    "need_with_drought_sensitivity": "Need also counts drought-sensitive species",
    "the_same_ungraded_species_sensitive": "The same, ungraded species count as sensitive",
    "pump_within_100_m": "Pump within 100 m",
    "pump_within_300_m": "Pump within 300 m", "unknown_pumps_work": "Pumps of unknown status work",
    "status_in_four_steps": "Social status in four steps", "logs_2025": "Logs of 2025 only",
    "watered_trees_2020_2025": "Watered trees instead of logs",
}
PANELS = (
    ("high_heat_pct", "In high-heat areas", "% of trees"), ("past_municipal_care_pct", "Past municipal care", "% of trees"),
    ("near_working_pump_pct", "Working pump within 200 m", "% of trees"),
    ("low_status_pct", "In low-status areas", "% of trees"), ("planning_areas_reached", "Planning areas reached", "areas"),
)


def whole(value: float) -> str:
    return f"{value:.0f}%"


def rows(header: list[str], body: list[list[str]]) -> str:
    return "\n".join([f"| {' | '.join(header)} |", f"| --- |{' ---: |' * (len(header) - 1)}",
                      *(f"| {' | '.join(row)} |" for row in body)])


def main_table(result: dict) -> str:
    return rows(
        ["Rule", "High-heat areas", "Past municipal care", "Working pump within 200 m", "Low-status areas",
         "Planning areas reached", "Largest district's share"],
        [[name, *(whole(result["rules"][rule][k]) for k in
                  ("high_heat_pct", "past_municipal_care_pct", "near_working_pump_pct", "low_status_pct")),
          str(result["rules"][rule]["planning_areas_reached"]), whole(result["rules"][rule]["largest_district_pct"])]
         for rule, name in NAMES.items()])


def overlap_table(result: dict) -> str:
    pairs = result["overlap"]["same_trees_pct"]
    rules = list(NAMES)
    return rows(["Same trees under", *(NAMES[r].replace(", equal weights", "") for r in rules[1:])],
                [[NAMES[a], *(whole(pairs[f"{a}|{b}"]) if f"{a}|{b}" in pairs else "" for b in rules[1:])]
                 for a in rules[:-1]])


def cost_table(result: dict) -> str:
    cost = result["cost_of_missing_water"]
    return rows(["Trees supported when a tree without a pump costs", *(f"{m}×" for m in cost)],
                [[name, *(f"{cost[m][rule]['trees']:,.0f}" for m in cost)] for rule, name in NAMES.items()])


def alternatives_table(result: dict) -> str:
    body = []
    for key, label in ALTERNATIVES.items():
        for rule, row in result["alternative_definitions"][key].items():
            body.append([f"{label}: {NAMES[rule].lower().replace(', equal weights', '')}", whole(row["support_unchanged_pct"]),
                         *(whole(row[k]) for k in ("high_heat_pct", "past_municipal_care_pct",
                                                   "near_working_pump_pct", "low_status_pct"))])
    return rows(["Changed definition and rule", "Support unchanged", "High heat", "Past care", "Pump nearby", "Low status"], body)


TABLES = {"main": main_table, "overlap": overlap_table, "cost": cost_table, "alternatives": alternatives_table}


def update(text: str, result: dict) -> str:
    for name, build in TABLES.items():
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
    rules = list(NAMES)
    fig, axes = plt.subplots(1, len(PANELS), figsize=(15, 4.9), sharey=True)
    fig.subplots_adjust(left=0.145, right=0.985, top=0.72, bottom=0.09, wspace=0.16)
    for ax, (key, title, unit) in zip(axes, PANELS):
        values = [result["rules"][r][key] for r in rules]
        top = 100 if unit != "areas" else 535
        ax.barh(range(len(rules)), values, height=0.52, color=blue, zorder=2)
        ax.axvline(result["rules"]["even"][key], color=muted, lw=1, ls=(0, (3, 3)), zorder=3)
        for y, v in enumerate(values):
            ax.text(v + top * 0.025, y, f"{v:.0f}", va="center", ha="left", color=ink, zorder=4,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
        ax.set(xlim=(0, top * 1.16), ylim=(len(rules) - 0.5, -0.5), xticks=[0, top / 2, top] if unit != "areas" else [0, 250, 500])
        ax.set_title(f"{title}\n", loc="left", fontsize=11.5, fontweight="bold", color=ink, pad=8)
        ax.text(0, 1.03, unit, transform=ax.transAxes, color=muted, fontsize=10)
        ax.grid(axis="x", color=grid, lw=0.7, zorder=0)
        ax.tick_params(length=0, colors=muted)
        ax.spines[:].set_visible(False)
    axes[0].set_yticks(range(len(rules)), [NAMES[r] for r in rules])
    axes[0].tick_params(axis="y", colors=ink, pad=8)
    fig.text(0.012, 0.93, "Every rule that fully reaches one aim falls short on another", fontsize=16, fontweight="bold")
    fig.text(0.012, 0.865, f"Who is reached when support goes to {result['budget']:,} of 48,825 street trees aged 5–19. "
                           "Dashed line: even spread.", color=muted, fontsize=11.5)
    fig.savefig(path, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    result = json.loads(RESULT.read_text())
    REPORT.write_text(update(REPORT.read_text(), result))
    draw(result, FIGURE)


if __name__ == "__main__":
    main()
