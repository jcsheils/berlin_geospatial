"""Compare the OpenStreetMap pump status with the city's own count, by district.

Official: Drucksache 19/26121, answer of 4 June 2026, table 1 (Berliner Wasserbetriebe), emergency
drinking-water wells in working order and not. https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-26121.pdf
OpenStreetMap: status of the pump register on 27 July 2026. Pumps of unknown status are counted apart.
The city may not publish the positions of federal wells, so the two sources can only be compared as totals.

    PYTHONPATH=src:. python -m analysis.pump_status_check
"""
from __future__ import annotations

import json

import pandas as pd

from analysis.build_feedback_benchmarks import ROOT, sha256

REGISTER = ROOT / "data/processed/rq2_pumps/pump_register_osm.csv"
OUT = ROOT / "output/pump_status/official_comparison.json"
OFFICIAL = {  # district: (working, not working)
    "Spandau": (95, 26), "Charlottenburg-Wilmersdorf": (175, 40), "Friedrichshain-Kreuzberg": (120, 26),
    "Lichtenberg": (60, 27), "Pankow": (113, 17), "Tempelhof-Schöneberg": (199, 46), "Steglitz-Zehlendorf": (119, 96),
    "Reinickendorf": (154, 25), "Marzahn-Hellersdorf": (98, 21), "Mitte": (165, 55), "Neukölln": (144, 51),
    "Treptow-Köpenick": (94, 5),
}
OFFICIAL_TOTAL = (1536, 435)
NOT_WORKING = ("broken", "locked")


def compare(register: pd.DataFrame) -> dict:
    official = pd.DataFrame(OFFICIAL, index=["official_working", "official_not_working"]).T
    if tuple(official.sum()) != OFFICIAL_TOTAL:
        raise ValueError("district counts do not add up to the stated total")
    status = register["status_at_snapshot_end"]
    table = official.assign(
        osm_working=register[status.eq("working")].groupby("district").size(),
        osm_not_working=register[status.isin(NOT_WORKING)].groupby("district").size(),
        osm_unknown=register[status.eq("unknown")].groupby("district").size(),
    ).fillna(0).astype(int)
    share = lambda source: 100 * table[f"{source}_not_working"] / (table[f"{source}_working"] + table[f"{source}_not_working"])
    table["official_not_working_pct"], table["osm_not_working_pct"] = share("official").round(1), share("osm").round(1)
    totals = table[[c for c in table if not c.endswith("_pct")]].sum()
    pct = lambda source: round(100 * float(totals[f"{source}_not_working"] / (totals[f"{source}_working"] + totals[f"{source}_not_working"])), 1)
    return {
        "note": "Totals only; the official list cannot be matched pump by pump.",
        "totals": {k: int(v) for k, v in totals.items()},
        "not_working_pct": {"official": pct("official"), "osm_among_known": pct("osm")},
        "districts_spearman_not_working_pct": round(float(table["official_not_working_pct"].corr(table["osm_not_working_pct"], method="spearman")), 2),
        "districts": table.to_dict("index"),
        "inputs_sha256": {str(REGISTER.relative_to(ROOT)): sha256(REGISTER)},
    }


def main() -> None:
    OUT.write_text(json.dumps(compare(pd.read_csv(REGISTER, low_memory=False)), indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
