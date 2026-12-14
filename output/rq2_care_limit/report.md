# Do volunteers step in when municipal watering stops? 14 December 2026

**Question.** Berlin's districts stop watering young street trees 5 to 12 years after planting. Do volunteers then water these trees more?

**Answer.**

1. **There is no sign of it.** The main comparison gives +0.71 points (95% −0.95 to 2.19), which is inconclusive. The same comparison two years earlier, when no district stops, gives nearly the same (+0.61).
2. **A wider model looks significant, but fails its check.** All ten stated limits together give +0.85 points (0.31 to 1.48). False limits set three years too early give +0.57 points, and a slightly larger ratio than the real ones. The result reflects how logging falls with tree age in different districts, not the end of municipal watering.
3. **In practice volunteers do not replace municipal watering.** In the last year of municipal watering, 1.8% of trees have a logged watering; in the first year after, also 1.8%. The main interval rules out that volunteers pick up more than about 2 of 100 trees that lose municipal watering.

This is exploratory. Logs do not show unlogged watering.

**Files.** Numbers: [`result.json`](result.json). Definitions: [`analysis/rq2_care_limit.py`](../../analysis/rq2_care_limit.py). Limits and sources: [municipal care limits](../../docs/municipal_care_limits.md).

## Around the limit

All ten districts with a stated limit, seasons 2020–2025:

<!-- table around -->
| Season | Trees and seasons | Any log | Three or more log days | Litres per 100 trees |
| --- | ---: | ---: | ---: | ---: |
| 4 years before | 14,497 | 1.9% | 0.8% | 421 |
| 3 years before | 14,922 | 1.9% | 0.8% | 345 |
| 2 years before | 16,269 | 2.1% | 0.7% | 316 |
| 1 year before | 16,751 | 1.9% | 0.8% | 342 |
| Last year of municipal watering | 17,764 | 1.8% | 0.8% | 368 |
| 1 year after | 18,178 | 1.8% | 0.7% | 318 |
| 2 years after | 19,512 | 1.9% | 0.7% | 323 |
| 3 years after | 20,036 | 1.4% | 0.5% | 255 |
| 4 years after | 21,873 | 1.1% | 0.4% | 211 |
| 5 years after | 22,317 | 1.1% | 0.3% | 151 |
<!-- end around -->

Logging does not rise when municipal watering stops. Three or more years later it falls.

## Estimates

<!-- table limit -->
| Estimate | Change when municipal watering stops | 95% interval |
| --- | ---: | ---: |
| **Main:** stop at 10 against go on to 12 years | +0.71 points | −0.95 to 2.19 |
| Same comparison two years earlier (placebo) | +0.61 points | −1.10 to 2.13 |
| All ten stated limits | +0.85 points | 0.31 to 1.48 |
| All ten limits, as a ratio (added) | 1.26× | 1.02 to 1.58 |
| False limits three years early (added) | +0.57 points; 1.32× | not computed |
<!-- end limit -->

- **Main comparison.** Change in the watered share from ages 9–10 to 11–12 in Neukölln, Treptow-Köpenick, Lichtenberg and Reinickendorf (stop at 10 years), minus the same change in Friedrichshain-Kreuzberg and, from 2023, Tempelhof-Schöneberg (go on to 12 years). The shares fall in both groups: from 0.88% to 0.71%, and from 3.35% to 2.48%.
- **Why it is inconclusive.** Only two districts go on to 12 years, with 7,221 of the 40,834 tree-seasons. The smallest detectable effect is 0.8–1.1 points, about the size of the whole watered share (1.15%).
- **Regular care and litres.** Three or more log days: −0.08 points (−0.63 to 0.46). Litres: −154 per 100 trees (−392 to 55). Neither points to stepping in.
- **Leaving out one district** moves the main estimate between +0.47 and +1.02 points.

## Checks added after the run

The wider model was significant while the placebo was as large as the main result, so three checks were added:

- **As a ratio.** Shares fall by more points where they start higher. On a ratio scale the estimate is 1.26 (1.02–1.58).
- **Limits shuffled between districts.** 0.5% of random reassignments give an effect in points at least as large as the real one, but 13% do on the ratio scale. With ten districts, this is the more honest test.
- **False limits three years too early.** Using only trees still watered by their district: +0.57 points and a ratio of 1.32. A real response would start at the limit, not before it.

## Limits

- **District statements are not delivery records.** The stated limits come from answers given in 2019–2023, and districts may water more or fewer trees in practice.
- **Limits changed.** Tempelhof-Schöneberg moved from 10 to 12 years and Pankow states 12 in 2022 and 11 in 2023. The main comparison leaves out the unclear seasons and Pankow.
- **Known before the run.** Citywide shares for ages 4–10 and 11–20 had been tabulated, but never by district limit.
- **Trees removed before 2026 are missing.**
