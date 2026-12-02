"""Re-read a sample of the aerial-image windows behind the RQ3 crown-health tables and check them.

The extraction keeps no image, only the SHA-256 of every window it read
(crown_windows_<flight>.csv.gz). This tool draws a few windows with a fixed seed, requests
them again from Berlin's map service in all five layers the analysis read, and checks that

  1. each served PNG is byte-identical to the one the extraction read (same SHA-256), and
  2. the per-tree values recomputed from it with the extraction's own code and the flight's
     recorded thresholds equal those in the archived tables (crown_circles_<flight>.csv.gz).

It saves the PNGs exactly as served, with a world file (.pgw) and CRS (.aux.xml) so GIS
software places them in EPSG:25833, plus a preview sheet per window and a per-tree table.

    python tools/ndvi_sample.py [--tables DIR] [--out DIR] [--windows N]

Needs network access and the ten tables (python tools/crown_tables.py fetch).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis import rq3_crown_health_extract as extract  # noqa: E402

TABLES = ROOT / "data/processed/rq3_crown_health"
OUT = TABLES / "sample"
WINDOWS = 6
MIN_YOUNG = 3  # windows that show several young trees
SEED = 42
LAYERS = ("2015", "2020", "2025", "2020rgb", "2023")  # every layer the extraction read
TOLERANCE = 1e-9


def sample_windows(n: int = WINDOWS, min_young: int = MIN_YOUNG, seed: int = SEED,
                   trees: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """n windows drawn with a fixed seed from those holding at least min_young young trees, and their trees."""
    trees = extract.cohort() if trees is None else trees
    frame, membership = extract.windows(trees)
    trees = trees.assign(window=membership.to_numpy(), young=trees["planting_year"].between(*extract.YOUNG_PLANTED))
    young = trees.groupby("window")["young"].sum()
    chosen = frame[young.reindex(frame.index).fillna(0) >= min_young].sample(n=n, random_state=seed).sort_index()
    return chosen, trees[trees["window"].isin(chosen.index)].sort_values(["window", "tree_id"]).reset_index(drop=True)


def world_file(window) -> str:
    """ESRI world file: pixel size, rotation and the centre of the upper-left pixel."""
    px = extract.PIXEL_M
    return "\n".join(f"{v:.4f}" for v in (px, 0.0, 0.0, -px, window.ix0 * px + px / 2, window.iy1 * px - px / 2)) + "\n"


def aux_xml() -> str:
    from pyproj import CRS
    return f"<PAMDataset>\n  <SRS>{CRS.from_epsg(25833).to_wkt('WKT1_GDAL')}</SRS>\n</PAMDataset>\n"


def compare(recomputed: pd.DataFrame, archived: pd.DataFrame) -> dict:
    """Largest absolute difference over every numeric column; NaN must match NaN."""
    merged = recomputed.merge(archived, on="tree_id", how="outer", suffixes=("_new", "_old"), indicator=True)
    unmatched = int((merged["_merge"] != "both").sum())
    worst, nan_mismatch = 0.0, 0
    for column in recomputed.columns.drop("tree_id"):
        new = merged[f"{column}_new"].to_numpy(dtype=float)
        old = merged[f"{column}_old"].to_numpy(dtype=float)
        nan_mismatch += int((np.isnan(new) != np.isnan(old)).sum())
        both = ~np.isnan(new) & ~np.isnan(old)
        if both.any():
            worst = max(worst, float(np.abs(new[both] - old[both]).max()))
    return {"trees": int(len(recomputed)), "unmatched": unmatched, "nan_mismatch": nan_mismatch,
            "max_abs_diff": worst, "identical": unmatched == 0 and nan_mismatch == 0 and worst <= TOLERANCE}


def preview(window, bands: dict, trees: pd.DataFrame, thresholds: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle

    px = extract.PIXEL_M
    extent = (window.ix0 * px, window.ix1 * px, window.iy0 * px, window.iy1 * px)
    panels = [("2015", "cir"), ("2020", "cir"), ("2025", "cir"), ("2015", "ndvi"), ("2020", "ndvi"), ("2025", "ndvi"),
              ("2020rgb", "rgb"), ("2023", "rgb")]
    fig, axes = plt.subplots(3, 3, figsize=(12, 12.6), layout="constrained")
    for ax in axes.flat:
        ax.set_axis_off()
    for ax, (layer, kind) in zip(axes.flat, panels):
        image = bands[layer]
        if kind == "ndvi":
            ndvi = extract.index_values(image, "ndvi")
            shade = extract.brightness(image) < thresholds[layer]["shadow"]
            shown = np.ma.masked_where(shade | ~image.any(axis=2), ndvi)
            cmap = plt.get_cmap("RdYlGn").copy()
            cmap.set_bad("0.35")
            handle = ax.imshow(shown, extent=extent, cmap=cmap, vmin=-0.2, vmax=0.8, interpolation="nearest")
            title = f"NDVI {layer}  (vegetation ≥ {thresholds[layer]['vegetation']:.2f}; grey = shadow)"
        else:
            ax.imshow(image, extent=extent, interpolation="nearest")
            title = {"cir": f"{layer} colour infrared as served (NIR, red, green)", "rgb": f"{layer[:4]} colour as served"}[kind]
        ax.set_title(title, fontsize=8.5)
        for tree in trees.itertuples():
            ax.add_patch(Circle((tree.x, tree.y), 2.0, fill=False, lw=1.1, ec="magenta" if tree.young else "cyan"))
            ax.annotate(str(tree.label), (tree.x + 2.1, tree.y + 1.2), color="white", fontsize=7, weight="bold")
    fig.colorbar(handle, ax=axes[1, :].tolist(), fraction=0.025, pad=0.01, label="NDVI")
    axes[2, 2].text(0.05, 0.5, "Circles: 2 m discs\nmagenta = young (planted 2005–2019)\ncyan = older\n"
                    f"Window {window.Index}, EPSG:25833\n{window.width} × {window.height} pixels of 20 cm",
                    transform=axes[2, 2].transAxes, fontsize=8.5, va="center")
    fig.suptitle(f"Crown-health sample window {window.Index}", fontsize=11)
    fig.savefig(path, dpi=110, pil_kwargs={"quality": 88})
    plt.close(fig)


def run(tables: Path = TABLES, out: Path = OUT, n: int = WINDOWS, client=None) -> dict:
    chosen, trees = sample_windows(n)
    trees["label"] = trees.groupby("window").cumcount() + 1
    client = client or extract.Client()
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "previews").mkdir(parents=True, exist_ok=True)
    srs = aux_xml()
    results, values, thresholds = {}, [], {}
    for layer in LAYERS:
        spec = extract.FLIGHTS[layer]
        summary = json.loads((tables / f"crown_circles_{layer}.json").read_text())
        thresholds[layer] = summary["thresholds"]
        recorded = pd.read_csv(tables / f"crown_windows_{layer}.csv.gz", dtype={"window": str}, keep_default_na=False).set_index("window")
        archived = pd.read_csv(tables / f"crown_circles_{layer}.csv.gz", dtype={"tree_id": str, "window": str})
        archived = archived[archived["window"].isin(chosen.index)].drop(columns="window")
        rows, recomputed = [], []
        for window in chosen.itertuples():
            body = client.get(extract.getmap_url(spec["service"], spec["layer"], window))
            stem = f"{window.Index}_{layer}"
            (out / "images" / f"{stem}.png").write_bytes(body)
            (out / "images" / f"{stem}.pgw").write_text(world_file(window))
            (out / "images" / f"{stem}.png.aux.xml").write_text(srs)
            digest = hashlib.sha256(body).hexdigest()
            rows.append({"window": window.Index, "sha256": digest, "recorded_sha256": recorded.loc[window.Index, "sha256"],
                         "identical_bytes": digest == recorded.loc[window.Index, "sha256"]})
            bands = extract.decode(body, window.width, window.height)
            recomputed.append(extract.circle_stats(bands, window, trees[trees["window"] == window.Index],
                                                   spec["index"], summary["thresholds"]))
        recomputed = pd.concat(recomputed, ignore_index=True)
        results[layer] = {"layer": spec["layer"], "windows": rows,
                          "all_bytes_identical": all(r["identical_bytes"] for r in rows),
                          "values": compare(recomputed, archived[recomputed.columns])}
        values.append(archived.set_index("tree_id").add_suffix(f"_{layer}"))

    for window in chosen.itertuples():
        bands = {layer: extract.decode((out / "images" / f"{window.Index}_{layer}.png").read_bytes(), window.width, window.height)
                 for layer in LAYERS}
        preview(window, bands, trees[trees["window"] == window.Index], thresholds, out / "previews" / f"{window.Index}.jpg")

    table = trees.set_index("tree_id").join(values)
    keep = ["window", "label", "planting_year", "young", "x", "y"]
    for layer in ("2015", "2020", "2025"):
        keep += [f"veg_ndvi_2m_{layer}", f"veg_frac_2m_{layer}", f"shadow_frac_2m_{layer}", f"ndvi_2m_{layer}"]
    keep += ["gcc_2m_2020rgb", "gcc_2m_2023"]
    table = table[keep]
    table.insert(len(keep), "greenness_change_2020_2025", table["veg_ndvi_2m_2025"] - table["veg_ndvi_2m_2020"])
    measures = table.columns.drop(["window", "label", "planting_year", "young", "x", "y"])
    table[measures] = table[measures].round(6)
    table = table.astype({"planting_year": int}).round({"x": 2, "y": 2})
    table.reset_index().to_csv(out / "trees.csv", index=False)

    check = {
        "rule": f"{n} windows drawn with seed {SEED} from the windows holding at least {MIN_YOUNG} young trees (planted 2005-2019)",
        "windows": [{"window": w.Index, "trees": int(w.trees), "width": int(w.width), "height": int(w.height)} for w in chosen.itertuples()],
        "trees": int(len(trees)), "young_trees": int(trees["young"].sum()),
        "layers": results,
        "passes": all(r["all_bytes_identical"] and r["values"]["identical"] for r in results.values()),
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "extraction_code_sha256": extract.code_hash(),
    }
    (out / "check.json").write_text(json.dumps(check, indent=2) + "\n")
    return check


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tables", type=Path, default=TABLES)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--windows", type=int, default=WINDOWS)
    args = parser.parse_args()
    check = run(args.tables, args.out, args.windows)
    for layer, result in check["layers"].items():
        print(f"{layer}: bytes identical {result['all_bytes_identical']}; values {result['values']}")
    print("passes" if check["passes"] else "FAILS")


if __name__ == "__main__":
    main()
