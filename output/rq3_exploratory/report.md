# RQ3 exploratory tests, 29 November 2026

These eight tests look where watering should show most clearly if it helps trees: in the summer of each aerial flight, among the youngest trees, with more litres and with repeated care. No plan written before the data were seen includes them, so they are exploratory. All eight are reported. P-values are Holm-adjusted across the eight. Code: [`analysis/rq3_exploratory.py`](../../analysis/rq3_exploratory.py); numbers: [`results.json`](results.json).

## Results

Crown estimates are changes in NDVI of sunlit vegetation pixels in the 2 m disc; x3 uses green share from the colour images. Survival estimates are differences in one-year removal risk, in percentage points; negative means fewer removals among watered trees. Intervals come from resampling planning areas (2,000 draws).

| Test | Watered | Compared | Estimate | 95% interval | p | Holm p | Favours watering |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| x1 Watered in the 2025 season, NDVI 2020–2025 | 385 | 45,775 | +0.0070 | −0.0040 to 0.0173 | 0.20 | 0.98 | yes |
| x2 Watered in 2020 before the flight, NDVI 2015–2020 | 423 | 34,040 | +0.0033 | −0.0061 to 0.0120 | 0.47 | 1.00 | yes |
| x3 Watered in the 2023 season, green share 2020–2023 | 442 | 46,017 | +0.0003 | −0.0022 to 0.0028 | 0.83 | 1.00 | yes, barely |
| x4 Per tenfold more litres, watered trees only | 1,785 | — | −0.0006 | −0.0088 to 0.0062 | 0.87 | 1.00 | no |
| x5 Levels of care, trees aged 1–5 in 2020 | 809 | 11,165 | +0.0074 | −0.0028 to 0.0175 | 0.15 | 0.92 | yes |
| x6 Survival, any log, trees aged 0–5 | 349 | 6,022 | −0.21 pp | −1.37 to 0.90 | 0.60 | 1.00 | yes |
| x7 Survival, three or more log days in a season | 885 | 18,475 | −0.30 pp | −1.14 to 0.40 | 0.10 | 0.69 | yes |
| x8 Survival, logs in two or more seasons | 583 | 14,383 | −0.50 pp | −1.13 to 0.33 | 0.03 | 0.23 | yes |

P-values come from cluster-robust standard errors by planning area. The resampled intervals are wider for the survival tests because removals are rare: x8 rests on 3 removals among 583 watered trees (0.51%, against 1.01% for matched controls).

## Reading

- **No test is significant after correction.** The lowest Holm p is 0.23, for x8. Its unadjusted interval excludes zero (−0.94 to −0.05), but the resampled interval does not.
- **Most estimates point towards watering helping.** Seven of the eight favour watered trees, as do most rows of the planned crown and survival tests. The tests share trees, so these directions are not independent votes and cannot be counted as a sign test.
- **Larger amounts of water show no gain.** Among watered trees, more litres went with no greener crowns (x4). A real watering effect would usually show more strongly at higher volumes.
- **Selection remains the main alternative.** In the planned one-year test, older trees (16–40) show a removal gap as large as young trees' (−0.30 pp), although they depend far less on watering. Watered trees may stand in places where trees do well anyway.

## What would strengthen the evidence

- The four-year survival test with CityLAB's 2020–2024 tables: about 6,500 watered trees and a detectable reduction of 0.47–0.66 pp a year.
- Felling reasons from the districts, to separate drought deaths from construction and safety removals.
- CityLAB's 2020 tree table, for the crown test without survivor selection (S18).
