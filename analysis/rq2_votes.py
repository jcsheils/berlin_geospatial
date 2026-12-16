"""RQ2: is logged care reached differently where turnout is low, or where a party wins many votes?

Exploratory, 16 December 2026. Adds the planning-area turnout and second-vote shares of the
2026 state election (analysis/turnout_crosswalk.py) to the reach comparison of
analysis/rq2_reach.py, with its population, measure, reading rule and bootstrap unchanged.

Population  Street trees aged 5-19 in each season 2020-2025 (as in the reach comparison), in planning
            areas with a usable turnout (at least 300 eligible voters).
Groups      Fifths of planning areas by turnout, and by the share of each of the five parties above 5%
            citywide (Die Linke, CDU, AfD, Greens, SPD).
Contrasts   Lowest against highest turnout fifth; highest against lowest fifth of each party's share.
            Between 0.80 and 1.25 counts as about equal; a reading needs the whole 95% interval.
Adjusted    The reach model (heat, municipal care, pump, status, density, residents per tree, age,
            season, district) with one new group added at a time.
Together    Added after the first run: turnout and the Greens' share in one adjusted model, because
            they go together across areas and both stood out.
Check       The reach contrasts are recomputed first and the run stops if one differs from the archive.
Reading     Places, not volunteers: an area's turnout or vote says nothing about who waters there.

    PYTHONPATH=src:. python -m analysis.rq2_votes --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from analysis import rq2_care_limit as limit_test
from analysis import rq2_reach as reach
from analysis import turnout_crosswalk as election
from analysis.build_feedback_benchmarks import ROOT, sha256

OUT = ROOT / "output/rq2_votes"
ARCHIVE = ROOT / "output/rq2_reach/result.json"
AREAS = ROOT / "data/processed/turnout_2026/planning_areas.csv"
PARTIES = list(election.PARTIES.values())
LABELS = {"turnout": "Turnout", **{f"share_{p}": f"{election.PARTY_NAMES[p]} share" for p in PARTIES}}
CONTRASTS = {  # name: (column, group asked about, compared with); fifth 1 is the lowest
    "lowest_turnout_fifth": ("turnout", "1", "5"),
    **{f"most_{p}_votes_fifth": (f"share_{p}", "5", "1") for p in PARTIES},
}
BASE = {"turnout": "5", **{f"share_{p}": "1" for p in PARTIES}}


# ---------------------------------------------------------------- groups

def area_table(trees: pd.DataFrame, path: Path = AREAS) -> pd.DataFrame:
    """Planning areas of the reach comparison with a usable turnout, their election figures and fifths."""
    table = pd.read_csv(path, dtype={"plr_id": str}).set_index("plr_id")
    used = trees.loc[trees["density"].notna(), "plr_id"].unique()
    table = table.loc[table.index.intersection(used)]
    table = table[~table["small"].astype(bool)].copy()
    for column in LABELS:
        table[f"{column}_fifth"] = reach.fifths(table[column])
    return table


def add_groups(rows: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    fifths = table[[f"{c}_fifth" for c in LABELS]].rename(columns=lambda c: c.removesuffix("_fifth"))
    return rows.drop(columns=[c for c in LABELS if c in rows]).join(fifths, on="plr_id")


def reproduce(rows: pd.DataFrame, archive: Path = ARCHIVE) -> dict:
    """The reach contrasts, recomputed: the rows must be the ones the reach comparison used."""
    archived = json.loads(archive.read_text())
    if len(rows) != archived["population"]["tree_seasons"]:
        raise SystemExit(f"{len(rows)} tree-seasons, the reach comparison had {archived['population']['tree_seasons']}")
    for name, contrast in reach.CONTRASTS.items():
        again = reach.ratio(rows, *contrast)
        if again != archived["contrasts"][name]:
            raise SystemExit(f"Reach contrast {name} differs from the archive: {again} against {archived['contrasts'][name]}")
    return {"tree_seasons": len(rows), "reach_contrasts_reproduced": len(reach.CONTRASTS)}


def rank(a: pd.Series, b: pd.Series) -> float:
    both = pd.concat([a, b], axis=1).dropna()
    return round(float(both.iloc[:, 0].rank().corr(both.iloc[:, 1].rank())), 2)


def correlations(table: pd.DataFrame) -> dict:
    """How the new groups line up with the reach comparison's own groups, across planning areas."""
    km2 = gpd.read_file(election.LOR).set_index("plr_id").area / 1e6
    density = table["residents_2024"] / km2.reindex(table.index)
    status = table["status_index"].where(table["status_index"] > 0)  # 1 high ... 4 very low
    return {c: {"density": rank(table[c], density), "lower_status": rank(table[c], status),
                "turnout": rank(table[c], table["turnout"])} for c in LABELS}


