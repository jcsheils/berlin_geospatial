"""RQ2 input: carry the 2026 state-election turnout from precincts to the 542 planning areas.

Descriptive; no watering is read. The November design adds turnout to the reach comparison; that
comparison is a later step. Inference stays at planning-area level.

Election      Berlin state election of 20 September 2026, final result, second-vote sheet: 2,542
              polling precincts and 1,572 postal districts (data/raw/elections_2026).
Postal votes  Counted by postal district only. Each district's voters are shared among its polling
              precincts in proportion to the voters issued a postal ballot there (A2), or to the
              eligible voters where nobody in the district was.
Weights       Inhabited statistical blocks are cut along precinct boundaries. Each piece weighs its
              area times the residents per inhabited m2 of its planning area (MSS 2025 residents,
              31 December 2024). A precinct's eligible voters and voters go to planning areas in
              proportion to these weights. Links under 0.1% of a precinct's weight are boundary
              slivers and are dropped.
Votes         Second votes of the five parties above 5% citywide (Die Linke, CDU, AfD, Greens, SPD) and
              all others, shared and carried over like voters; shares are of valid votes.
Turnout       Allocated voters over allocated eligible voters. Areas with fewer than 300 allocated
              eligible voters are flagged as small and left out of the summaries.
Checks        Totals kept; how precincts nest in planning areas; eligible voters per resident;
              turnout by social status; four variants (inhabited area only, resident classes,
              whole precincts to their main area, postal votes shared by eligible voters).

    PYTHONPATH=src:. python -m analysis.turnout_crosswalk
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from analysis.build_feedback_benchmarks import ROOT, sha256

RAW = ROOT / "data/raw/elections_2026"
WORKBOOK = RAW / "DL_BE_AGHBVV2026.xlsx"
LOR = ROOT / "data/spatial/lor_planungsraeume_2021.gpkg"
EQUITY = ROOT / "data/spatial/lor_equity_environment_2024.gpkg"
TABLES = ROOT / "data/processed/turnout_2026"
OUT = ROOT / "output/turnout_crosswalk"
CRS = "EPSG:25833"

SLIVER = 0.001  # links carrying less of a precinct's weight are boundary noise
SMALL = 300  # allocated eligible voters below which an area's turnout is not summarised
WHOLE = 0.99  # a precinct counts as lying in one area when that area holds this share of its weight
UNINHABITED = "unbewohnt"
CLASS = {  # resident classes of the block layer and the count each stands for in the class variant
    "1-9 Einwohner": 5,
    "10-99 Einwohner": 55,
    "100-999 Einwohner": 550,
    "mehr als 1.000 Einwohner": 1500,
}
STATUS = {1: "high", 2: "medium", 3: "low", 4: "very low"}
PARTIES = {"Die Linke": "linke", "CDU": "cdu", "AfD": "afd", "GRÜNE": "gruene", "SPD": "spd"}  # over 5% of second votes
VOTES = ["valid", *PARTIES.values(), "other"]
PARTY_NAMES = {**{code: name for name, code in PARTIES.items()}, "gruene": "Greens", "other": "Other parties"}
NUMBERS = {
    "Wahlberechtigte insgesamt": "eligible",
    "Wahlberechtigte A1": "a1",
    "Wahlberechtigte A2": "a2",
    "Wahlberechtigte A3": "a3",
    "Wählende": "voters",
    "Wählende B1": "b1",
}
VARIANTS = {
    "area": "Inhabited area only, no residents",
    "class": "Resident classes of the blocks (5, 55, 550, 1,500)",
    "whole": "Each precinct wholly to its main planning area",
    "postal_by_eligible": "Postal votes shared by eligible voters, not postal ballots",
}


# ---------------------------------------------------------------- workbook

SHEET = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELATION = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def column(ref: str) -> int:
    n = 0
    for letter in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(letter) - 64
    return n - 1


def text_of(node: ET.Element) -> str:
    return "".join(t.text or "" for t in node.iter(f"{{{SHEET}}}t"))


def read_workbook(path: Path) -> dict[str, list[list[str | None]]]:
    """Cell values of every sheet as strings, with no dependency beyond the standard library."""
    with zipfile.ZipFile(path) as book:
        names = book.namelist()
        shared = [text_of(si) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in names else []
        targets = {r.get("Id"): r.get("Target") for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        sheets = {}
        for sheet in ET.fromstring(book.read("xl/workbook.xml")).find(f"{{{SHEET}}}sheets"):
            part = targets[sheet.get(f"{{{RELATION}}}id")].lstrip("/")
            part = part if part.startswith("xl/") else f"xl/{part}"
            rows = []
            for row in ET.fromstring(book.read(part)).iter(f"{{{SHEET}}}row"):
                cells = {}
                for cell in row.findall(f"{{{SHEET}}}c"):
                    value, kind = cell.find(f"{{{SHEET}}}v"), cell.get("t")
                    if kind == "inlineStr":
                        cells[column(cell.get("r"))] = text_of(cell)
                    elif value is not None:
                        cells[column(cell.get("r"))] = shared[int(value.text)] if kind == "s" else value.text
                rows.append([cells.get(i) for i in range(max(cells) + 1)] if cells else [])
            sheets[sheet.get("name")] = rows
    return sheets


def sheet_frame(rows: list[list[str | None]]) -> pd.DataFrame:
    header = [re.sub(r"-?\n", "", c) for c in rows[0]]
    body = [r + [None] * (len(header) - len(r)) for r in rows[1:] if any(r)]
    return pd.DataFrame([r[: len(header)] for r in body], columns=header)


def results(path: Path = WORKBOOK) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Polling precincts (uwb) and postal districts (bwb) of the state election."""
    book = read_workbook(path)
    first, second = sheet_frame(book["AGH_W1"]), sheet_frame(book["AGH_W2"])
    keys = ["Adresse", *NUMBERS]
    if not first[keys].reset_index(drop=True).equals(second[keys].reset_index(drop=True)):
        raise SystemExit("The first- and second-vote sheets disagree on eligible voters or voters.")
    parties = list(second.columns[list(second.columns).index("Ungültige Stimmen") + 1:])
    counts = second[["Gültige Stimmen", *parties]].apply(pd.to_numeric).fillna(0).astype(int)
    if not counts[parties].sum(axis=1).equals(counts["Gültige Stimmen"]):
        raise SystemExit("Party votes do not add up to valid votes.")
    frame = second[[c for c in second.columns if c not in counts.columns]].join(counts)
    frame = frame.rename(columns={**NUMBERS, "Gültige Stimmen": "valid", **PARTIES})
    for name in NUMBERS.values():
        frame[name] = pd.to_numeric(frame[name]).astype(int)
    frame["other"] = frame["valid"] - frame[list(PARTIES.values())].sum(axis=1)
    frame["bwb"] = frame["Bezirksnummer"] + frame["Briefwahlbezirk"]
    if set(frame["Wahlbezirksart"]) != {"W", "B"}:
        raise SystemExit(f"Unexpected precinct types: {sorted(set(frame['Wahlbezirksart']))}")
    polling = frame[frame["Wahlbezirksart"] == "W"].copy()
    polling["uwb"] = polling["Bezirksnummer"] + polling["Wahlbezirk"]
    polling = polling.rename(columns={"voters": "in_person", "Bezirksnummer": "district"})
    postal = frame[frame["Wahlbezirksart"] == "B"].copy()
    problems = [
        (not polling["uwb"].is_unique, "polling precinct codes repeat"),
        (not postal["bwb"].is_unique, "postal district codes repeat"),
        (postal["eligible"].sum() != 0, "postal districts carry eligible voters"),
        (set(polling["bwb"]) != set(postal["bwb"]), "postal districts named by precincts and listed differ"),
        ((polling["a1"] + polling["a2"] + polling["a3"] != polling["eligible"]).any(), "A1 + A2 + A3 differ from eligible voters"),
    ]
    for failed, message in problems:
        if failed:
            raise SystemExit(f"Results workbook: {message}.")
    columns = ["uwb", "bwb", "district", "eligible", "a1", "a2", "a3", "in_person", "b1", *VOTES]
    return polling[columns].reset_index(drop=True), postal[["bwb", "voters", "b1", *VOTES]].reset_index(drop=True)


