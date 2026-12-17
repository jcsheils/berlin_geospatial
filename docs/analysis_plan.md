# Analysis plan, December 2026

*Updated 16 December 2026. This is the one current plan. It applies the [thesis proposal](proposal/README.md), and the [November revision](revised_research_design_2026_11.md) keeps the reasoning and feasibility counts behind it. The [results register](results_register.md) lists every run, whatever its result.*

## The thesis in brief

**Main question.** How should Berlin target support for volunteer tree watering, when volunteers respond to drought but supply little of the water young street trees need, and the benefit for trees is uncertain?

**Answer so far.**

1. **Volunteers respond to heat and drought.** A 30 °C day brings 1.6 times as many logs as a 25 °C day, and a 35 °C day 2.6 times. Effort builds as a drought goes on; it shows no sign of fading.
2. **The water is small against the need.** Logged water averages 1,986 L a day, 0.28–0.40% of what young street trees need. It would fully supply 139–199 of about 50,000 trees.
3. **Reach follows water access and density.** In the same planning area, young street trees without a working pump nearby are reached 0.44 times as often as trees with one. Whether repairing a pump brings more watering is unresolved, as is the difference by social status. Volunteers do not visibly step in when municipal watering ends.
4. **The effect on trees is unresolved.** The survival and crown-health tests are both inconclusive. None shows a benefit, and none rules out one that matters.
5. **So targeting matters, and it involves a trade-off.** Heat, water access and equity point to largely different trees.

| Question | Role | Status |
| --- | --- | --- |
| **RQ1. Response.** How does logged watering respond to heat, rain and drought, and how much of young street trees' need does it cover? | Core | **Done.** [Main models](../output/rq1_hierarchical/report.md), [extensions](../output/rq1_extensions/report.md), [benchmark](../output/rq1_benchmark/report.md), [long droughts](../output/rq1_long_drought/report.md) |
| **RQ2. Reach.** Does logged care reach the trees and neighbourhoods with the greatest need, the least water access and the lowest social status? | Core | **Done.** [Reach](../output/rq2_reach/report.md), [care-limit test](../output/rq2_care_limit/report.md), [appeals](../output/rq2_appeals/report.md) |
| **RQ3. Tree outcomes.** What can the data say about crown health and survival of watered young street trees? | Core | **Crown health done: inconclusive** ([report](../output/rq3_crown_health/report.md)). One-year survival done: inconclusive, for logged care ([note](rq3_one_year_survival_deviation.md)) and for pumps and municipal care ([report](../output/rq3_levers/report.md)). [What each result rules out](../output/rq3_bounds/report.md) |
| **RQ4. Targeting.** With a fixed budget for supporting volunteer watering, how does the targeting rule change who is reached, and which choices hold up under uncertainty? | Core | **Done with the data available.** [Comparison](../output/rq4_targeting/comparison.md), [scenarios](../output/rq4_targeting/scenarios.md), [design](rq4_targeting_design.md) |
| **Four-year survival** (extends RQ3) | Future work | Not counted on since 15 December 2026: CityLAB's 2020–2024 tree tables are unlikely to arrive. The [plan](rq3_four_year_survival_protocol.md) is kept |
| **Effect of pump repairs and failures** (extends RQ2) | Conditional | First version with OpenStreetMap dates: inconclusive ([report](../output/rq2_pump_changes/report.md)). The main version waits for official repair dates |

## Conditional analyses and future work

The conditional analysis is not needed for the thesis to be complete. It runs only if its data arrive in usable form. **Proposed cut-off: 28 February 2027.** After that, it is described as future work.

| Analysis | Needs | Requested? | Feasible if | If not |
| --- | --- | --- | --- | --- |
| Pump repairs and failures ([protocol](pump_status_protocol.md)) | Dated repair records, now with the Senate and the water company | No; letter drafted | Repairs are dated to the day and numerous enough. The records must give more than the 256 usable changes in OpenStreetMap, or more exact dates | The OpenStreetMap version stands: 1.22 times as much watering with a working pump (95% 0.79–1.86), inconclusive |

**Future work, not counted on (decided 15 December 2026).** Two analyses need CityLAB's earlier tree tables, requested on 18 November 2026 with no reply recorded. Four-year survival ([plan](rq3_four_year_survival_protocol.md)) could detect 0.47–0.66 points a year. The crown comparison without survivor selection needs the 2020 table. RQ3 reports instead the one-year and crown-health results with [what each rules out](../output/rq3_bounds/report.md). If the tables do arrive, the four-year plan runs as written and is labelled exploratory.

The pump records have become more valuable. Reach is lower where the only nearby pump is broken, OpenStreetMap dates are too few and too vague to show why, and the state budget holds no money for pump maintenance in 2026 ([Drucksache 19/26121](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-26121.pdf)).

