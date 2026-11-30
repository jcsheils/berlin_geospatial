# RQ1 extensions, 30 November 2026

These fits finish the RQ1 list in the [analysis plan](../../docs/analysis_plan.md#rq1): a check of platform coverage, school holidays, and planning-area pooling. Each one changes a single thing in the [main hierarchical models](../rq1_hierarchical/report.md) and reports the heat and drought responses next to the main values. All 2020–2025 seasons had been inspected before these fits, so the results are exploratory. Every model that was fitted is reported. Code: [`analysis/rq1_extensions.py`](../../analysis/rq1_extensions.py); numbers: [`results.json`](results.json).

## Summary

| Model | Logs at 30 °C vs 25 °C | Logs at 35 °C vs 25 °C | 21 dry days vs none | 5 °C warmer: extra litres a day |
| --- | --- | --- | --- | --- |
| Main (143 Bezirksregionen) | 1.62 (1.45–1.80) | 2.62 (2.14–3.22) | 3.87 (3.04–4.93) | +1,162 (993–1,342) |
| Eight candidate outage days left out | 1.61 (1.44–1.79) | 2.62 (2.14–3.21) | 3.84 (3.02–4.90) | not refitted |
| School holidays added | 1.61 (1.45–1.79) | 2.57 (2.12–3.12) | 3.92 (3.05–5.03) | +1,137 (975–1,295) |
| 540 planning areas in place of Bezirksregionen | 1.63 (1.45–1.83) | 2.64 (2.13–3.28) | 3.93 (3.08–5.02) | +1,097 (889–1,308) |

Rate ratios from the events model, with 95% intervals. Extra litres combine both parts of the volume model, as in the main report.

None of the three checks moves the RQ1 answer. A day 5 °C warmer adds 1,100–1,160 L across Berlin in every version, 0.15–0.23% of young street trees' daily need. Every upper bound stays below the 1% smallest effect of interest.

## Platform coverage

No outage calendar exists, so a day with no log may mean that nobody watered or that the platform failed. The check refits the main events model and asks, for each season day, how likely a citywide zero is. It treats Bezirksregion-days as independent given the fitted random effects. The refit reproduces the main model's variances and heat curve.

- **Zero days.** 13 of 1,044 season days have no street-tree log: 2 in 2020, 5 in 2021, none in 2022, 4 in 2023, 2 in 2024 and none in 2025. The longest run is two days (3–4 April 2024). Twelve of them also have no log on any tree; on 30 September 2021 the only logs were on trees outside the street-tree inventory.
- **Plausible zeros.** Eight of the 13 fall in April or late September, when the model expects 2–7 logs across the city.
- **Candidate outages.** The check flags a day if the model gives a citywide zero a probability below 0.001, or if the day has at most 10% of at least 20 expected logs. Eight days qualify:

| Date | Logs | Expected | Probability of no log |
| --- | ---: | ---: | --- |
| 18 May 2020 | 1 | 129 | (low day) |
| 9 June 2020 | 0 | 134 | 2 × 10⁻¹⁹ |
| 5 September 2020 | 0 | 24 | 2 × 10⁻⁷ |
| 30 September 2020 | 2 | 28 | (low day) |
| 20 May 2021 | 2 | 27 | (low day) |
| 27 May 2021 | 0 | 16 | 2 × 10⁻⁵ |
| 28 August 2021 | 0 | 11 | 3 × 10⁻⁴ |
| 21 April 2023 | 0 | 12 | 1 × 10⁻⁴ |

18 May 2020 is the first day of the 2020 data, so it may hold only part of a day. Together the eight days would have carried 381 expected logs, 0.7% of the 52,884 logs modelled.

- **Refit without them.** Leaving the eight days out changes the heat and drought responses by at most 1.5% (summary table).
- **Caveat.** Citywide shocks such as rain at the usual watering hour make zeros more likely than independent Bezirksregion-days suggest. The probabilities serve as a screen, not a test. The conclusion holds either way: possible outages are rare and do not drive the results.

## School holidays

Berlin school holidays come from the KMK tables *Ferien im Schuljahr 2019/2020* to *2024/2025* (Berlin row, first and last day). Two indicators enter all three models alongside the public holidays:

- **Summer holidays:** 265 of the modelled days.
- **Other school holidays and free days:** Easter, the Friday after Ascension, Whitsun and 2 May 2025; 62 modelled days.

| Term | Events (rate ratio) | Any watering (odds ratio) | Litres on watering days (ratio) |
| --- | --- | --- | --- |
| Summer school holidays | 0.88 (0.63–1.24) | 0.86 (0.63–1.19) | 0.95 (0.85–1.06) |
| Other school holidays | 0.97 (0.65–1.43) | 0.75 (0.52–1.07) | 0.96 (0.82–1.12) |
| Public holiday | 1.20 (0.97–1.48) | 1.31 (1.01–1.68) | 1.21 (1.12–1.31) |

- **No clear school-holiday effect.** Every interval includes 1. Summer holidays lean towards less logging, as if some volunteers leave the city, but the intervals are wide.
- **Why the intervals are wide.** Berlin's summer holidays start between 24 June and 24 July across the six seasons. The day-of-season spline and the year effects absorb most of that variation.
- **Heat response unchanged.** The heat and drought responses and the warmer-day result barely move.

## Planning areas

The same three models with partial pooling over Planungsräume instead of Bezirksregionen.

- **Units.** 540 planning areas have street-tree stock (2 of 542 have none). The panel has 563,760 area-days.
- **Sparse data.** 86 areas logged nothing in six seasons, and 242 (45%) have fewer than 30 logs. Their heat slopes are not identified locally and stay close to the citywide value.
- **More local variation.** Compared with Bezirksregionen:
  - baseline rate SD 1.92 (against 1.76);
  - heat-slope SD 0.27 per 5 °C (against 0.19);
  - SD of each area's level from season to season 1.24 (against 0.91).
  Among areas with enough logs, the rate ratio from 25 to 30 °C runs from about 0.9 to 2.9.
- **Events.** The citywide heat and drought responses match the main model (summary table).
- **Volume parts.** The two parts split the response differently. In a smaller area a watering day holds fewer logs, so more of the heat response shows as extra watering days and less as extra litres per watering day:

| Against 35 °C vs 25 °C | Bezirksregionen | Planning areas |
| --- | --- | --- |
| Any watering (odds ratio) | 3.33 (2.59–4.30) | 2.64 (2.08–3.35) |
| Litres on watering days (ratio) | 1.29 (1.19–1.40) | 1.14 (1.09–1.20) |

- **Combined litres.** The combined result agrees: a day 5 °C warmer multiplies logged litres by 1.55 (1.45–1.66), against 1.59 in the main model.
  - That is +1,097 L a day (889–1,308), or 0.15–0.22% of need (upper bound 0.18–0.26%).
  - Fitted levels stay within 5% of the observed ones (events 1.049, litres 0.970).
- **Main pooling level.** Bezirksregion pooling stays the main specification: planning areas add local detail, but almost half of them log too little to estimate their own heat slope.

## Limits

- **Holiday dates.** The KMK tables were published between 2018 and 2023. Berlin could have changed a date later; the 2025 dates match those on schulferien.org.
- **Outage screen.** The candidate-outage rule screens; it does not establish outages. The platform keeps no record of downtime.
- **Main-model limits.** The limits of the main models apply in full: logged rather than actual water, current stock, one weather station, approximate inference, and no causal claim.
