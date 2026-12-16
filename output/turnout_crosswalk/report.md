# Turnout by planning area: a crosswalk from the 2026 election precincts, 16 December 2026

**Question.** How many eligible voters in each of the 542 planning areas voted in the state election of 20 September 2026, and for whom? The November design adds turnout to the [RQ2 reach comparison](../rq2_reach/report.md). Turnout is counted by polling precinct and, for postal votes, by postal district, and neither nests in planning areas. This run builds the crosswalk that carries the counts over; it reads no watering.

**Answer.**

1. **Turnout ranges from 49% to 86% across planning areas**, with a median of 75.1% against 74.2% for Berlin. The middle half of areas lies between 68.6% and 79.7%.
2. **The crosswalk keeps every vote.** All 2,487,318 eligible voters and 1,846,344 voters reach a planning area. The 749,413 postal votes, 40.6% of all votes, are shared out to polling precincts by the postal ballots issued there.
3. **Precincts often cross planning-area boundaries.** Only 72.7% of precincts lie at least 99% in one area. The median area takes 73% of its eligible voters from such whole precincts; the rest come from precincts split by residents.
4. **The result barely depends on how precincts are split.** Splitting by inhabited area alone or by the blocks' resident classes moves area turnout by 0.24–0.28 points on average. Sharing postal votes by eligible voters instead of postal ballots moves it most, by 0.55 points on average and by more than one point in 90 areas. The ranking of areas stays almost the same in every variant (rank correlation at least 0.990).
5. **It reproduces the expected social gradient.** Turnout is 82.5% in high-status areas and 61.8% in very-low-status areas (MSS 2025). This is a plausibility check, not a finding of the thesis.
6. **Party second votes come through the same way.** The five parties above 5% citywide (Die Linke 25.7%, CDU 18.8%, AfD 16.2%, Greens 14.3%, SPD 12.1%) differ widely between areas: across the middle 80% of areas, Die Linke wins 12.7% to 43.6% and the Greens 4.8% to 22.6%, while SPD stays between 8.3% and 16.3%. The splitting choices move their shares by at most 0.37 points on average.

**What this changes.** Turnout and vote shares join density and social status in the reach comparison, as fifths of planning areas, with inference at area level ([turnout and votes in the reach comparison](../rq2_votes/report.md)).

Descriptive: no test, no watering read. Numbers: [`result.json`](result.json). Tables: [`data/processed/turnout_2026/`](../../data/processed/turnout_2026/). Definitions: [`analysis/turnout_crosswalk.py`](../../analysis/turnout_crosswalk.py). Inputs: [election files](../../data/raw/elections_2026/README.md).

![Turnout by planning area](turnout.png)

## How the counts are carried over

- **Postal votes.** Postal voters are counted only by postal district: 1,572 districts, each covering one to four polling precincts. Each district's votes go to its precincts in proportion to the voters there who were issued a postal ballot (A2). Every district had such voters.
- **Splitting precincts.** The 12,766 inhabited statistical blocks are cut along precinct boundaries. Each piece weighs its area times its planning area's residents per inhabited m², from the residents on 31 December 2024. A precinct's eligible voters and voters go to planning areas in proportion to these weights.
- **Boundary slivers.** 682 links that carry less than 0.1% of a precinct's weight are boundary noise and are dropped; this moves 78 eligible voters.
- **Votes.** Second votes are shared out and carried over the same way, with postal votes by the same key, for Die Linke, CDU, AfD, the Greens, SPD and all other parties together. Shares are of valid votes.
- **Turnout.** Turnout is allocated voters over allocated eligible voters. Areas with fewer than 300 allocated eligible voters are small and are left out of the summaries.

<!-- table totals -->
| Quantity | Value |
| --- | --- |
| Eligible voters (polling precincts) | 2,487,318 |
| Voters in person / by post | 1,096,931 / 749,413 |
| Turnout, Berlin | 74.2% |
| Eligible voters and voters after allocation | 2,487,318 / 1,846,344 |
| Planning areas with voters / small / summarised | 540 / 6 / 536 |
| Area turnout: lowest, median, highest | 49.4%, 75.1%, 86.4% |
| Area turnout: middle half | 68.6% to 79.7% |
<!-- end totals -->

## How precincts nest

<!-- table nesting -->
| Check | Value |
| --- | --- |
| Precincts with at least 99% of their weight in one area | 72.7% |
| Their share of eligible voters | 72.1% |
| Precincts split across 1 / 2 / 3 / 4 areas (links of at least 1%) | 1,848 / 611 / 73 / 10 |
| Median share of an area's eligible voters from whole precincts | 73.3% |
| Sliver links dropped (eligible voters moved) | 682 (78) |
| Inhabited block area inside a precinct | 99.999% |
<!-- end nesting -->

`from_whole_precincts` in the area table gives each area's share of eligible voters from precincts that lie wholly in it. Areas with a low share depend most on the split.

## Variants

