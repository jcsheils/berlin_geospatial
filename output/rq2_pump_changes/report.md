# Does watering change after a pump is repaired or fails? 14 December 2026

**Question.** Street trees near a working street pump are watered far more often than trees without one. Does watering rise when a pump is repaired, and fall when one fails?

**Answer.**

1. **The result is inconclusive.** Trees were watered 1.22 times as often with a working pump as without one in the 8 weeks around a change (95% 0.79 to 1.86), and 1.20 times as often in the next full season (0.78 to 1.93). The direction fits, but no difference is also possible.
2. **An effect as large as the gap between trees is unlikely.** Within the same planning area, young trees with a working pump nearby are watered about 2.3 times as often as those without one ([reach](../rq2_reach/report.md)). Both intervals end below 2, though late dates could hide a larger effect. The smaller gap between a working and a broken pump, about 1.7 times, is not ruled out.
3. **Better dates would help more than more analysis.** OpenStreetMap shows when somebody recorded a change, not when the pump changed. Official repair dates remain the way to settle this.

This is exploratory. It uses open data as a first version of the planned pump analysis.

**Files.** Numbers: [`result.json`](result.json). Definitions: [`analysis/rq2_pump_changes.py`](../../analysis/rq2_pump_changes.py). Pump data: [status panel](../pump_status/report.md).

## How it works

- **Affected trees.** Street trees of every age within 200 m of the changed pump, with no other working pump in that distance.
- **Comparison trees.** Street trees near pumps whose status stayed the same on the same dates: still broken for repairs, still working for failures.
- **Estimate.** Waterings after against before, divided by the same ratio among comparison trees. A failure is turned round, so every ratio reads "with a working pump against without".
- **What could be detected.** Before any affected tree was looked at, the same changes were assigned at random to pumps that did not change. Only a ratio of 1.86 (8 weeks) or 2.33 (next season) would be found reliably. The size of interest was 1.25.

## Results

<!-- table changes -->
| Watering with a working pump against without | Changes | With any log | Ratio (95% interval) |
| --- | ---: | ---: | ---: |
| **All changes**, 8 weeks | 256 | 72 | 1.22 (0.79 to 1.86) |
| Repairs only, 8 weeks | 127 | 44 | 1.31 (0.72 to 2.24) |
| Failures only, 8 weeks | 129 | 28 | 1.03 (0.59 to 1.81) |
| Trees watered, not waterings, 8 weeks | 256 | 72 | 1.23 (0.84 to 1.74) |
| **All changes**, next season | 172 | 59 | 1.20 (0.78 to 1.93) |
| Repairs only, next season | 98 | 35 | 1.18 (0.70 to 2.21) |
| Failures only, next season | 74 | 24 | 1.26 (0.55 to 2.94) |
| Trees watered, not waterings, next season | 172 | 59 | 1.25 (0.78 to 1.83) |
<!-- end changes -->

Only 72 of 256 changes in the short run, and 59 of 172 in the next season, have any logged watering nearby. This is why the intervals are wide.

## Checks

<!-- table checks -->
| Check | Changes | With any log | Ratio (95% interval) |
| --- | ---: | ---: | ---: |
| Trees that keep another working pump, 8 weeks | 177 | 42 | 1.00 (0.56 to 1.93) |
| Same pumps, false date 8 weeks early, 8 weeks | 227 | 72 | 0.87 (0.65 to 1.14) |
| Trees within 100 m, 8 weeks | 251 | 45 | 2.28 (0.90 to 4.56) |
| Changes backed by a check on the day, 8 weeks | 212 | 61 | 1.44 (0.89 to 2.25) |
| Comparison trees in the same district, 8 weeks | 221 | 63 | 1.27 (0.75 to 2.10) |
| Trees that keep another working pump, next season | 111 | 45 | 0.98 (0.37 to 2.19) |
| Trees within 100 m, next season | 167 | 35 | 0.91 (0.36 to 2.38) |
| Comparison trees in the same district, next season | 164 | 57 | 1.10 (0.74 to 1.71) |
<!-- end checks -->

- **Trees that keep another working pump** show no change, as expected if pumps matter. Their intervals are wide too.
- **The 100 m check is unstable:** 2.28 in 8 weeks, 0.91 in the next season.

<!-- table weeks -->
| Weeks from the change | Ratio to the 4 weeks before it (95% interval) |
| --- | ---: |
| −12 to −8 | 1.64 (1.09 to 2.34) |
| −8 to −4 | 1.37 (0.82 to 2.01) |
| 0 to 4 | 1.20 (0.71 to 2.00) |
| 4 to 8 | 0.74 (0.35 to 1.19) |
| 8 to 12 | 1.35 (0.56 to 3.51) |
<!-- end weeks -->

The weeks before a change differ from each other as much as the weeks after it. The ratio is already 1.64 in weeks −12 to −8, before any recorded change, so part of the short-run pattern has nothing to do with the pump.

## Is the pump status itself right?

The city counted its emergency wells in 2026: 1,536 work and 435 do not, so 22.1% are out of order ([Drucksache 19/26121](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-26121.pdf), 4 June 2026). In OpenStreetMap it is 23.8% of the pumps with a known status, and the districts rank similarly (rank correlation 0.61). OpenStreetMap gives no status for 396 pumps. The positions of federal wells may not be published, so the two lists cannot be matched pump by pump. Numbers: [`official_comparison.json`](../pump_status/official_comparison.json).

The same answer says that the state budget holds no money in 2026 for maintaining these wells, or for repairing those owned by the state. Federal funds still pay for repairs of federal wells. What a repair brings is therefore an open budget question, not only a research one.

## Limits

- **Dates.** A change recorded late mixes the two periods and pulls the ratio towards 1.
- **Who records.** Volunteers who water may also report pumps, so a report can follow from more use.
- **Logs only.** Watering that nobody logged is not seen.
- **Distance** is a straight line.
