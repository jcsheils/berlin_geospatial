# Sample of the crown-health images

The crown-health extraction read about 65,000 image windows per flight from Berlin's map service and kept only per-tree summaries and the SHA-256 of each window. This folder holds a sample of those windows, so that the images behind the NDVI values can be inspected and the values recomputed.

**Sample.** Six windows drawn with seed 42 from the 6,332 windows that hold at least three young street trees (planted 2005–2019). They contain 34 trees, 22 of them young. Each window was requested on 2 December 2026 in all five layers the analysis read: colour infrared for 2015, 2020 and 2025, and colour for 2020 and 2023.

**Check** ([check.json](check.json)). All 30 images are byte-identical to the ones the extraction read in November: their SHA-256 values equal those in `crown_windows_<flight>.csv.gz`. The values recomputed from them with the extraction code (`analysis/rq3_crown_health_extract.py`, unchanged since the runs, SHA-256 `0b21bfdb…`) and each flight's recorded thresholds equal the archived per-tree tables in every column for all 34 trees (largest difference 1 × 10⁻¹⁶, floating-point rounding).

## Files

- `previews/<window>.jpg`: one sheet per window. Top row: the colour-infrared images as served. Middle row: NDVI, with shadow pixels in grey and each flight's vegetation threshold in the title. Bottom row: the 2020 and 2023 colour images. Circles are the 2 m discs; magenta marks young trees and cyan older ones; the numbers are the `label` column of `trees.csv`.
- `images/<window>_<layer>.png`: the images exactly as served, 20 cm pixels. In the colour-infrared layers the three bands are near-infrared, red and green, so NDVI = (band 1 − band 2) / (band 1 + band 2). Each image has a world file (`.pgw`) and a CRS file (`.png.aux.xml`, EPSG:25833), so QGIS or other GIS software places it on the map.
- `trees.csv`: one row per tree, with values from the archived tables.
  - `window`, `label`, `planting_year`, `young`, and `x`, `y` (EPSG:25833, from the 2025 inventory).
  - Per infrared flight (`_2015`, `_2020`, `_2025`), all for the 2 m disc:
    - `veg_ndvi_2m`: greenness, the mean NDVI of sunlit vegetation pixels; this is the primary outcome;
    - `veg_frac_2m`: canopy fraction;
    - `shadow_frac_2m`: shadow share;
    - `ndvi_2m`: mean NDVI of all pixels.
  - `gcc_2m_2020rgb`, `gcc_2m_2023`: green share of the colour images.
  - `greenness_change_2020_2025`: 2025 minus 2020 greenness.
- `check.json`: the sample rule, every image's SHA-256 next to the recorded one, and the comparison for each layer.

## Reading the values

- **Thresholds per flight.** A pixel counts as vegetation at or above the flight's NDVI threshold (0.20 in 2015, 0.19 in 2020, 0.24 in 2025), and as shadow below half the flight's median brightness. Both were set from 200 windows before any tree was summarised.
- **Absolute change is not comparable between flights.** Roofs and paving read about 0.10 NDVI higher in 2025 than in 2020, so most trees here gain greenness from 2020 to 2025 (median +0.048 for the 21 young trees with both values). The analysis compares watered with never-watered trees within the same planning area, which removes shifts common to a flight and an area.
- **Shadow differs between flights.** The 2020 images hold far more shadow (grey in the NDVI row). Shadowed pixels are left out of greenness, and a disc with no sunlit vegetation has no greenness value.
- **The 2015 image is not a true orthophoto.** Crowns lean slightly away from the image centre.

## Reproduce

```bash
python tools/crown_tables.py fetch
python tools/ndvi_sample.py
```

The second command requests the same 30 windows again and rewrites this folder. It reports whether every image is still byte-identical and every value equal. Source: Geoportal Berlin orthophotos (DL-DE Zero 2.0) and the 2025 tree inventory (CC0).
