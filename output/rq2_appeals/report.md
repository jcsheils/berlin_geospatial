# Do public appeals to water street trees raise logged watering? 17 December 2026

**Question.** In dry spells, the Senate and the district offices ask residents to water street trees. Does an appeal raise logging on the platform? The [November design](../../docs/revised_research_design_2026_11.md) lists this as an optional RQ2 lever. Dated appeals were to enter the RQ1 daily panel with weather held fixed, and the design warned that identification is weak because appeals follow heat.

**Answer.**

1. **No sign that district appeals raise logging in their district.** In the week after an appeal, the issuing district's logs rise no more than those of the rest of the city on the same days: 1.00 times (95% 0.73 to 1.28), p 0.86. That comparison rests on 15 appeals by eight districts. A rise of more than about 28% is unlikely. An effect of 1.47 times could have been detected.
2. **The model version is larger but unresolved.** Set against the RQ1 events model, which holds weather, season, weekday and region fixed, the week after a district appeal has 1.20 times the logs expected (0.91 to 1.57), Holm p 0.39. The gap between the two designs points to something citywide in those weeks that the weather terms miss, such as drought coverage in the news. The same-days design cancels that, so it is the better guide.
3. **The Senate's one citywide appeal is unresolved.** In the week after 18 June 2025, logs were 1.60 times what the model expects (1.00 to 2.55), p 0.051, Holm p 0.15. With one appeal and no comparison group, this cannot be told apart from the drought news of that week, which also prompted the appeal.
4. **No anticipation and no delayed rise.** Logs do not rise in the week before district appeals, in either design. Day by day, the district's share stays within the range of placebo dates from two weeks before to two weeks after.

**Reading.** The platform logs only part of all watering. Appeals ask residents to water, not to log, so an appeal could raise watering that nobody logs. This test covers logged care only. The appeals are press releases, and coverage in other channels is unknown. All of this is exploratory: every season had been inspected before, though no log had been tabulated against an appeal date.

Numbers: [`result.json`](result.json); detectable effects before the estimates: [`design.json`](design.json). Appeals: [`data/raw/watering_appeals/`](../../data/raw/watering_appeals/README.md). Code: [`analysis/rq2_appeals.py`](../../analysis/rq2_appeals.py).

## Appeals

Three searches of the Berlin press portal for April–September 2020–2025 gave 40 candidate releases after screening by headline. Of these:
- 22 are appeals: 16 explicit requests to water and 6 softer calls, such as lending watering bags or welcoming more watering;
- 2 are single local events;
- 16 are about something else.

Twenty-one appeals came from districts and one from the Senate. Five district appeals, from 20 to 27 April 2020, came before the platform's first log on 18 May 2020. That leaves 16 district appeals and the Senate appeal.

## Designs

- **M, the RQ1 model.** The [main events model](../rq1_hierarchical/report.md) counts daily logs on street trees in 143 Bezirksregionen, with its curves for heat, dry days and rain, its calendar terms and its region effects. Three indicators are added:
  - days 0–6 after a district appeal, in that district's regions;
  - days −7 to −1 before such an appeal, as a lead;
  - days 0–6 after the Senate appeal, everywhere.

  Intervals are sandwich intervals over 14-day blocks. Seven days in June 2023 have incomplete rain records and are left out, as in the main model.
- **W, the same days elsewhere.** For each district appeal, the district's logs in days 0–6 are set against its days −14 to −1. The same windows in the rest of the city serve as the comparison, and the 2×2 tables are pooled with the Mantel–Haenszel rate ratio. Weather and citywide news fall on both sides and cancel. A district with an appeal or event of its own within 20 days is left out of the rest of the city. The p-value and the detectable effect come from placebo dates:
  - each placebo date is in the same district and season and at least 21 days from the district's own appeals;
  - 2,000 draws take one placebo date per appeal;
  - the detectable effect is 2.8 times the placebo standard deviation.

  The interval comes from resampling appeals. One appeal (Charlottenburg-Wilmersdorf, 17 April 2023) had no district log in the two weeks before and is left out.

The detectable effects were written to `design.json` before any estimate was computed: 1.48 for M's district term, 1.95 for the Senate term and 1.47 for W.

A first design run dropped three W appeals. Two of them, both in June 2023, fell to the model's weather filter, which W had inherited but does not need. The filter was removed before the estimates were run, and both appeals came back. The third is the April 2023 appeal above.