def postal_key(polling: pd.DataFrame, by: str = "a2") -> tuple[pd.Series, int]:
    """Each polling precinct's part of its postal district, in proportion to `by`."""
    key = polling[by].astype(float)
    empty = key.groupby(polling["bwb"]).transform("sum").eq(0)
    key = key.where(~empty, polling["eligible"].astype(float))
    total = key.groupby(polling["bwb"]).transform("sum")
    if total.eq(0).any():
        raise SystemExit("A postal district has neither postal ballots nor eligible voters.")
    return key / total, int(polling.loc[empty, "bwb"].nunique())


def share_postal(polling: pd.DataFrame, postal: pd.DataFrame, by: str = "a2", column: str = "voters") -> tuple[pd.Series, int]:
    """Each postal district's `column` shared among its polling precincts in proportion to `by`."""
    key, fallback = postal_key(polling, by)
    return polling["bwb"].map(postal.set_index("bwb")[column]) * key, fallback


def precinct_table(polling: pd.DataFrame, postal: pd.DataFrame, by: str = "a2") -> tuple[pd.DataFrame, int]:
    """Voters, and votes where the results carry them, with each postal district's share added."""
    key, fallback = postal_key(polling, by)
    district = postal.set_index("bwb")
    table = polling.copy()
    table["postal"] = polling["bwb"].map(district["voters"]) * key
    table["voters"] = table["in_person"] + table["postal"]
    for name in VOTES:
        if name in polling and name in postal:
            table[name] = polling[name] + polling["bwb"].map(district[name]) * key
    table["turnout"] = table["voters"] / table["eligible"]
    return table, fallback