## RQ1

**Finished.** The [main report](../output/rq1_hierarchical/report.md) fits hierarchical negative-binomial event models and a two-part volume model to street-tree logs in 143 Bezirksregionen, zero days included. The [extensions](../output/rq1_extensions/report.md) check possible outages, school holidays and planning-area pooling; none changes the result. The [daily pilot](../output/rq1_daily/report.md) ([protocol](rq1_daily_exploratory_protocol.md)) came first and is not the main evidence.

- **Benchmark.** A far more flexible model (TabPFN) predicts left-out seasons no better: mean correlation 0.768 against 0.767 ([report](../output/rq1_benchmark/report.md)). The simple heat and drought curves are enough for these inputs.
- **Extra water on a warmer day.** 5 °C more adds about 1,160 L across Berlin (990–1,340), 0.16–0.23% of young street trees' daily need. That is far below the 1% set as the smallest effect of interest.
- **Reading.** These are associations between weather and logging. Logs are not all watering.
- **Long droughts** ([report](../output/rq1_long_drought/report.md)). Effort builds rather than fades. Beyond two dry weeks, logs rise 1.44 times a week (95% 1.12–1.84), as steeply as between days 7 and 14. A dry month adds to the current spell: 30 mm less rain over 30 days, 1.41 times as many logs (1.23–1.62). The heat response does not weaken after a hot fortnight. With the month's rain in the model, a 30 °C day brings 1.50 times as many logs instead of 1.62; the main model is unchanged.
- **Disclosure.** All 2020–2025 data had been inspected before the main fit, so no year counts as an untouched hold-out.

## RQ2

**Finished** for the data available, as exploratory work. The population is street trees aged 5–19 in each season 2020–2025.

- **Water access.** 3.0% of trees with a working pump within 200 m are reached in a season, against 0.6% without (ratio 0.21, 95% 0.17–0.26). Within the same planning area the ratio is 0.44 (0.37–0.53). Where the only nearby pump is broken it is 0.58 against a working one (0.46–0.72).
- **Pump repairs and failures.** Around 256 changes dated in OpenStreetMap, trees were watered 1.22 times as often with a working pump as without (0.79–1.86), and 1.20 times in the next season (0.78–1.93). Inconclusive, but an effect as large as the gap between places is unlikely ([report](../output/rq2_pump_changes/report.md)).
- **Pump status is credible.** The city reports 22.1% of its wells out of order in 2026; OpenStreetMap shows 23.8% of those with a known status.
- **Heat.** Trees in high-heat areas are reached five times as often as in low-heat areas, but those areas are also dense and have more pumps. With the rest held equal, 1.34 (0.91–2.00), unresolved.
- **Social status.** Unresolved: 1.42 (0.83–2.20).
- **End of municipal watering.** No sign that volunteers step in, but a small gain is not ruled out: +0.71 points (−0.95 to 2.19), with +0.61 for the same comparison two years earlier. The [limits](municipal_care_limits.md) were corrected from the district statements first.
- **Appeals** ([report](../output/rq2_appeals/report.md)). The optional appeals design ran on 22 appeals coded from Senate and district press releases ([list](../data/raw/watering_appeals/README.md)). There is no sign that district appeals raise logging in their district against the rest of the city on the same days: 1.00 (95% 0.73–1.28), so a rise above about 28% is unlikely. Against the RQ1 model the appeal week shows 1.20 (0.91–1.57), unresolved. The Senate's one appeal, in June 2025, shows 1.60 (1.00–2.55) and cannot be told apart from that week's drought news. Appeals may still raise watering that nobody logs.
- **Reading.** Comparisons describe places and trees, not volunteers, and distance to a pump is not a causal effect of the pump.
- **Turnout.** The [crosswalk](../output/turnout_crosswalk/report.md) from the 2026 election precincts is built: planning-area turnout runs from 49% to 86% (median 75.1%), with postal votes shared out and precincts split by residents. How precincts are split moves it by under 0.6 points on average.
- **Turnout and votes** ([report](../output/rq2_votes/report.md)). With heat, pumps, status and density held equal, the fifth of areas with the highest Greens share is reached 3.6 times as often as the lowest (1.9–7.7), and the lowest-turnout fifth 0.40 times as often as the highest (0.21–0.67). The two go together, and in one model neither is clear. The large raw gaps for Die Linke, CDU and AfD follow density. Places, not volunteers. The [Earth Engine atlas](../earth_engine/README.md) maps turnout and vote shares by these fifths, with the polling precincts as an outline over any layer.

## RQ3