Each variant changes one choice; the table compares area turnout with the main version for the 536 summarised areas.

<!-- table variants -->
| Variant | Mean change (pp) | 90th percentile (pp) | Largest change (pp) | Areas over 1 pp | Rank correlation |
| --- | --- | --- | --- | --- | --- |
| Inhabited area only, no residents | 0.24 | 0.60 | 4.2 (Herzbergstraße) | 30 | 0.998 |
| Resident classes of the blocks (5, 55, 550, 1,500) | 0.28 | 0.70 | 3.4 (Nonnendammallee) | 31 | 0.997 |
| Each precinct wholly to its main planning area | 0.47 | 1.08 | 8.3 (Britzer Garten) | 66 | 0.994 |
| Postal votes shared by eligible voters, not postal ballots | 0.55 | 1.33 | 6.7 (Graetschelsteig) | 90 | 0.990 |
<!-- end variants -->

## Second votes

Second votes (party list votes) decide the seats in the state parliament. The table gives each party's share of valid votes, across the 536 summarised areas; the largest mean change is the largest of the four variants above. The first votes and the district-assembly votes are not used.

<!-- table votes -->
| Second votes | Berlin | Median area | Middle 80% of areas | Range | Largest mean change in a variant (pp) | Rank correlation with turnout |
| --- | --- | --- | --- | --- | --- | --- |
| Die Linke | 25.7% | 22.9% | 12.7% to 43.6% | 6.3% to 57.5% | 0.32 | -0.19 |
| CDU | 18.8% | 18.0% | 8.3% to 31.9% | 4.5% to 51.5% | 0.37 | +0.30 |
| AfD | 16.2% | 15.0% | 6.0% to 29.6% | 2.5% to 49.3% | 0.31 | -0.43 |
| Greens | 14.3% | 12.8% | 4.8% to 22.6% | 2.4% to 33.5% | 0.26 | +0.60 |
| SPD | 12.1% | 11.9% | 8.3% to 16.3% | 5.7% to 19.6% | 0.16 | +0.10 |
| Other parties | 12.9% | 13.1% | 10.1% to 16.0% | 7.1% to 18.8% | 0.15 | -0.38 |
<!-- end votes -->

## Checks

- **Eligible voters per resident.** The median area has 0.65 eligible voters per resident of 2024; residents and allocated eligible voters have a rank correlation of 0.94.
  - **Low ratios:** the lowest is TXL (0.16), presumably because of the reception centre at the former airport, whose residents mostly cannot vote in a state election.
  - **Above one:** two areas exceed one slightly (Hirschgarten 1.02, Siedlung Kämmereiheide 1.00), within what splitting precincts and two years of growth allow.
- **Small areas.**
  - **No residents:** Pankower Tor and Landweg have no residents and no voters.
  - **Too few voters:** Blankenburger Süden, Güterbahnhof Grunewald, Gartenfeld and the Schumacher-Quartier have fewer than 300 eligible voters. Gartenfeld, a new quarter, has 189 eligible voters against 16 residents at the end of 2024.
- **Precinct turnout.** Turnout runs from 44.7% to 91.3% across precincts, and none exceeds 100% once postal votes are added.

<!-- table status -->
| Social status (MSS 2025) | Areas | Eligible voters | Turnout | Median area |
| --- | --- | --- | --- | --- |
| high | 86 | 363,447 | 82.5% | 82.1% |
| medium | 356 | 1,715,863 | 75.1% | 75.4% |
| low | 43 | 195,371 | 64.6% | 64.6% |
| very low | 50 | 211,649 | 61.8% | 62.3% |
<!-- end status -->

<!-- table extremes -->
|  | Planning area | Code | Turnout | Eligible voters |
| --- | --- | --- | --- | --- |
| Lowest | Gewerbegebiet Bitterfelder Straße | 10100205 | 49.4% | 625 |
| Lowest | Weiße Siedlung | 08100520 | 53.4% | 2,468 |
| Lowest | Treuenbrietzener Straße | 12601133 | 53.6% | 5,847 |
| Highest | Alter Schlachthof | 03601453 | 86.4% | 2,012 |
| Highest | Taunusstraße | 07300515 | 86.1% | 5,254 |
| Highest | Krumme Lanke | 06400838 | 85.9% | 6,004 |
<!-- end extremes -->

## Limits

- **Who counts.** Turnout is a share of eligible voters, and only German citizens may vote in a state election. Where many residents are not citizens, it describes a smaller part of the population; `eligible_per_resident` shows how much.
- **Timing.** The election came after the 2020–2025 watering seasons. Turnout stands for an area's civic participation, not for a measurement taken during the seasons.
- **Postal votes.** Sharing postal votes by postal ballots assumes those issued a ballot in a district voted at the same rate. The variant without this assumption is the largest change above.
- **Weights.** Residents per inhabited m² are assumed even within a planning area, and the block layer is the current one, not the layer on election day.
- **District elections.** The district-assembly results, with a wider electorate including EU citizens, are not used.
