"""Fetch the 2026 Abgeordnetenhaus results and the geometries for the turnout crosswalk.

Each response is saved as received: the results workbook unchanged and each
WFS layer as its GeoJSON response, gzipped without a name or time stamp.
Nothing is written until every source has been fetched and checked. The
services return their current state, so rerunning this can change the files;
snapshot.json records what was fetched and when.
"""

import argparse
import gzip
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/raw/elections_2026"
CRS = "EPSG:25833"
AGENT = "geodata-fetch/1.0"

RESULTS = {
    "file": "DL_BE_AGHBVV2026.xlsx",
    "url": "https://www.wahlen-berlin.de/wahlen/BE2026/AFSPRAES/agh/DL/DL_BE_AGHBVV2026.xlsx",
    "page": "https://www.wahlen-berlin.de/wahlen/BE2026/AFSPRAES/agh/downloads.html",
    "description": "Endgültiges Ergebnis nach Wahlbezirken (AGH-Wahl und BVV-Wahlen), amtliches Endergebnis 12.10.2026",
    "provider": "Landeswahlleiterin Berlin / Amt für Statistik Berlin-Brandenburg",
    "catalogue": "https://daten.berlin.de/datensaetze/wahlen-in-berlin-2026-abgeordnetenhaus-und-bezirksverordnetenversammlungen-endgultiges-ergebnis",
    "licence": "CC BY (as registered for the same results in the Berlin open data register)",
}

ELECTION_ATTRIBUTION = "Amt für Statistik Berlin-Brandenburg / Wahlgebiete für die Wahl zum 20. Abgeordnetenhaus von Berlin 2026"
BLOCK_ATTRIBUTION = "Amt für Statistik Berlin-Brandenburg 2023"

LAYERS = {
    "agh2026_uwb": {
        "endpoint": "https://gdi.berlin.de/services/wfs/wahlgebiete_agh2026",
        "type": "wahlgebiete_agh2026:agh2026_uwb",
        "content": "Urnenwahlbezirke (polling precincts), each with its Briefwahlbezirk",
        "catalogue": "https://daten.berlin.de/datensaetze/wahlgebiete-fur-die-wahl-zum-20-abgeordnetenhaus-von-berlin-2026-wfs-bc61142d",
        "licence": "CC BY 3.0 DE",
        "attribution": ELECTION_ATTRIBUTION,
    },
    "agh2026_bwb": {
        "endpoint": "https://gdi.berlin.de/services/wfs/wahlgebiete_agh2026",
        "type": "wahlgebiete_agh2026:agh2026_bwb",
        "content": "Briefwahlbezirke (postal districts)",
        "catalogue": "https://daten.berlin.de/datensaetze/wahlgebiete-fur-die-wahl-zum-20-abgeordnetenhaus-von-berlin-2026-wfs-bc61142d",
        "licence": "CC BY 3.0 DE",
        "attribution": ELECTION_ATTRIBUTION,
    },
    "rbs_bloecke": {
        "endpoint": "https://gdi.berlin.de/services/wfs/bloecke",
        "type": "bloecke:rbs_bloecke",
        "content": "Statistical blocks of the Regionales Bezugssystem with planning-area code (plr) and resident class (ewk)",
        "catalogue": "https://daten.berlin.de/datensaetze/statistische-blocke-des-rbs-wfs-ccfcd96d",
        "licence": "CC BY 3.0 DE",
        "attribution": BLOCK_ATTRIBUTION,
    },
}


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=600) as response:
        declared = response.headers.get("Content-Length")
        body = response.read()
        kind = response.headers.get("Content-Type", "")
    if declared is not None and int(declared) != len(body):
        raise SystemExit(f"{url}: received {len(body)} bytes, expected {declared}")
    return body, kind


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def results():
    body, kind = fetch(RESULTS["url"])
    if not body.startswith(b"PK") or "html" in kind:
        raise SystemExit(f"{RESULTS['url']}: not a workbook ({kind}, {len(body)} bytes)")
    return body


def layer(name, spec):
    query = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": spec["type"],
        "outputFormat": "application/json",
        "srsName": CRS,
    }
    url = f"{spec['endpoint']}?{urlencode(query)}"
    body, kind = fetch(url)
    payload = json.loads(body)
    features = payload.get("features", [])
    matched = int(payload.get("numberMatched", payload.get("totalFeatures", -1)))
    returned = int(payload.get("numberReturned", len(features)))
    if not (len(features) == matched == returned) or matched <= 0:
        raise SystemExit(f"{name}: {len(features)} features, {returned} returned, {matched} matched")
    missing = sum(1 for f in features if not f.get("geometry"))
    if missing:
        raise SystemExit(f"{name}: {missing} features without geometry")
    return url, body, {
        "features": len(features),
        "service_timestamp": payload.get("timeStamp"),
        "crs": (payload.get("crs") or {}).get("properties", {}).get("name", CRS),
        "properties": sorted(features[0]["properties"]),
        "content_type": kind,
    }


def stage(path, data):
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}-", dir=path.parent)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
    os.chmod(temporary, 0o644)
    return Path(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    retrieved = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    workbook = results()
    print(f"Fetched {RESULTS['file']}: {len(workbook):,} bytes")
    files = {RESULTS["file"]: workbook}
    snapshot = {
        "retrieved_at_utc": retrieved,
        "script": "tools/fetch_elections_2026.py",
        "results": {**RESULTS, "bytes": len(workbook), "sha256": sha256(workbook)},
        "layers": {},
    }
    for name, spec in LAYERS.items():
        url, body, facts = layer(name, spec)
        packed = gzip.compress(body, compresslevel=6, mtime=0)
        file = f"{name}.geojson.gz"
        files[file] = packed
        snapshot["layers"][name] = {
            "file": file,
            "request": url,
            **{k: spec[k] for k in ("content", "catalogue", "licence", "attribution")},
            **facts,
            "response_bytes": len(body),
            "response_sha256": sha256(body),
            "file_bytes": len(packed),
            "file_sha256": sha256(packed),
            "compression": "gzip level 6, no embedded filename, mtime 0",
        }
        print(f"Fetched {name}: {facts['features']:,} features, {len(body):,} bytes")

    args.output.mkdir(parents=True, exist_ok=True)
    staged = []
    try:
        for file, data in files.items():
            staged.append((stage(args.output / file, data), args.output / file))
        text = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
        staged.append((stage(args.output / "snapshot.json", text.encode()), args.output / "snapshot.json"))
        for temporary, final in staged:
            os.replace(temporary, final)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)
    print(f"Wrote {len(staged)} files to {args.output}")


if __name__ == "__main__":
    main()