def adjusted_with(rows: pd.DataFrame, column: str, reps: int) -> dict:
    data = rows.dropna(subset=[column])
    fit = reach.adjusted(data, reps, columns=[*reach.ADJUSTED_COLUMNS, column], base={**reach.ADJUSTED_BASE, column: BASE[column]})
    own = {k.split(": ")[1]: v for k, v in fit["ratios"].items() if k.startswith(f"{column}: ")}
    return {"compared_with": BASE[column], "tree_seasons": len(data), "ratios": own, "other_groups": {
        k: v for k, v in fit["ratios"].items() if not k.startswith(f"{column}: ")}}


def adjusted_together(rows: pd.DataFrame, columns: list[str], reps: int) -> dict:
    data = rows.dropna(subset=columns)
    fit = reach.adjusted(data, reps, columns=[*reach.ADJUSTED_COLUMNS, *columns],
                         base={**reach.ADJUSTED_BASE, **{c: BASE[c] for c in columns}})
    return {"note": "Added after the first run.", "columns": columns, "tree_seasons": len(data),
            "ratios": {c: {k.split(": ")[1]: v for k, v in fit["ratios"].items() if k.startswith(f"{c}: ")} for c in columns},
            "other_groups": {k: v for k, v in fit["ratios"].items() if not k.startswith(tuple(f"{c}: " for c in columns))}}


def draw(result: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid, blue = "#191919", "#666666", "#e6e6e6", "#257de0"
    plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 10, "text.color": ink})
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.6), sharey=True)
    top = max(g["reached_pct"] for groups in result["groups"].values() for g in groups)
    for ax, (column, groups) in zip(axes.flat, result["groups"].items()):
        by = {g["group"]: g["reached_pct"] for g in groups}
        values = [by[f] for f in "12345"]
        ax.bar(range(5), values, width=0.62, color=blue, zorder=2)
        for i in (0, 4):
            ax.text(i, values[i] + top * 0.02, f"{values[i]:.1f}%", ha="center", va="bottom", fontsize=9, color=ink)
        ax.set_title(LABELS[column], loc="left", fontsize=11, fontweight="bold", color=ink)
        ax.set_xticks(range(5), ["lowest", "2", "3", "4", "highest"], color=muted, fontsize=9)
        ax.tick_params(axis="y", colors=muted, labelsize=9, length=0)
        ax.tick_params(axis="x", length=0)
        ax.grid(axis="y", color=grid, lw=0.7, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color("#b3b3b3")
        ax.set_ylim(0, top * 1.15)
    for ax in axes[:, 0]:
        ax.set_ylabel("Reached in a season (%)", color=muted, fontsize=9.5)
    fig.suptitle("Young street trees reached by logged care, by fifth of planning areas", x=0.012, ha="left", fontsize=13.5,
                 fontweight="bold", color=ink)
    fig.text(0.012, 0.915, "Street trees aged 5–19, seasons 2020–2025. Turnout and second votes of the 2026 state election. "
                           "Raw shares; places, not volunteers.", fontsize=9.5, color=muted)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.84, bottom=0.07, hspace=0.45, wspace=0.12)
    fig.savefig(path, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(fig)


# ---------------------------------------------------------------- run

def run(inventory: Path, reps: int = reach.REPS, design_only: bool = False) -> dict:
    trees, care = reach.tree_table(inventory), limit_test.season_care()
    rows = reach.season_rows(trees, care)
    check = reproduce(rows)
    table = area_table(trees)
    rows = add_groups(rows, table)
    detectable = {name: reach.detectable_ratio(rows.dropna(subset=[c[0]]), *c) for name, c in CONTRASTS.items()}
    areas = {"planning_areas": len(table), "tree_seasons_with_turnout": int(rows["turnout"].notna().sum()),
             "fifth_cuts": {c: [round(float(v), 4) for v in table[c].quantile([0.2, 0.4, 0.6, 0.8])] for c in LABELS}}
    if design_only:
        return {"stage": "design: group sizes and detectable ratios; reach by turnout and votes not read (the archived reach contrasts are recomputed as a check)", "check": check, "areas": areas,
                "detectable_ratio": detectable}
    return {
        "note": "Exploratory. Logged platform care only; turnout and votes describe places, not volunteers.",
        "check": check,
        "areas": areas,
        "equal_band": list(reach.EQUAL),
        "detectable_ratio": detectable,
        "correlations": correlations(table),
        "groups": {c: reach.shares(rows, c) for c in LABELS},
        "contrasts": {name: reach.ratio(rows, *c) for name, c in CONTRASTS.items()},
        "contrasts_regular_care": {name: reach.ratio(rows, *c, outcome="three_days") for name, c in CONTRASTS.items()},
        "contrasts_2025": {name: reach.ratio(rows[rows["year"] == 2025], *c) for name, c in CONTRASTS.items()},
        "adjusted": {c: adjusted_with(rows, c, reps) for c in LABELS},
        "adjusted_together": adjusted_together(rows, ["turnout", "share_gruene"], reps),
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (AREAS, ARCHIVE, election.LOR)}
        | {"raw_logs": sha256(limit_test.one_year.RAW_LOGS), "inventory": sha256(inventory)},
    }