# ---------------------------------------------------------------- geometry

def read_layer(name: str, folder: Path = RAW) -> gpd.GeoDataFrame:
    data = json.loads(gzip.decompress((folder / f"{name}.geojson.gz").read_bytes()))
    return gpd.GeoDataFrame.from_features(data["features"], crs=CRS)


def pieces(blocks: gpd.GeoDataFrame, precincts: gpd.GeoDataFrame) -> pd.DataFrame:
    """Inhabited blocks cut along precinct boundaries: one row per block and precinct."""
    inhabited = blocks[blocks["ewk"] != UNINHABITED].copy()
    inhabited["block_m2"] = inhabited.area
    cut = gpd.overlay(inhabited[["blknr", "plr", "ewk", "block_m2", "geometry"]], precincts[["uwb", "geometry"]],
                      how="intersection", keep_geom_type=True)
    cut["m2"] = cut.area
    return pd.DataFrame(cut.drop(columns="geometry"))


def links(cut: pd.DataFrame, density: pd.Series | None = None, how: str = "residents",
          sliver: float = SLIVER) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Share of each precinct's weight in each planning area: kept links, dropped slivers, fallbacks."""
    if how == "residents":
        weight = cut["m2"] * cut["plr"].map(density).fillna(0.0)
    elif how == "area":
        weight = cut["m2"]
    elif how == "class":
        weight = cut["ewk"].map(CLASS) * cut["m2"] / cut["block_m2"]
    else:
        raise ValueError(how)
    frame = cut.assign(weight=weight).groupby(["uwb", "plr"], as_index=False).agg(weight=("weight", "sum"), m2=("m2", "sum"))
    zero = frame.groupby("uwb")["weight"].transform("sum").eq(0)
    frame.loc[zero, "weight"] = frame.loc[zero, "m2"]  # no residents behind any piece: fall back to area
    frame["share"] = frame["weight"] / frame.groupby("uwb")["weight"].transform("sum")
    kept, dropped = frame[frame["share"] >= sliver].copy(), frame[frame["share"] < sliver].copy()
    kept["share"] = kept["share"] / kept.groupby("uwb")["share"].transform("sum")
    return kept[["uwb", "plr", "share", "m2"]].reset_index(drop=True), dropped, int(frame.loc[zero, "uwb"].nunique())


