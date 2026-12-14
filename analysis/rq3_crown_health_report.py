"""Write the crown-health results table into output/rq3_crown_health/report.md and draw its figure.

Reads outcome.json only; computes nothing new. The text around the table is written by hand
and kept as it is. Run it after any change to outcome.json:

    python -m analysis.rq3_crown_health_report
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTCOME = ROOT / "output/rq3_crown_health/outcome.json"
REPORT = ROOT / "output/rq3_crown_health/report.md"
FIGURE = ROOT / "output/rq3_crown_health/comparisons.png"
START = "<!-- results table: written by analysis/rq3_crown_health_report.py -->"
END = "<!-- end of results table -->"

# Plain-language name of every comparison in outcome.json, in the plan's order.
ROWS = (
    ("primary", "**Primary.** Trend over levels of care, 2 m disc"),
    ("placebo_2015_2020", "**Check.** Change before the platform, 2015–2020, trees planted by 2014"),
    ("older_16_40", "**Check.** Older trees, aged 16–40"),
    ("primary_minus_placebo", "**Check.** Primary minus 2015–2020, trees in both"),
    ("s1_1m_circle", "S1. Crown core, 1 m disc"),
    ("s2_3m_circle", "S2. Wider disc, 3 m"),
    ("s3_occasional", "S3. Occasional care only"),
    ("s3_repeated", "S3. Repeated care only"),
    ("s3_sustained", "S3. Sustained care only"),
    ("s4_any_log", "S4. Any log"),
    ("s5_500_l_or_more", "S5. 500 L or more in a season"),
    ("s6_logs_in_dry_2022", "S6. Logs in the dry 2022 season"),
    ("s7_with_trees_watered_before_2020", "S7. Trees watered before the 2020 flight added"),
    ("s8_exact_matching", "S8. Exact matching, any log"),
    ("s9_adjusted_level", "S9. 2025 greenness adjusted for 2020 greenness"),
    ("s10_canopy_fraction", "S10. Canopy fraction (a share, not NDVI)"),
    ("s11_disc_mean_ndvi", "S11. Mean NDVI of the whole disc"),
    ("s12_minus_background_ring", "S12. Minus the change in the 3–5 m ring"),
    ("s13_stable_surface_covariate", "S13. Adjusted for the shift of roofs and paving"),
    ("s14_without_shaded_discs", "S14. Without shaded discs"),
    ("s15_planted_by_2014", "S15. Trees planted by 2014"),
    ("s16_2020_2023_green_share", "S16. Green share 2020–2023 (a share, not NDVI)"),
)

# Short names for the figure, grouped by what each comparison varies.
FIGURE_ROWS = (
    ("Main comparison", (("primary", "Sustained care against none"),)),
    ("Where no gain is expected", (("placebo_2015_2020", "Before the platform, 2015–2020"), ("older_16_40", "Older trees, aged 16–40"))),
    ("Another way to measure the crown", (
        ("s1_1m_circle", "Crown core, 1 m"), ("s2_3m_circle", "Wider circle, 3 m"), ("s11_disc_mean_ndvi", "Whole circle, all pixels"),
        ("s14_without_shaded_discs", "Without shaded trees"))),
    ("Another adjustment", (
        ("primary_minus_placebo", "Minus the change 2015–2020"), ("s9_adjusted_level", "Adjusted for greenness in 2020"),
        ("s12_minus_background_ring", "Minus the surroundings"), ("s13_stable_surface_covariate", "Adjusted for roofs and paving"))),
    ("Another amount of care", (
        ("s3_occasional", "Occasional care only"), ("s3_repeated", "Repeated care only"), ("s3_sustained", "Sustained care only"),
        ("s4_any_log", "Any log"), ("s8_exact_matching", "Any log, exact matching"), ("s5_500_l_or_more", "500 L or more in a season"),
        ("s6_logs_in_dry_2022", "Logs in the dry 2022 season"))),
    ("Another set of trees", (("s7_with_trees_watered_before_2020", "With trees watered before 2020"), ("s15_planted_by_2014", "Planted by 2014"))),
)
SHARE_ROWS = (("s10_canopy_fraction", "Green share, infrared images"), ("s16_2020_2023_green_share", "Green share, colour images 2020–2023"))


def signed(value: float) -> str:
    return f"{value:+.4f}".replace("-", "−")


def comparisons(outcome: dict) -> dict:
    return {"primary": outcome["primary"], **outcome["secondary"]}


def table(outcome: dict) -> str:
    results = comparisons(outcome)
    named = [key for key, _ in ROWS]
    missing = sorted(set(results) ^ set(named))
    if missing:
        raise ValueError(f"The table and outcome.json list different comparisons: {missing}")
    lines = [
        "| Comparison | Trees with care | Difference | 95% interval | Interval includes zero |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for key, label in ROWS:
        row = results[key]
        low, high = row["ci95_bootstrap"]
        lines.append(
            f"| {label} | {row['treated']:,} | {signed(row['difference'])} | "
            f"{signed(low)} to {signed(high)} | {'yes' if low <= 0 <= high else '**no**'} |"
        )
    return "\n".join(lines)


def update(text: str, outcome: dict) -> str:
    head, rest = text.split(START)
    _, tail = rest.split(END)
    return f"{head}{START}\n{table(outcome)}\n{END}{tail}"


def draw(outcome: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid, blue, grey = "#191919", "#666666", "#d9d9d9", "#257de0", "#7d8791"
    plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": ink})
    results = comparisons(outcome)
    shown = [key for _, rows in FIGURE_ROWS for key, _ in rows] + [key for key, _ in SHARE_ROWS]
    if sorted(shown) != sorted(results):
        raise ValueError("The figure must show every comparison exactly once")
    clear = [key for key in shown if results[key]["ci95_bootstrap"][0] > 0 or results[key]["ci95_bootstrap"][1] < 0]
    lines = sum(len(rows) + 1.25 for _, rows in FIGURE_ROWS)
    fig, (top, low) = plt.subplots(2, 1, figsize=(13.33, 8.6), height_ratios=(lines, 3.4))
    fig.subplots_adjust(left=0.27, right=0.89, top=0.865, bottom=0.075, hspace=0.12)

    def row(ax, y: float, key: str, label: str) -> None:
        estimate, (a, b) = results[key]["difference"], results[key]["ci95_bootstrap"]
        main = key == "primary"
        color = blue if main else grey
        ax.plot([a, b], [y, y], color=color, lw=3.2 if main else 2, solid_capstyle="round", zorder=3)
        ax.plot(estimate, y, "o", ms=10 if main else 7.5, color=color, mec="white", mew=1.6, zorder=4)
        weight = "bold" if main else "normal"
        ax.text(-0.012, y, label, transform=ax.get_yaxis_transform(), ha="right", va="center", fontweight=weight)
        ax.text(1.012, y, signed(estimate), transform=ax.get_yaxis_transform(), ha="left", va="center", fontweight=weight)

    def heading(ax, y: float, label: str) -> None:
        ax.text(-0.335, y, label, transform=ax.get_yaxis_transform(), ha="left", va="center", color=muted, fontsize=10.5)

    y = 0.0
    for title, rows in FIGURE_ROWS:
        heading(top, y, title)
        y += 1
        for key, label in rows:
            row(top, y, key, label)
            y += 1
        y += 0.25
    top.set(ylim=(y - 0.5, -0.7), xlim=(-0.0135, 0.0275), xticks=[-0.01, 0, 0.01, 0.02])
    top.set_xticks([-0.01, 0, 0.01, 0.02], ["−0.01", "0", "+0.01", "+0.02 NDVI"])
    heading(low, 0, "Green share of the circle, not NDVI")
    for i, (key, label) in enumerate(SHARE_ROWS, 1):
        row(low, i, key, label)
    low.set(ylim=(2.6, -0.6), xlim=(-0.0135 * 1.35, 0.0275 * 1.35))
    low.set_xticks([-0.01, 0, 0.01, 0.02, 0.03], ["−0.01", "0", "+0.01", "+0.02", "+0.03 share"])
    for ax in (top, low):
        ax.axvline(0, color=ink, lw=1.1, zorder=2)
        ax.grid(axis="x", color=grid, lw=0.7, zorder=0)
        ax.set_yticks([])
        ax.tick_params(length=0, colors=muted)
        ax.spines[:].set_visible(False)
    fig.text(0.02, 0.953, f"Crown health is inconclusive: {len(shown) - len(clear)} of {len(shown)} intervals include no difference", fontsize=19, fontweight="bold")
    fig.text(0.02, 0.914, "Change in crown greenness of watered against never-watered young street trees, August 2020 to August 2025 unless the row gives other years. "
                          "Lines: 95% intervals. The comparisons share trees.", color=muted, fontsize=11.5)
    fig.savefig(path, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    outcome = json.loads(OUTCOME.read_text())
    REPORT.write_text(update(REPORT.read_text(), outcome))
    draw(outcome, FIGURE)


if __name__ == "__main__":
    main()
