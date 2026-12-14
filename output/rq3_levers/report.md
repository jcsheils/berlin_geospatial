# Do young trees survive better near a pump, or while the city still waters? 14 December 2026

**Question.** Were young street trees removed less often near a working pump, or in districts that still water them? Neither comparison needs watering logs, so water that nobody logged counts too.

**Answer.**

1. **Pumps: inconclusive.** Of young trees near a working pump, 1.00% were removed within a year, against 1.16% of similar trees without one in the same planning area. The difference of −0.16 points (95% −0.61 to 0.24) covers both no difference and one as large as the size of interest, 0.5 points.
2. **Municipal care limit: no usable answer.** +0.17 points (−2.05 to 2.46). One year of removals is far too little for this comparison.
3. **One check comes close to a difference.** Matched on genus as well, trees near a pump were removed 0.40 points less often (−0.83 to 0.01). It is one of eight comparisons and drops 46% of the trees near a pump, so it is a reason to repeat the test with more years, not a finding.

This is exploratory: one year of removals, 2025 to 2026, for any reason, building work included.

**Files.** Numbers: [`result.json`](result.json). Definitions: [`analysis/rq3_levers.py`](../../analysis/rq3_levers.py).

## Near a working pump

<!-- table pumps -->
| Comparison within planning area and planting year | Trees | Removed | Comparison trees removed | Difference in points (95%) | Smallest detectable |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Working pump within 200 m against none, ages 0–15** | 10,642 | 1.00% | 1.16% | −0.16 (−0.61 to 0.24) | 0.7–1.0 |
| The same, also matched on genus group | 7,665 | 0.78% | 1.18% | −0.40 (−0.83 to 0.01) | 0.8–1.1 |
| The same, only trees past municipal watering | 3,836 | 0.81% | 1.25% | −0.44 (−1.19 to 0.24) | 1.1–1.6 |
| The same, ages 16–40 | 33,610 | 1.43% | 1.39% | +0.04 (−0.27 to 0.35) | 0.4–0.6 |
| Only a broken pump against a working one, ages 0–15 | 2,310 | 1.21% | 1.27% | −0.06 (−1.09 to 0.75) | 1.4–2.0 |
<!-- end pumps -->

- **Older trees** depend less on watering and show no difference (+0.04), as they should.
- **Only a broken pump** against a working one: no difference, with a wide interval.
- **Detectability** was computed first, from the sample size and the known overall removal rate (1.51% a year). Only differences of 0.7 to 1.0 points would be found reliably, so a difference of 0.5 would usually have been missed.

## At the end of municipal watering

Change in yearly removals with age in districts that stop watering after 10 years (Neukölln, Treptow-Köpenick, Lichtenberg, Reinickendorf), minus the same change in districts that go on to 12 years (Friedrichshain-Kreuzberg, Tempelhof-Schöneberg).

<!-- table limit -->
| Ages compared | Watering stops at 10 | Goes on to 12 | Difference in points (95%) | Smallest detectable |
| --- | ---: | ---: | ---: | ---: |
| **Ages 9–10 to 11–12** | 1.61% → 1.45% | 1.83% → 1.49% | +0.17 (−2.05 to 2.46) | 2.2–3.1 |
| Ages 8–10 to 11–13 | 1.11% → 1.36% | 1.55% → 2.03% | −0.23 (−2.04 to 1.36) | 1.7–2.4 |
| Two years earlier: ages 7–8 to 9–10 | 0.87% → 1.61% | 1.56% → 1.83% | +0.49 (−1.54 to 2.54) | 2.4–3.4 |
<!-- end limit -->

Leaving out Tempelhof-Schöneberg moves the main estimate to −3.32 points. With only two districts on one side, it depends on single districts.

## What it means

The survival data cannot show yet whether pumps or longer municipal care keep young trees alive. Four years of removals, as in the [four-year plan](../../docs/rq3_four_year_survival_protocol.md), would narrow both intervals. That needs the yearly tree tables requested from CityLAB.

## Limits

- **Removal is not death from drought.** Building work, storms and disease count too.
- **Nearby is not used.** A pump within 200 m does not mean that anybody watered the tree.
- **Places differ.** Pumps stand in denser areas. Matching within planning area and planting year removes only part of that.
