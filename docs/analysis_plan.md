# Analysis plan, December 2026

*Updated 14 December 2026. This is the one current plan. It applies the [thesis proposal](proposal/README.md), and the [November revision](revised_research_design_2026_11.md) keeps the reasoning and feasibility counts behind it. The [results register](results_register.md) lists every run, whatever its result.*

## The thesis in brief

**Main question.** How should Berlin target support for volunteer tree watering, when volunteers respond to drought but supply little of the water young street trees need, and the benefit for trees is uncertain?

**Answer so far.**

1. **Volunteers respond to heat and drought.** A 30 °C day brings 1.6 times as many logs as a 25 °C day, and a 35 °C day 2.6 times.
2. **The water is small against the need.** Logged water averages 1,986 L a day, 0.28–0.40% of what young street trees need. It would fully supply 139–199 of about 50,000 trees.
3. **Reach follows water access and density.** In the same planning area, young street trees without a working pump nearby are reached 0.44 times as often as trees with one. The difference by social status is unresolved. Volunteers do not visibly step in when municipal watering ends.
4. **The effect on trees is unresolved.** The survival and crown-health tests are both inconclusive.
5. **So targeting matters, and it involves a trade-off.** Heat, water access and equity point to largely different trees.

| Question | Role | Status |
| --- | --- | --- |
| **RQ1. Response.** How does logged watering respond to heat, rain and drought, and how much of young street trees' need does it cover? | Core | **Done.** [Main models](../output/rq1_hierarchical/report.md), [extensions](../output/rq1_extensions/report.md) |
| **RQ2. Reach.** Does logged care reach the trees and neighbourhoods with the greatest need, the least water access and the lowest social status? | Core | **Done.** [Reach](../output/rq2_reach/report.md), [care-limit test](../output/rq2_care_limit/report.md) |
| **RQ3. Tree outcomes.** What can the data say about crown health and survival of watered young street trees? | Core | **Crown health done: inconclusive** ([report](../output/rq3_crown_health/report.md)). One-year survival done: inconclusive ([note](rq3_one_year_survival_deviation.md)) |
| **RQ4. Targeting.** With a fixed budget for supporting volunteer watering, how does the targeting rule change who is reached, and which choices hold up under uncertainty? | Core | **First comparison done** ([report](../output/rq4_targeting/comparison.md), [design](rq4_targeting_design.md)); further need data to add |
| **Four-year survival** (extends RQ3) | Conditional | Waits for CityLAB's 2020–2024 tree tables |
| **Effect of pump repairs and failures** (extends RQ2) | Conditional | Waits for dated repair records |

## Conditional analyses

Neither conditional analysis is needed for the thesis to be complete. Each runs only if its data arrive in usable form. **Proposed cut-off: 28 February 2027.** After that, it is described as future work.

| Analysis | Needs | Requested? | Feasible if | If not |
| --- | --- | --- | --- | --- |
| Four-year survival ([plan](rq3_four_year_survival_protocol.md)) | CityLAB's yearly tree tables 2020–2024, with deleted trees | Yes, 18 November 2026; no reply recorded | The tables keep tree identifiers and show deletions by year. The test could then detect 0.47–0.66 points a year | RQ3 reports the one-year and crown-health results with their intervals |
| Pump repairs and failures ([protocol](pump_status_protocol.md)) | Dated repair records, now with the Senate and the water company | No; letter drafted | Repairs are dated to the day and numerous enough. OpenStreetMap shows 400 repairs or failures since 2010, but only 7 repairs in 2025 | The RQ2 pump comparison stays an association |

The RQ2 result raises the value of the pump records: reach is lower where the only nearby pump is broken, and only dated repairs can show whether repairing one brings more watering.

## RQ1

**Finished.** The [main report](../output/rq1_hierarchical/report.md) fits hierarchical negative-binomial event models and a two-part volume model to street-tree logs in 143 Bezirksregionen, zero days included. The [extensions](../output/rq1_extensions/report.md) check possible outages, school holidays and planning-area pooling; none changes the result. The [daily pilot](../output/rq1_daily/report.md) ([protocol](rq1_daily_exploratory_protocol.md)) came first and is not the main evidence.