def whole(kept: pd.DataFrame) -> pd.DataFrame:
    """Each precinct wholly to the planning area with the largest share."""
    top = kept.sort_values(["uwb", "share", "plr"], ascending=[True, False, True]).drop_duplicates("uwb")
    return top.assign(share=1.0).reset_index(drop=True)


def allocate(precincts: pd.DataFrame, kept: pd.DataFrame) -> pd.DataFrame:
    """Eligible voters and voters per planning area; totals are kept exactly."""
    missing = set(precincts["uwb"]) - set(kept["uwb"])
    if missing:
        raise SystemExit(f"{len(missing)} precincts have no planning area, e.g. {sorted(missing)[:3]}")
    counts = ["eligible", "in_person", "postal", "voters", *[c for c in VOTES if c in precincts]]
    joined = kept.merge(precincts[["uwb", *counts]], on="uwb", how="left", validate="many_to_one")
    joined[counts] = joined[counts].mul(joined["share"], axis=0)
    areas = joined.groupby("plr")[counts].sum()
    areas["precincts"] = joined.groupby("plr")["uwb"].nunique()
    areas["turnout"] = areas["voters"] / areas["eligible"]
    return areas


# ---------------------------------------------------------------- summaries

def quantiles(values: pd.Series, digits: int = 4) -> dict:
    q = values.dropna().quantile([0, 0.1, 0.25, 0.5, 0.75, 0.9, 1])
    return dict(zip(["min", "p10", "p25", "median", "p75", "p90", "max"], [round(float(v), digits) for v in q]))


def compare(primary: pd.Series, other: pd.Series, names: pd.Series) -> dict:
    diff = (other - primary).dropna() * 100
    worst = diff.abs().idxmax()
    return {
        "mean_abs_pp": round(float(diff.abs().mean()), 3),
        "p90_abs_pp": round(float(diff.abs().quantile(0.9)), 3),
        "max_abs_pp": round(float(diff.abs().max()), 2),
        "max_area": names[worst],
        "max_area_code": worst,
        "areas_over_1pp": int((diff.abs() > 1).sum()),
        "rank_correlation": round(float(primary[diff.index].rank().corr(other[diff.index].rank())), 4),
    }


def extremes(table: pd.DataFrame, n: int = 3) -> dict:
    ordered = table.dropna(subset=["turnout"]).sort_values("turnout")
    pick = lambda rows: [{"plr_id": i, "name": r.plr_name, "turnout": round(float(r.turnout), 4),
                          "eligible": round(float(r.eligible))} for i, r in rows.iterrows()]
    return {"lowest": pick(ordered.head(n)), "highest": pick(ordered.tail(n).iloc[::-1])}


# ---------------------------------------------------------------- run

