# Crown health of watered young street trees, 2020 to 2025

This report gives the result of the [crown-health plan](../../docs/rq3_crown_health_protocol.md), which was frozen on 24 November 2026 before any aerial image was read. It lists every planned comparison, including those close to zero. Numbers: [`check.json`](check.json), [`design.json`](design.json), [`outcome.json`](outcome.json). Departures from the plan: [deviation note](../../docs/rq3_crown_health_deviation.md).

## Answer

**The result is inconclusive.** Young street trees with sustained logged care gained 0.0055 NDVI more than comparable trees that were never watered. The 95% interval runs from −0.0016 to 0.0123, so it includes no difference.

- **What the data rule out.** A gain above 0.0123 NDVI, about three years of normal crown development (0.0037 NDVI per year of age).
- **What they leave open.** Both no gain and the smallest gain of interest, 0.0019 NDVI or half a year of crown development.
- **How to read it.** The data could not settle the question. They do not show that watering has no effect.

## What was compared

- **Outcome.** The change in crown greenness between the aerial flights of August 2020 and August 2025: the mean NDVI of sunlit vegetation pixels within 2 m of the tree position.
- **Trees.** Street trees planted from 2005 to 2019 that still stood in the 2025 inventory. Of these, 965 had occasional, 668 repeated and 152 sustained care; 45,775 were never watered.
- **Comparison.** Trees in the same planning area, and of the same planting year and genus group. The estimate is the gain from no care to sustained care implied by the trend over the four levels.
- **Does greenness reflect condition?** Yes, weakly. Trees whose greenness fell were more likely to be removed within the next year: 0.48 percentage points per standard deviation (95% 0.23 to 0.72), against 1.44% removed overall.

## Every comparison

Differences are in NDVI unless stated. Unless the row says otherwise, the estimate is the gain from no care to sustained care. Intervals resample planning areas 5,000 times. The comparisons share trees, so they are not independent tests and cannot be counted as votes.

![Every comparison with its 95% interval](comparisons.png)

<!-- results table: written by analysis/rq3_crown_health_report.py -->
| Comparison | Trees with care | Difference | 95% interval | Interval includes zero |
| --- | ---: | ---: | --- | --- |
| **Primary.** Trend over levels of care, 2 m disc | 1,785 | +0.0055 | −0.0016 to +0.0123 | yes |
| **Check.** Change before the platform, 2015–2020, trees planted by 2014 | 876 | −0.0018 | −0.0115 to +0.0081 | yes |
| **Check.** Older trees, aged 16–40 | 2,461 | +0.0014 | −0.0045 to +0.0066 | yes |
| **Check.** Primary minus 2015–2020, trees in both | 874 | +0.0094 | −0.0070 to +0.0259 | yes |
| S1. Crown core, 1 m disc | 1,702 | +0.0066 | −0.0013 to +0.0142 | yes |
| S2. Wider disc, 3 m | 1,802 | +0.0051 | −0.0012 to +0.0115 | yes |
| S3. Occasional care only | 965 | +0.0023 | −0.0026 to +0.0072 | yes |
| S3. Repeated care only | 668 | +0.0016 | −0.0044 to +0.0080 | yes |
| S3. Sustained care only | 152 | +0.0118 | −0.0005 to +0.0224 | yes |
| S4. Any log | 1,785 | +0.0026 | −0.0013 to +0.0065 | yes |
| S5. 500 L or more in a season | 148 | +0.0041 | −0.0089 to +0.0157 | yes |
| S6. Logs in the dry 2022 season | 805 | −0.0001 | −0.0046 to +0.0049 | yes |
| S7. Trees watered before the 2020 flight added | 2,651 | +0.0022 | −0.0009 to +0.0055 | yes |
| S8. Exact matching, any log | 1,785 | +0.0023 | −0.0017 to +0.0063 | yes |
| S9. 2025 greenness adjusted for 2020 greenness | 1,785 | +0.0006 | −0.0044 to +0.0053 | yes |
| S10. Canopy fraction (a share, not NDVI) | 1,956 | +0.0102 | −0.0124 to +0.0340 | yes |
| S11. Mean NDVI of the whole disc | 1,956 | +0.0052 | −0.0040 to +0.0142 | yes |
| S12. Minus the change in the 3–5 m ring | 1,338 | −0.0015 | −0.0089 to +0.0053 | yes |
| S13. Adjusted for the shift of roofs and paving | 1,784 | +0.0054 | −0.0017 to +0.0122 | yes |
| S14. Without shaded discs | 1,510 | +0.0078 | +0.0008 to +0.0147 | **no** |
| S15. Trees planted by 2014 | 976 | +0.0042 | −0.0046 to +0.0128 | yes |
| S16. Green share 2020–2023 (a share, not NDVI) | 1,337 | +0.0001 | −0.0014 to +0.0018 | yes |
<!-- end of results table -->

**Survivor bounds (S17).** Trees removed before 2025 are missing. Under six assumptions about them, the estimate ranges from +0.0034 to +0.0069, and the widest interval runs from −0.0033 to +0.0134. In one of the six, where more never-watered trees were lost and lost trees looked worst, the interval just excludes zero (0.0002 to 0.0134).

**Not yet possible (S18).** The comparison without survivor selection needs CityLAB's 2020 tree table.

## What the checks say

- **Four checks take the estimate to about zero.**
  - Adjusting for greenness in 2020 (S9, +0.0006).
  - Subtracting the change in the ring around the tree (S12, −0.0015). Part of the primary difference may belong to the surroundings, not the crown. This check covers fewer trees, 1,338 instead of 1,785.
  - Logs in the dry 2022 season, when water should matter most (S6, −0.0001).
  - The colour images of 2020 and 2023 (S16, +0.0001).
- **One interval excludes zero.** Without shaded discs the estimate is +0.0078 (S14). It is one of 18 secondary rows, was not the planned test, and the plan makes no significance claim for it.
- **No sign of selection, but a weak test of it.** Trees planted by 2014 showed no gap before the platform began, and older trees show almost none. Both intervals are wide enough to hide a gap as large as the primary estimate.
- **Sustained care alone has the largest estimate for any level, +0.0118 (S3).** It rests on 152 trees. The planned interval just includes zero; the cluster-robust interval reported alongside (0.0007 to 0.0229) does not.

## Why a clear answer was unlikely

The design stage measured the spread of the data before any comparison by care. With these trees, the test could detect a difference of 0.0075 to 0.0108 NDVI with 80% power, four to six times the smallest gain of interest. If the true gain were exactly that smallest gain, the test had a 7–10% chance of finding it. If there were no difference at all, it had a 12–17% chance of ruling that gain out.

More model variants on the same trees cannot change this. Better evidence needs other data: the 2020 tree table, more trees with sustained care, or a controlled comparison.

## Use in the thesis

- The result is reported as inconclusive, with the whole table.
- The models are not changed further in search of significance.
- [RQ4](../../docs/rq4_targeting_design.md) uses the interval as a range and does not assume that care improves crowns.

## Limits

- **Self-selection.** Residents choose which trees to water, so differences are associations.
- **Survivors only.** The trees are those standing in 2025.
- **Logged care only.** Municipal and unlogged watering also reach both groups, which pulls differences towards zero.
- **Different cameras and days.** Roofs and paving shifted by +0.10 NDVI between 2020 and 2025, far more than the differences of interest. Thresholds per flight and planning-area effects absorb shifts common to an area; S13, which adjusts for the local shift, leaves the estimate unchanged.
- **Small doses.** The median watered tree receives 60 L a season, against 1,400–2,600 L in district guidance for young trees.