## Tests

The three tests are Holm-adjusted.

<!-- table tests -->
| Test | Rate ratio (95%) | Detectable | p | Holm p |
| --- | ---: | ---: | ---: | ---: |
| M. Days 0–6 after a district appeal, in its Bezirksregionen (RQ1 model) | 1.20 (0.91–1.57) | 1.48 | 0.19 | 0.39 |
| M. Days 0–6 after the Senate appeal, citywide (RQ1 model) | 1.60 (1.00–2.55) | 1.95 | 0.05 | 0.15 |
| W. District against the rest of the city, week after against two weeks before | 1.00 (0.73–1.28) | 1.47 | 0.86 | 0.86 |
<!-- end tests -->

## Checks

<!-- table checks -->
| Check | Appeals | Rate ratio (95%) | Placebo dates, 95% | p |
| --- | ---: | ---: | ---: | ---: |
| W, all district appeals | 15 | 1.00 (0.73–1.28) | 0.75–1.28 | 0.86 |
| W, explicit appeals only | 10 | 0.89 (0.60–1.13) | 0.69–1.42 | 0.49 |
| W lead: days −7 to −1 against −21 to −8 | 13 | 1.01 (0.82–1.27) | 0.70–1.40 | 0.86 |
| M lead: days −7 to −1 before a district appeal | — | 1.11 (0.83–1.48) | — | 0.48 |
<!-- end checks -->

Explicit appeals alone show no more than all appeals. The lead check needs days −21 to −1 inside the season, so three April appeals drop out of it.

## Day by day

![Logs in the issuing district against the rest of the city, by day from the appeal](appeals_by_day.png)

Each point is the Mantel–Haenszel ratio for one day against days −14 to −1, pooled over the 15 appeals. The band holds 95% of placebo dates. Single days swing between 0.6 and 1.7, well within the band, and there is no step at day 0.

## Each appeal

Logs per day on street trees, two weeks before against the week after. "Ratio" is the district's change divided by the change in the rest of the city.

<!-- table appeals -->
| Date | District | Appeal | District, before | District, after | Rest, before | Rest, after | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020-06-26 | Friedrichshain-Kreuzberg | soft | 10.2 | 18.4 | 93 | 85 | 1.98 |
| 2021-06-09 | Tempelhof-Schöneberg | explicit | 6.9 | 10.7 | 22 | 54 | 0.64 |
| 2021-06-21 | Friedrichshain-Kreuzberg | explicit | 16.1 | 26.3 | 99 | 124 | 1.30 |
| 2022-04-19 | Charlottenburg-Wilmersdorf | soft | 1.7 | 10.1 | 16 | 61 | 1.59 |
| 2022-06-22 | Mitte | explicit | 18.1 | 17.7 | 107 | 131 | 0.80 |
| 2022-07-14 | Marzahn-Hellersdorf | soft | 1.4 | 1.9 | 101 | 177 | 0.78 |
| 2023-06-14 | Tempelhof-Schöneberg | explicit | 12.9 | 6.3 | 93 | 35 | 1.28 |
| 2023-06-28 | Mitte | explicit | 9.4 | 1.7 | 23 | 23 | 0.19 |
| 2024-04-19 | Friedrichshain-Kreuzberg | explicit | 1.5 | 1.4 | 4 | 3 | 1.30 |
| 2024-05-16 | Charlottenburg-Wilmersdorf | soft | 5.5 | 3.3 | 21 | 20 | 0.63 |
| 2025-05-07 | Friedrichshain-Kreuzberg | soft | 1.8 | 3.0 | 13 | 21 | 1.02 |
| 2025-05-23 | Tempelhof-Schöneberg | explicit | 9.5 | 0.6 | 18 | 8 | 0.13 |
| 2025-06-30 | Reinickendorf | explicit | 2.8 | 6.1 | 52 | 106 | 1.09 |
| 2025-07-01 | Lichtenberg | explicit | 1.8 | 2.6 | 57 | 97 | 0.84 |
| 2025-07-04 | Steglitz-Zehlendorf | explicit | 11.1 | 9.9 | 75 | 57 | 1.17 |
<!-- end appeals -->

Single appeals swing widely, from 0.13 to 1.98, because the counts in one district and one week are small. The pooled ratio is the measure to read.