def run() -> tuple[dict, dict[str, pd.DataFrame], gpd.GeoDataFrame]:
    polling, postal = results()
    precincts, fallback = precinct_table(polling, postal)
    shapes = read_layer("agh2026_uwb").dissolve("uwb", as_index=False)
    blocks = read_layer("rbs_bloecke")
    lor = gpd.read_file(LOR)[["plr_id", "plr_name", "geometry"]].set_index("plr_id")
    mss = gpd.read_file(EQUITY, layer="mss2025_indizes_542").set_index("plr_id")[["ew", "si_n"]]
    if set(shapes["uwb"]) != set(precincts["uwb"]):
        raise SystemExit("Precinct polygons and results do not list the same precincts.")
    if not set(blocks["plr"]) <= set(lor.index):
        raise SystemExit("Blocks name planning areas outside the 2021 geography.")

    cut = pieces(blocks, shapes)
    inhabited = blocks[blocks["ewk"] != UNINHABITED]
    inhabited_m2 = inhabited.area.groupby(inhabited["plr"]).sum()
    density = (mss["ew"] / inhabited_m2).dropna()
    kept, dropped, zero = links(cut, density)

    def area_table(k: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
        return allocate(p, k).reindex(lor.index)

    main = area_table(kept, precincts)
    precincts_by_eligible, _ = precinct_table(polling, postal, by="eligible")
    variants = {
        "area": area_table(links(cut, how="area")[0], precincts),
        "class": area_table(links(cut, how="class")[0], precincts),
        "whole": area_table(whole(kept), precincts),
        "postal_by_eligible": area_table(kept, precincts_by_eligible),
    }

    top = kept.groupby("uwb")["share"].max()
    nested = top[top >= WHOLE].index
    from_whole = kept[kept["uwb"].isin(nested)].merge(precincts[["uwb", "eligible"]], on="uwb")
    from_whole = (from_whole["share"] * from_whole["eligible"]).groupby(from_whole["plr"]).sum()

    table = main.join(lor[["plr_name"]]).join(mss.rename(columns={"ew": "residents_2024", "si_n": "status_index"}))
    table["eligible_per_resident"] = table["eligible"] / table["residents_2024"].where(table["residents_2024"] > 0)
    table["postal_share"] = table["postal"] / table["voters"]
    table["from_whole_precincts"] = from_whole.reindex(table.index).fillna(0) / table["eligible"]
    table["small"] = table["eligible"].fillna(0).lt(SMALL)
    for name, frame in variants.items():
        table[f"turnout_{name}"] = frame["turnout"]
    for party in VOTES[1:]:
        table[f"share_{party}"] = table[party] / table["valid"]
        for name, frame in variants.items():
            table[f"share_{party}_{name}"] = frame[party] / frame["valid"]
    table["precincts"] = table["precincts"].fillna(0).astype(int)
    read_ok = table[~table["small"]]

    status = []
    for code, label in STATUS.items():
        group = read_ok[read_ok["status_index"] == code]
        status.append({"status": label, "areas": int(len(group)), "eligible": round(float(group["eligible"].sum())),
                       "turnout": round(float(group["voters"].sum() / group["eligible"].sum()), 4),
                       "median_area_turnout": round(float(group["turnout"].median()), 4)})

    per_precinct = kept[kept["share"] >= 0.01].groupby("uwb").size().value_counts().sort_index()
    eligible_total = int(precincts["eligible"].sum())
    moved = dropped.merge(precincts[["uwb", "eligible"]], on="uwb")
    result = {
        "stage": "descriptive input for RQ2; no watering read",
        "election": "Berlin state election (Abgeordnetenhaus), 20 September 2026, final result of 12 October 2026, second-vote sheet",
        "settings": {"sliver": SLIVER, "small_eligible": SMALL, "whole_share": WHOLE, "postal_key": "A2 (postal ballots issued)",
                     "weight": "inhabited block area x residents per inhabited m2 of the planning area (MSS 2025, 31 Dec 2024)",
                     "class_counts": CLASS, "variants": VARIANTS},
        "totals": {
            "eligible": eligible_total,
            "in_person": int(precincts["in_person"].sum()),
            "postal": int(postal["voters"].sum()),
            "voters": int(precincts["in_person"].sum() + postal["voters"].sum()),
            "turnout": round(float((precincts["in_person"].sum() + postal["voters"].sum()) / eligible_total), 4),
            "allocated_eligible": round(float(main["eligible"].sum()), 3),
            "allocated_voters": round(float(main["voters"].sum()), 3),
        },
        "postal": {
            "districts": int(len(postal)),
            "precincts_per_district": quantiles(polling.groupby("bwb").size(), 1),
            "districts_without_postal_ballots": fallback,
            "share_of_voters": round(float(postal["voters"].sum() / (precincts["in_person"].sum() + postal["voters"].sum())), 4),
        },
        "precincts": {
            "count": int(len(precincts)),
            "eligible": quantiles(precincts["eligible"], 0),
            "turnout": quantiles(precincts["turnout"]),
            "turnout_above_one": int((precincts["turnout"] > 1).sum()),
        },
        "nesting": {
            "inhabited_blocks": int(len(inhabited)),
            "pieces": int(len(cut)),
            "inhabited_area_covered": round(float(cut["m2"].sum() / inhabited.area.sum()), 6),
            "links": int(len(kept)),
            "sliver_links_dropped": int(len(dropped)),
            "eligible_moved_by_dropping": round(float((moved["share"] * moved["eligible"]).sum()), 1),
            "precincts_without_residents_weight": zero,
            "planning_areas_per_precinct": {str(k): int(v) for k, v in per_precinct.items()},
            "precincts_in_one_area": round(float(len(nested) / len(top)), 4),
            "eligible_in_such_precincts": round(float(precincts.loc[precincts["uwb"].isin(nested), "eligible"].sum() / eligible_total), 4),
            "area_share_from_whole_precincts": quantiles(read_ok["from_whole_precincts"], 3),
        },
        "areas": {
            "total": int(len(table)),
            "with_voters": int(table["eligible"].fillna(0).gt(0).sum()),
            "small": int(table["small"].sum()),
            "small_names": [f"{r.plr_name} ({i})" for i, r in table[table["small"]].iterrows()],
            "read": int(len(read_ok)),
            "turnout": quantiles(read_ok["turnout"]),
            "postal_share": quantiles(read_ok["postal_share"]),
            "eligible_per_resident": quantiles(read_ok["eligible_per_resident"], 3),
            "eligible_per_resident_above_one": int((read_ok["eligible_per_resident"] > 1).sum()),
            "residents_vs_eligible_rank_correlation": round(float(read_ok["residents_2024"].rank().corr(read_ok["eligible"].rank())), 4),
            **extremes(read_ok),
        },
        "status": status,
        "votes": {party: {
            "name": PARTY_NAMES[party],
            "berlin_share": round(float(precincts[party].sum() / precincts["valid"].sum()), 4),
            "area_share": quantiles(read_ok[f"share_{party}"]),
            "variants_mean_abs_pp": {name: compare(read_ok[f"share_{party}"], read_ok[f"share_{party}_{name}"], read_ok["plr_name"])["mean_abs_pp"]
                                     for name in VARIANTS},
            "rank_correlation_with_turnout": round(float(read_ok[f"share_{party}"].rank().corr(read_ok["turnout"].rank())), 3),
        } for party in VOTES[1:]},
        "valid_votes": int(precincts["valid"].sum()),
        "variants": {name: compare(read_ok["turnout"], read_ok[f"turnout_{name}"], read_ok["plr_name"]) for name in VARIANTS},
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (
            WORKBOOK, RAW / "agh2026_uwb.geojson.gz", RAW / "rbs_bloecke.geojson.gz", LOR, EQUITY)},
    }

    crosswalk = kept.merge(links(cut, how="area")[0][["uwb", "plr", "share"]].rename(columns={"share": "share_area"}),
                           on=["uwb", "plr"], how="outer")
    crosswalk = crosswalk.merge(links(cut, how="class")[0][["uwb", "plr", "share"]].rename(columns={"share": "share_class"}),
                                on=["uwb", "plr"], how="outer")
    crosswalk = crosswalk.rename(columns={"plr": "plr_id", "m2": "inhabited_m2"}).sort_values(["uwb", "plr_id"])
    for name in ("share", "share_area", "share_class"):
        crosswalk[name] = crosswalk[name].fillna(0.0)
    crosswalk["inhabited_m2"] = crosswalk["inhabited_m2"].fillna(0.0)
    tables = {
        "precincts": precincts.sort_values("uwb"),
        "crosswalk": crosswalk[["uwb", "plr_id", "share", "share_area", "share_class", "inhabited_m2"]],
        "planning_areas": table.reset_index().rename(columns={"index": "plr_id"}),
    }
    return result, tables, lor.join(table[["turnout", "small"]])