- **Crown health.** Sustained care goes with +0.0055 NDVI (95% −0.0016 to 0.0123), so the result is inconclusive. Four of the planned checks are close to zero. The [report](../output/rq3_crown_health/report.md) lists every comparison. **The models are not changed further.**
- **One-year survival.** Watered young trees had 0.21 points fewer removals (95% 0.86 fewer to 0.40 more). Older trees show a gap of the same size, which points to selection. The first run was void ([note](rq3_one_year_survival_deviation.md)).
- **Survival near pumps and at the care limit.** Trees near a working pump had 0.16 points fewer removals in a year (95% 0.61 fewer to 0.24 more). The care-limit comparison is too imprecise to use. Both need several years of removals ([report](../output/rq3_levers/report.md)).
- **Exploratory tests.** None of [eight](../output/rq3_exploratory/report.md) is significant after correction.
- **What the results rule out** ([report](../output/rq3_bounds/report.md)). Read with the four-year plan's two tests, no survival comparison shows a benefit or rules out one of 0.5 points a year. The one-year test leaves open up to 0.76 points and rules out harm of that size.
- **Unlogged care.** It shrinks every logged-care comparison by the same factor, so it cannot make an inconclusive result clear. For the one-year estimate to reach 0.5 points, 58% of never-logged young trees would need unlogged care.
- **Past municipal care.** Logged care shows no more clearly where the city no longer waters: −0.14 points (95% −1.00 to 0.81) for survival, +0.0031 NDVI for crowns. The gap sits among trees still under municipal care (0.52 points, Holm p 0.048 from the cluster-robust error; bootstrap 95% −0.29 to 1.24, 8 removals), which points to selection or chance.
- **Future work.** The crown comparison without survivor selection needs CityLAB's 2020 tree table, which is not counted on.
- **Dropped.** Area-level greenness regressions, which could detect only implausibly large effects (0.08–0.25 NDVI per tree).

## RQ4

The [design](rq4_targeting_design.md) compares seven targeting rules for a fixed number of supported trees: today's pattern, even spread, need first, water nearby first, water missing first, equity first and combined. It reports who each rule reaches and which areas stay in the top group whatever the weights.

- **Result so far** ([report](../output/rq4_targeting/comparison.md)). No rule serves every aim. Today's pattern already leans towards hot areas, pumps and trees past municipal care, but slightly away from low-status areas. Several mixes match or beat it on all four aims, at the price of reaching far fewer neighbourhoods. Only 6 of 506 planning areas rank high whatever the weights.
- **Corrected.** The first run used wrong care limits for four districts. With the stated limits, the two districts that give none move less than 1% of need-first support.
- **Drought-sensitive species.** Counting them in need moves 35% of need-first support to other trees but hardly changes who is reached.
- **Not available.** No open data on sealed tree pits were found: the city's sealing map covers building blocks and street surfaces, not pits. Adding them would need records from the districts.
- **Still open.** The care limits of Spandau, Marzahn-Hellersdorf and Mitte.
- **Link to RQ2.** Logged care follows pumps even within an area. Whether supported volunteers could reach trees without one is the main open question behind "water missing first".
- **RQ3 enters as a range.** If care helps every tree equally, the size of the effect decides whether support is worth paying for, not where it should go. Targeting can therefore be answered with RQ3 unresolved.
- **Scenarios** ([report](../output/rq4_targeting/scenarios.md)). 100,000 participants giving 1,000 L each would cover 28–52% of young trees' need at today's pattern, and 77–142% if all of it went to young trees. Moving all litres from trees older than 20 would fully supply 74–137 trees in an average season. Avoided replacements alone do not pay for contractor watering.
- **Cooling.** The satellite cooling study (Part I) stays optional. Since November its only role is to convert canopy into cooling for RQ4. Without it, cooling is named as a benefit the break-even figure leaves out.

## Rules for every analysis

- **Detectability first.** Work out the smallest detectable effect before looking at outcomes. If it exceeds the smallest effect of interest, report the interval and what it rules out.
- **Policy units.** Report litres, share of need, trees, replacements and euros.
- **Report everything.** Every run enters the results register. Batches of exploratory tests are reported in full with corrected p-values.
- **Labels.** "Pre-specified" means the plan was committed before the outcome data were examined. Everything else is exploratory, RQ1, RQ2 and RQ4 included.
- **Logged is not received.** Unlogged, municipal and rain water reach trees too. Few logs do not show absent watering, unwillingness or unmet demand.
- **Scale.** Behaviour is analysed by area and tree outcomes by tree.

## Schedule

| By | Work |
| --- | --- |
| 12 January 2027 | Seminar presentation ([outline](seminar_outline_2027_01.md)), with the first RQ4 comparison |
| End of January | Confirm care limits with Spandau, Marzahn-Hellersdorf and Mitte; request pump repair records |
| 28 February (proposed) | Cut-off for the pump repair records |
| March onwards | Conditional analyses that passed, synthesis, writing and code release |