# ---------------------------------------------------------------- report

def interval(ci: list[float]) -> str:
    return f"{ci[0]:.2f}–{ci[1]:.2f}"


def rows_md(header: list[str], body: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in r) + " |" for r in body])


def contrast_label(name: str) -> str:
    column = CONTRASTS[name][0]
    return "Lowest turnout fifth against highest" if column == "turnout" else f"Most {LABELS[column].removesuffix(' share')} votes: top fifth against bottom"


def contrasts_table(r: dict) -> str:
    body = []
    for name, c in r["contrasts"].items():
        column = CONTRASTS[name][0]
        a = r["adjusted"][column]["ratios"][CONTRASTS[name][1]]
        body.append([contrast_label(name), f"{c['reached_pct'][0]:.2f}% / {c['reached_pct'][1]:.2f}%", f"{c['ratio']:.2f} ({interval(c['ci95'])})",
                     c["reading"], f"{a['ratio']:.2f} ({interval(a['ci95'])})", a["reading"], f"{r['detectable_ratio'][name]:.2f}"])
    return rows_md(["Contrast", "Reached in a season", "Ratio (95%)", "Reading", "Adjusted ratio (95%)", "Adjusted reading", "Detectable"], body)


def checks_table(r: dict) -> str:
    body = []
    for name, c in r["contrasts"].items():
        regular, recent = r["contrasts_regular_care"][name], r["contrasts_2025"][name]
        body.append([contrast_label(name), f"{regular['ratio']:.2f} ({interval(regular['ci95'])})", regular["reading"],
                     f"{recent['ratio']:.2f} ({interval(recent['ci95'])})", recent["reading"]])
    return rows_md(["Contrast", "Regular care (3+ log days)", "Reading", "2025 only", "Reading"], body)


def fifths_table(r: dict) -> str:
    body = []
    for column, groups in r["groups"].items():
        by = {g["group"]: g for g in groups}
        body.append([LABELS[column], *[f"{by[f]['reached_pct']:.2f}%" for f in "12345"]])
    return rows_md(["Fifth of planning areas (1 = lowest)", "1", "2", "3", "4", "5"], body)


def correlations_table(r: dict) -> str:
    return rows_md(["Across planning areas", "Population density", "Lower social status", "Turnout"],
                   [[LABELS[c], f"{v['density']:+.2f}", f"{v['lower_status']:+.2f}", "" if c == "turnout" else f"{v['turnout']:+.2f}"]
                    for c, v in r["correlations"].items()])


def together_table(r: dict) -> str:
    j, body = r["adjusted_together"], []
    for column, label in (("turnout", "Lowest turnout fifth against highest"), ("share_gruene", "Most Greens votes: top fifth against bottom")):
        asked = CONTRASTS["lowest_turnout_fifth" if column == "turnout" else "most_gruene_votes_fifth"][1]
        alone, both = r["adjusted"][column]["ratios"][asked], j["ratios"][column][asked]
        body.append([label, f"{alone['ratio']:.2f} ({interval(alone['ci95'])})", f"{both['ratio']:.2f} ({interval(both['ci95'])})", both["reading"]])
    status = j["other_groups"]["status: low"]
    body.append(["Low status against medium or high", "", f"{status['ratio']:.2f} ({interval(status['ci95'])})", status["reading"]])
    return rows_md(["Adjusted ratio", "Alone (95%)", "Together (95%)", "Reading"], body)


REPORT_TABLES = {"together": together_table, "contrasts": contrasts_table, "checks": checks_table, "fifths": fifths_table, "correlations": correlations_table}


def update(text: str, result: dict) -> str:
    for name, build in REPORT_TABLES.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg")
    parser.add_argument("--design-only", action="store_true", help="group sizes and detectable ratios only; writes design.json")
    parser.add_argument("--report", action="store_true", help="only rewrite the report tables from result.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.report:
        result = run(args.inventory, design_only=args.design_only)
        target = OUT / ("design.json" if args.design_only else "result.json")
        target.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
        if args.design_only:
            return
        draw(result, OUT / "reach_by_fifth.png")
    report = OUT / "report.md"
    if report.exists():
        report.write_text(update(report.read_text(), json.loads((OUT / "result.json").read_text())))


if __name__ == "__main__":
    main()