# ---------------------------------------------------------------- outputs

ROUND = {"share": 6, "share_area": 6, "share_class": 6, "inhabited_m2": 1, "postal": 3, "voters": 3,
         "eligible": 3, "in_person": 3, "turnout": 4, "eligible_per_resident": 4, "postal_share": 4,
         "from_whole_precincts": 4, "turnout_area": 4, "turnout_class": 4, "turnout_whole": 4,
         "turnout_postal_by_eligible": 4, "valid": 3, **{p: 3 for p in VOTES[1:]},
         **{f"share_{p}": 4 for p in VOTES[1:]}}


def write_tables(tables: dict[str, pd.DataFrame], folder: Path = TABLES) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    order = {
        "precincts": ["uwb", "bwb", "district", "eligible", "a1", "a2", "a3", "in_person", "b1", "postal", "voters", "turnout", *VOTES],
        "crosswalk": ["uwb", "plr_id", "share", "share_area", "share_class", "inhabited_m2"],
        "planning_areas": ["plr_id", "plr_name", "residents_2024", "status_index", "precincts", "eligible", "in_person", "postal",
                           "voters", "turnout", "postal_share", "eligible_per_resident", "from_whole_precincts", "small",
                           "turnout_area", "turnout_class", "turnout_whole", "turnout_postal_by_eligible",
                           "valid", *[f"share_{p}" for p in VOTES[1:]]],
    }
    for name, frame in tables.items():
        frame = frame[order[name]].copy()
        for col in frame.columns.intersection(list(ROUND)):
            frame[col] = frame[col].round(ROUND[col])
        if name == "planning_areas":
            frame["status_index"] = frame["status_index"].astype("Int64")
            frame["residents_2024"] = frame["residents_2024"].astype("Int64")
        frame.to_csv(folder / f"{name}.csv", index=False)


