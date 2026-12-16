# 2026 Abgeordnetenhaus results and precinct geometries

Inputs for the RQ2 turnout comparison: the precinct results of the Berlin state election of 20 September 2026 and the geometries needed to carry them to the 542 planning areas. Retrieved on 16 December 2026 with `python tools/fetch_elections_2026.py`. `snapshot.json` records each request, the service time stamp, feature counts and the SHA-256 of every response and file.

| File | Content | Bytes | Source | Licence |
| --- | --- | --- | --- | --- |
| `DL_BE_AGHBVV2026.xlsx` | Final results by precinct for the state election (first and second vote) and the twelve district assemblies; official result of 12 October 2026 | 2,507,052 | [wahlen-berlin.de downloads](https://www.wahlen-berlin.de/wahlen/BE2026/AFSPRAES/agh/downloads.html) | CC BY, as registered for the same results in the [Berlin open data register](https://daten.berlin.de/datensaetze/wahlen-in-berlin-2026-abgeordnetenhaus-und-bezirksverordnetenversammlungen-endgultiges-ergebnis) |
| `agh2026_uwb.geojson.gz` | 2,543 polygons for the 2,542 polling precincts (Urnenwahlbezirke), each tagged with its postal district | 1,268,583 | WFS `gdi.berlin.de/services/wfs/wahlgebiete_agh2026`, type `agh2026_uwb` ([catalogue](https://daten.berlin.de/datensaetze/wahlgebiete-fur-die-wahl-zum-20-abgeordnetenhaus-von-berlin-2026-wfs-bc61142d)) | CC BY 3.0 DE |
| `agh2026_bwb.geojson.gz` | 1,572 postal districts (Briefwahlbezirke) | 1,147,163 | Same service, type `agh2026_bwb` | CC BY 3.0 DE |
| `rbs_bloecke.geojson.gz` | 15,973 statistical blocks with planning-area code `plr` and resident class `ewk` | 4,391,711 | WFS `gdi.berlin.de/services/wfs/bloecke`, type `rbs_bloecke` ([catalogue](https://daten.berlin.de/datensaetze/statistische-blocke-des-rbs-wfs-ccfcd96d)) | CC BY 3.0 DE |

The GeoJSON files are the service responses as received, in EPSG:25833, gzipped at level 6 without a name or time stamp.

**Attribution.**
- **Precincts and postal districts:** "Amt für Statistik Berlin-Brandenburg / Wahlgebiete für die Wahl zum 20. Abgeordnetenhaus von Berlin 2026".
- **Blocks:** "Amt für Statistik Berlin-Brandenburg 2023".
- **Results:** Amt für Statistik Berlin-Brandenburg for the Landeswahlleiterin Berlin.

## Results workbook

**Sheets.** `AGH_W1` (first vote), `AGH_W2` (second vote) and `BVV` each hold 4,114 rows. The sheet `Erläuterungen` defines the fields.

**Row types.** `Wahlbezirksart` is `W` for the 2,542 polling precincts and `B` for the 1,572 postal districts. `Adresse` is the row key (`01W101`, `01B1A`).

**Eligible voters.** Only `W` rows carry eligible voters:
- `A1`: in the register, no postal ballot issued.
- `A2`: in the register, postal ballot issued.
- `A3`: given a ballot on election day without being in the closed register.

**Voters.** Postal voters are counted in the `B` rows. A polling precinct's `Wählende` therefore covers only the people who voted there.

**Postal link.** Each `W` row names its postal district in `Briefwahlbezirk`.

**Turnout check.** Eligible voters (2,487,318 in the `W` rows) and voters (1,096,931 at polling stations plus 749,413 by post, 1,846,344 in all) reproduce the official turnout of 74.2%. Turnout below the postal district needs the postal votes shared out, for example in proportion to `A2`.

The BVV sheet has more eligible voters per precinct than the state election, since EU citizens may also vote in district elections. Turnout should come from the state-election sheets.

## Checks on 16 December 2026

- **Precinct codes.** District number plus `Wahlbezirk` reproduces the layer's `uwb` code. All 2,542 codes match in both directions, and all 2,542 precinct-to-postal-district pairs agree. The `uwb` layer stores the short postal code (`5F`); the `bwb` layer stores the district-prefixed code in `bwb` (`085F`) and the short code in `bwb_kurz`.
- **Duplicate polygon.** Precinct `08511` (Neukölln) has a second polygon of 5 m², 76 m from its main 268,575 m² polygon. Dissolve by `uwb` before use.
- **Planning areas.** The blocks carry exactly the 542 `plr_id` codes of `data/spatial/lor_planungsraeume_2021.gpkg`, and every planning area has blocks.
- **Block and precinct boundaries.**
  - **Resident classes:** 3,207 uninhabited, 491 with 1–9 residents, 4,414 with 10–99, 7,127 with 100–999 and 734 with more than 1,000.
  - **Fit:** for the 12,766 inhabited blocks, the median share inside the largest overlapping precinct is 1.00. 93.3% of these blocks lie at least 99% inside one precinct, but 689 blocks have less than 90% inside any single precinct.
  - **Consequence:** precinct boundaries do not nest in blocks, so a crosswalk must split those blocks, for example by area. Every precinct contains part of an inhabited block.

## Limits

- **Current state.** The services return their current state, not a frozen release, so rerunning the fetch can change these files; compare checksums with `snapshot.json`. The block layer is the current block geography; each block's `datum` gives its last change, not its state on election day.
- **Resident classes, not counts.** `ewk` is a class, not a count. Weighting by class bounds residents only roughly; area weighting within a block assumes residents are spread evenly.
- **Why not 2023.** The February 2023 repeat election kept the 2021 precincts, whose geometry file (`RBS_OD_UWB_AH21.zip`, statistics office `/opendata/` folder) returned the office's home page instead of the file on 16 December 2026, as did every file in that folder. The 2023 results workbook (`DL_BE_AGHBVV2023.xlsx`, 2,772,628 bytes) is still on [wahlen-berlin.de](https://www.wahlen-berlin.de/wahlen/BE2023/AFSPRAES/agh/downloads.html) and would need those geometries.