- **Extra water on a warmer day.** 5 °C more adds about 1,160 L across Berlin (990–1,340), 0.16–0.23% of young street trees' daily need. That is far below the 1% set as the smallest effect of interest.
- **Reading.** These are associations between weather and logging. Logs are not all watering.
- **Disclosure.** All 2020–2025 data had been inspected before the main fit, so no year counts as an untouched hold-out.

## RQ2

**Finished** for the data available, as exploratory work. The population is street trees aged 5–19 in each season 2020–2025.

- **Water access.** 3.0% of trees with a working pump within 200 m are reached in a season, against 0.6% without (ratio 0.21, 95% 0.17–0.26). Within the same planning area the ratio is 0.44 (0.37–0.53). Where the only nearby pump is broken it is 0.58 against a working one (0.46–0.72).
- **Heat.** Trees in high-heat areas are reached five times as often as in low-heat areas, but those areas are also dense and have more pumps. With the rest held equal, 1.34 (0.91–2.00), unresolved.
- **Social status.** Unresolved: 1.42 (0.83–2.20).
- **End of municipal watering.** No sign that volunteers step in, but a small gain is not ruled out: +0.71 points (−0.95 to 2.19), with +0.61 for the same comparison two years earlier. The [limits](municipal_care_limits.md) were corrected from the district statements first.
- **Reading.** Comparisons describe places and trees, not volunteers, and distance to a pump is not a causal effect of the pump.
- **Optional.** Election turnout needs a precinct crosswalk.

## RQ3

- **Crown health.** Sustained care goes with +0.0055 NDVI (95% −0.0016 to 0.0123), so the result is inconclusive. Four of the planned checks are close to zero. The [report](../output/rq3_crown_health/report.md) lists every comparison. **The models are not changed further.**
- **One-year survival.** Watered young trees had 0.21 points fewer removals (95% 0.86 fewer to 0.40 more). Older trees show a gap of the same size, which points to selection. The first run was void ([note](rq3_one_year_survival_deviation.md)).
- **Exploratory tests.** None of [eight](../output/rq3_exploratory/report.md) is significant after correction.
- **Still open.** The crown comparison without survivor selection needs CityLAB's 2020 tree table.
- **Dropped.** Area-level greenness regressions, which could detect only implausibly large effects (0.08–0.25 NDVI per tree).

## RQ4

The [design](rq4_targeting_design.md) compares seven targeting rules for a fixed number of supported trees: today's pattern, even spread, need first, water nearby first, water missing first, equity first and combined. It reports who each rule reaches and which areas stay in the top group whatever the weights.

- **Result so far** ([report](../output/rq4_targeting/comparison.md)). No rule serves every aim. Today's pattern already leans towards hot areas, pumps and trees past municipal care, but slightly away from low-status areas. Several mixes match or beat it on all four aims, at the price of reaching far fewer neighbourhoods. Only 6 of 506 planning areas rank high whatever the weights.
- **Corrected.** The first run used wrong care limits for four districts. With the stated limits, the two districts that give none move less than 1% of need-first support.
- **Still open.** Sealed pits and drought sensitivity are not yet part of need.
- **Link to RQ2.** Logged care follows pumps even within an area. Whether supported volunteers could reach trees without one is the main open question behind "water missing first".
- **RQ3 enters as a range.** If care helps every tree equally, the size of the effect decides whether support is worth paying for, not where it should go. Targeting can therefore be answered with RQ3 unresolved.
- **Supporting calculations.** Scale-up to 100,000 participants and break-even costs stay short and descriptive.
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
| End of January | RQ4: sealed pits and drought sensitivity; confirm care limits with Spandau, Marzahn-Hellersdorf and Mitte |
| 28 February (proposed) | Cut-off for the conditional data |
| March onwards | Conditional analyses that passed, synthesis, writing and code release |