def draw(areas: gpd.GeoDataFrame, result: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    ink, muted, surface = "#191919", "#666666", "#ffffff"
    ramp = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]  # sequential blue, steps 100-700
    plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 10,
                         "text.color": ink, "hatch.color": "#b3b3b3", "hatch.linewidth": 0.6})
    shown = areas[~areas["small"]]
    edges = np.round(np.quantile(shown["turnout"], [0, 0.2, 0.4, 0.6, 0.8, 1]) * 100, 1)
    edges[0], edges[-1] = np.floor(edges[0]), np.ceil(edges[-1])
    classes = np.clip(np.searchsorted(edges[1:-1], shown["turnout"] * 100, side="right"), 0, 4)

    fig, ax = plt.subplots(figsize=(9.2, 7.6), facecolor=surface)
    shown.plot(ax=ax, color=[ramp[c] for c in classes], edgecolor=surface, linewidth=0.25)
    areas[areas["small"]].plot(ax=ax, facecolor="#ededed", edgecolor=surface, linewidth=0.25, hatch="////")
    ax.set_axis_off()
    handles = [Patch(facecolor=ramp[i], edgecolor="none", label=f"{edges[i]:.1f}–{edges[i + 1]:.1f}%") for i in range(5)]
    handles.append(Patch(facecolor="#ededed", edgecolor="#b3b3b3", hatch="////", label=f"Under {SMALL} eligible voters"))
    legend = ax.legend(handles=handles, title="Turnout (fifths of areas)", loc="lower left", frameon=False,
                       fontsize=9, title_fontsize=9.5, alignment="left")
    legend.get_title().set_color(ink)
    totals = result["totals"]
    fig.text(0.04, 0.95, "Turnout in the 2026 state election by planning area", fontsize=13.5, fontweight="bold", color=ink)
    fig.text(0.04, 0.915, f"Berlin overall {totals['turnout'] * 100:.1f}%. Postal votes shared out to polling precincts; "
                          "precincts split across planning areas by residents.", fontsize=9.5, color=muted)
    fig.text(0.04, 0.03, "Data: Amt für Statistik Berlin-Brandenburg (results, precincts, blocks, LOR 2021, MSS 2025), "
                         "CC BY 3.0 DE / CC BY.", fontsize=8, color=muted)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.06)
    fig.savefig(path, dpi=200, facecolor=surface, metadata={"Software": None})
    plt.close(fig)


def pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f}%"


def rows(header: list[str], body: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in r) + " |" for r in body])


