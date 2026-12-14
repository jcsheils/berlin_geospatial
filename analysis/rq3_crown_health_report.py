"""Write the crown-health results table into output/rq3_crown_health/report.md.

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


def main() -> None:
    outcome = json.loads(OUTCOME.read_text())
    REPORT.write_text(update(REPORT.read_text(), outcome))


if __name__ == "__main__":
    main()
