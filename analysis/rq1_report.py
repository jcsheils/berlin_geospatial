"""Draw the RQ1 heat and drought curves for output/rq1_hierarchical/report.md.

The record of the main models (results.json) gives the response at four temperatures and three dry
spells. The curves between them need the covariance of the coefficients, so `curve` fits the event
model again, stops if it does not reproduce the record, and writes the curves to curves.json:

    PYTHONPATH=src:. python -m analysis.rq1_report curve --inventory data/Berlin_trees.gpkg
    PYTHONPATH=src:. python -m analysis.rq1_report draw
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/rq1_hierarchical"
RECORD, CURVES, FIGURE = OUT / "results.json", OUT / "curves.json", OUT / "response.png"
TMAX = np.arange(12.0, 37.01, 0.5)
DRY = np.arange(0.0, 24.01, 0.5)


def curves(inventory: Path) -> dict:
    from analysis import glmm
    from analysis import rq1_hierarchical as h

    logs, trees, _ = h.street_logs(inventory)
    frame = h.region_days(logs, trees)
    weather = ["air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days"]
    frame = frame[frame[weather].notna().all(axis=1) & (frame["stock"] > 0)].reset_index(drop=True)
    spec = h.Spec(frame)
    _, fit = h.fit_model(frame, spec, "events")
    record = json.loads(RECORD.read_text())
    check(record["tmax_rate_ratio_events"], h.tmax_curve(spec, fit))
    check(record["dry_spell_rate_ratio_events"], h.dry_curve(spec, fit))

    def curve(prefix: str, values: np.ndarray, scale: float, knots: np.ndarray, center: float) -> list[dict]:
        basis = glmm.natural_spline(values / scale, knots, center=center)
        points = [h.contrast(fit, h.spline_terms(fit, prefix), row) for row in basis]
        return [{"x": float(v), "ratio": round(p["ratio"], 4), "ci95": [round(c, 4) for c in p["ci95"]]} for v, p in zip(values, points)]

    days = frame.drop_duplicates("date")
    return {
        "note": "Event model of results.json, fitted again to obtain the curve between the recorded points.",
        "tmax_c": curve("tmax", TMAX, 5, spec.tmax_knots, h.REFERENCE_TMAX / 5),
        "dry_days": curve("dry", DRY, 7, spec.dry_knots, 0.0),
        "observed_days": {"days": len(days), "tmax_range_c": [float(days["air_temperature_max_c"].min()), float(days["air_temperature_max_c"].max())],
                          "longest_dry_spell": float(days["antecedent_dry_days"].max()),
                          "days_at_or_above_c": {str(t): int((days["air_temperature_max_c"] >= t).sum()) for t in (30, 35)},
                          "days_after_at_least_dry_days": {str(t): int((days["antecedent_dry_days"] >= t).sum()) for t in (7, 14, 21)}},
    }


def check(recorded: dict, fitted: dict, tolerance: float = 1e-3) -> None:
    """The curve may be drawn only if the new fit gives the recorded ratios and intervals."""
    for key, row in recorded.items():
        for a, b in zip([row["ratio"], *row["ci95"]], [fitted[key]["ratio"], *fitted[key]["ci95"]]):
            if abs(a - b) > tolerance * a:
                raise ValueError(f"{key}: recorded {a:.4f}, fitted {b:.4f}")


def draw(result: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid, blue = "#191919", "#666666", "#d9d9d9", "#257de0"
    plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 13, "text.color": ink})
    seen = result["observed_days"]
    panels = (
        ("tmax_c", "Heat", "Maximum temperature of the day, °C", "Logs compared with a 25 °C day", (30, 35), (12, 37.6), (15, 20, 25, 30, 35)),
        ("dry_days", "Drought", "Days without rain before the day", "Logs compared with a day after rain", (7, 14, 21), (0, 24.6), (0, 7, 14, 21)),
    )
    fig, axes = plt.subplots(1, 2, figsize=(13.33, 6.2), sharey=True)
    fig.subplots_adjust(left=0.06, right=0.975, top=0.73, bottom=0.17, wspace=0.12)
    for ax, (key, title, label, unit, marks, xlim, ticks) in zip(axes, panels):
        x = [p["x"] for p in result[key]]
        ax.axhline(1, color=muted, lw=1, ls=(0, (3, 3)), zorder=2)
        ax.fill_between(x, [p["ci95"][0] for p in result[key]], [p["ci95"][1] for p in result[key]], color=blue, alpha=0.16, lw=0, zorder=1)
        ax.plot(x, [p["ratio"] for p in result[key]], color=blue, lw=2.4, zorder=3)
        for p in result[key]:
            if p["x"] in marks:
                ax.plot(p["x"], p["ratio"], "o", ms=9, color=blue, mec="white", mew=2, zorder=4)
                ax.annotate(f"{p['ratio']:.1f}×", (p["x"], p["ratio"]), xytext=(-8, 9), textcoords="offset points",
                            ha="right", fontsize=15, fontweight="bold", zorder=5)
        ax.set(xlim=xlim, ylim=(0, 5.9), yticks=range(6), xticks=ticks)
        ax.set_yticks(range(6), [f"{v}×" for v in range(6)])
        ax.set_xlabel(label, color=muted, labelpad=8)
        ax.text(0, 1.085, title, transform=ax.transAxes, fontsize=14, fontweight="bold")
        ax.text(0, 1.025, unit, transform=ax.transAxes, color=muted, fontsize=12)
        ax.grid(axis="y", color=grid, lw=0.7, zorder=0)
        ax.tick_params(length=0, colors=muted)
        ax.spines[:].set_visible(False)
    fig.text(0.02, 0.925, "Volunteers water more when it is hot and dry", fontsize=20, fontweight="bold")
    fig.text(0.02, 0.868, "Logged waterings of street trees, April–September 2020–2025. Band: 95% interval. Other weather, weekday and season held equal.",
             color=muted, fontsize=12.5)
    hot, dry = seen["days_at_or_above_c"], seen["days_after_at_least_dry_days"]
    fig.text(0.02, 0.025, f"Few days lie at the far right: {hot['35']} of {seen['days']:,} days reached 35 °C, and {dry['21']} followed 21 or more days without rain.",
             color=muted, fontsize=11.5)
    fig.savefig(path, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("curve", "draw"))
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    args = parser.parse_args()
    if args.stage == "curve":
        CURVES.write_text(json.dumps(curves(args.inventory), indent=1) + "\n")
    draw(json.loads(CURVES.read_text()), FIGURE)