def totals_table(r: dict) -> str:
    t, a = r["totals"], r["areas"]
    return rows(["Quantity", "Value"], [
        ["Eligible voters (polling precincts)", f"{t['eligible']:,}"],
        ["Voters in person / by post", f"{t['in_person']:,} / {t['postal']:,}"],
        ["Turnout, Berlin", pct(t["turnout"])],
        ["Eligible voters and voters after allocation", f"{t['allocated_eligible']:,.0f} / {t['allocated_voters']:,.0f}"],
        ["Planning areas with voters / small / summarised", f"{a['with_voters']} / {a['small']} / {a['read']}"],
        ["Area turnout: lowest, median, highest", f"{pct(a['turnout']['min'])}, {pct(a['turnout']['median'])}, {pct(a['turnout']['max'])}"],
        ["Area turnout: middle half", f"{pct(a['turnout']['p25'])} to {pct(a['turnout']['p75'])}"],
    ])


def nesting_table(r: dict) -> str:
    n = r["nesting"]
    per = n["planning_areas_per_precinct"]
    return rows(["Check", "Value"], [
        ["Precincts with at least 99% of their weight in one area", pct(n["precincts_in_one_area"])],
        ["Their share of eligible voters", pct(n["eligible_in_such_precincts"])],
        ["Precincts split across 1 / 2 / 3 / 4 areas (links of at least 1%)", " / ".join(f"{per.get(str(k), 0):,}" for k in range(1, 5))],
        ["Median share of an area's eligible voters from whole precincts", pct(n["area_share_from_whole_precincts"]["median"])],
        ["Sliver links dropped (eligible voters moved)", f"{n['sliver_links_dropped']:,} ({n['eligible_moved_by_dropping']:,.0f})"],
        ["Inhabited block area inside a precinct", pct(n["inhabited_area_covered"], 3)],
    ])


def variants_table(r: dict) -> str:
    body = []
    for name, label in VARIANTS.items():
        v = r["variants"][name]
        body.append([label, f"{v['mean_abs_pp']:.2f}", f"{v['p90_abs_pp']:.2f}", f"{v['max_abs_pp']:.1f} ({v['max_area']})",
                     f"{v['areas_over_1pp']}", f"{v['rank_correlation']:.3f}"])
    return rows(["Variant", "Mean change (pp)", "90th percentile (pp)", "Largest change (pp)", "Areas over 1 pp", "Rank correlation"], body)


def status_table(r: dict) -> str:
    return rows(["Social status (MSS 2025)", "Areas", "Eligible voters", "Turnout", "Median area"],
                [[s["status"], s["areas"], f"{s['eligible']:,}", pct(s["turnout"]), pct(s["median_area_turnout"])] for s in r["status"]])


def extremes_table(r: dict) -> str:
    a = r["areas"]
    body = [["Lowest", x["name"], x["plr_id"], pct(x["turnout"]), f"{x['eligible']:,}"] for x in a["lowest"]]
    body += [["Highest", x["name"], x["plr_id"], pct(x["turnout"]), f"{x['eligible']:,}"] for x in a["highest"]]
    return rows(["", "Planning area", "Code", "Turnout", "Eligible voters"], body)


def votes_table(r: dict) -> str:
    body = []
    for v in r["votes"].values():
        a, m = v["area_share"], v["variants_mean_abs_pp"]
        body.append([v["name"], pct(v["berlin_share"]), pct(a["median"]), f"{pct(a['p10'])} to {pct(a['p90'])}",
                     f"{pct(a['min'])} to {pct(a['max'])}", f"{max(m.values()):.2f}", f"{v['rank_correlation_with_turnout']:+.2f}"])
    return rows(["Second votes", "Berlin", "Median area", "Middle 80% of areas", "Range", "Largest mean change in a variant (pp)",
                 "Rank correlation with turnout"], body)


REPORT_TABLES = {"totals": totals_table, "votes": votes_table, "nesting": nesting_table, "variants": variants_table,
                 "status": status_table, "extremes": extremes_table}


def update(text: str, result: dict) -> str:
    for name, build in REPORT_TABLES.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", action="store_true", help="only rewrite the report tables from result.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.report:
        result, tables, areas = run()
        write_tables(tables)
        (OUT / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
        draw(areas, result, OUT / "turnout.png")
    report = OUT / "report.md"
    if report.exists():
        report.write_text(update(report.read_text(), json.loads((OUT / "result.json").read_text())))


if __name__ == "__main__":
    main()
