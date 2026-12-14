# Comparison of seven targeting rules, 14 December 2026

**Question.** With support for 2,000 young street trees, how does the targeting rule change which trees and neighbourhoods are reached, and which choices hold up given what is uncertain?

**Answer.**

1. **No rule serves every aim.** Need first reaches only hot areas and trees past municipal care, but gives 5% of support to low-status areas. Equity first reaches only low-status areas, but puts 12% of support in high-heat areas.
2. **Today's pattern already leans towards heat and water.** 47% of it goes to high-heat areas (even spread: 22%) and 50% near a working pump (29%). It is also above it for trees past municipal care (66% against 60%), but slightly below it for low-status areas (7% against 9%).
3. **Several aims can be improved at once, at the price of spread.** 14 of 66 weight mixes match or beat today's pattern on heat, past care, pumps and low status together. They reach 111–157 planning areas; today's pattern reaches about 331.
4. **The weights decide most of the map.** Only 6 of 506 planning areas stay in the top group under at least 80% of mixes; 159 enter or leave it with the weights.
5. **A minimum for low-status areas costs almost nothing.** Reserving 9.1% of support moves the other shares by less than half a percentage point.

This is exploratory. It compares who is reached. It does not show that support brings more watering or healthier trees.

**Corrected the same day.** The first run (commit f886c95) used wrong municipal-care limits for four districts. This version uses the [limits as stated by the districts](../../docs/municipal_care_limits.md); the last section lists what changed.

**Files.** Numbers: [`comparison.json`](comparison.json) and, per planning area, [`areas.csv`](areas.csv). Rules, definitions and checks: [design](../../docs/rq4_targeting_design.md). Inputs: [input counts](report.md). Code: [`analysis/rq4_targeting.py`](../../analysis/rq4_targeting.py).

## Who each rule reaches

![Share of supported trees in each group, by rule](comparison.png)

<!-- table main -->
| Rule | High-heat areas | Past municipal care | Working pump within 200 m | Low-status areas | Planning areas reached | Largest district's share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Today's pattern | 47% | 66% | 50% | 7% | 331 | 15% |
| Even spread | 22% | 60% | 29% | 9% | 439 | 15% |
| Need first | 100% | 100% | 49% | 5% | 118 | 39% |
| Water nearby first | 38% | 62% | 100% | 13% | 358 | 14% |
| Water missing first | 15% | 59% | 0% | 8% | 402 | 19% |
| Equity first | 12% | 47% | 42% | 100% | 89 | 16% |
| Combined, equal weights | 37% | 74% | 99% | 78% | 159 | 25% |
<!-- end main -->

Values are expected values for 2,000 of 48,825 street trees aged 5–19. "Past municipal care" counts only the ten districts that state an age limit.

- **No rule is set aside.** If being near a pump counts as good, an even spread does at least as well as water missing first on every measure. If it counts as bad, no rule is beaten. The design sets a rule aside only if it is beaten under both readings.
- **Equal weights are not equal influence.** The combined rule puts 99% of support near pumps and 78% in low-status areas, but only 37% in high-heat areas, less than today's pattern. Pump access and status are yes-or-no, while need is the mean of two parts, so need rarely decides. A mix of 0.5 on need, 0.3 on water nearby and 0.2 on equity puts 68% in high-heat areas, 100% near pumps and 41% in low-status areas.
- **Some rules barely choose.** 14,372 trees share the top score under water nearby first, and 7,622 under need first. A real programme would need a second criterion.
- **Need first is concentrated.** It reaches about 118 planning areas, with 39% of support in Mitte, which is hot and stops watering earliest, after year 5.

## How different the rules are

<!-- table overlap -->
| Same trees under | Even spread | Need first | Water nearby first | Water missing first | Equity first | Combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Today's pattern | 49% | 30% | 41% | 34% | 6% | 19% |
| Even spread |  | 16% | 29% | 71% | 9% | 11% |
| Need first |  |  | 26% | 11% | 5% | 26% |
| Water nearby first |  |  |  | 0% | 13% | 35% |
| Water missing first |  |  |  |  | 7% | 1% |
| Equity first |  |  |  |  |  | 37% |
<!-- end overlap -->

This is the highest possible overlap, with ties broken alike. Need first and equity first have about 5% of trees in common at most.

## Does the answer hold?

### Weights

The combined rule was recomputed for 66 mixes of need, water nearby and equity. Planning areas with at least 10 young street trees were ranked by mean score; the top group holds 51 of 506.

- **Stable, in at least 80% of mixes (6):** Oranienplatz and Moritzplatz (Friedrichshain-Kreuzberg), Uferstraße and Humboldthain Nordwest (Mitte), Glasower Straße (Neukölln) and Rollbergesiedlung (Reinickendorf). All have low status, medium or high heat, and a working pump near at least half of the trees.
- **Dependent on the weights:** 159 areas. **Never in the top group:** 341. No area is in it under every mix.

The count of mixes that match or beat today's pattern was not in the design and was added after the first run. Part of that result is built in, because the mixes are scored on the same aims they select for. The useful part is its price: 30–36% of support falls in one district, against 15% today.

### Cost of missing water

<!-- table cost -->
| Trees supported when a tree without a pump costs | 1× | 2× | 3× |
| --- | ---: | ---: | ---: |
| Today's pattern | 2,000 | 1,334 | 1,000 |
| Even spread | 2,000 | 1,173 | 829 |
| Need first | 2,000 | 1,328 | 994 |
| Water nearby first | 2,000 | 2,000 | 2,000 |
| Water missing first | 2,000 | 1,000 | 667 |
| Equity first | 2,000 | 1,265 | 925 |
| Combined, equal weights | 2,000 | 1,978 | 1,958 |
<!-- end cost -->

If a tree without a pump costs twice as much to support, water missing first supports half as many trees as water nearby first. The combined rule is hardly affected, because it already sits near pumps.

### Minimum for low-status areas

Three rules give low-status areas less than 9.1%: today's pattern, need first and water missing first. Reserving that share moves their other shares by less than half a percentage point. Even spread sits at the minimum by construction.

Need first with this minimum is the simplest way to improve on today's pattern: all support in high-heat areas and past municipal care, 9.1% in low-status areas, and 50% near a working pump, about as today. It reaches only about 118 planning areas.

### Other definitions

"Support unchanged" is the share of support that stays with the same trees as in the main version. The other columns use the main definitions.

<!-- table alternatives -->
| Changed definition and rule | Support unchanged | High heat | Past care | Pump nearby | Low status |
| --- | ---: | ---: | ---: | ---: | ---: |
| Only high heat counts: need first | 100% | 100% | 100% | 49% | 5% |
| Only high heat counts: combined | 84% | 52% | 88% | 98% | 64% |
| Unstated care limit is 10 years: need first | 99% | 100% | 99% | 49% | 5% |
| Unstated care limit is 10 years: combined | 93% | 31% | 67% | 99% | 84% |
| Unstated care limit is 12 years: need first | 100% | 100% | 100% | 49% | 5% |
| Unstated care limit is 12 years: combined | 94% | 32% | 69% | 99% | 83% |
| Mitte waters to 10 years: need first | 86% | 100% | 100% | 49% | 5% |
| Mitte waters to 10 years: combined | 97% | 37% | 73% | 99% | 78% |
| Need is heat alone: need first | 73% | 100% | 73% | 52% | 5% |
| Need is heat alone: combined | 90% | 46% | 64% | 98% | 70% |
| Need is past municipal care alone: need first | 26% | 26% | 100% | 31% | 7% |
| Need is past municipal care alone: combined | 73% | 29% | 96% | 95% | 60% |
| Need also counts drought-sensitive species: need first | 65% | 90% | 100% | 47% | 5% |
| Need also counts drought-sensitive species: combined | 79% | 24% | 60% | 99% | 90% |
| The same, ungraded species count as sensitive: need first | 37% | 91% | 100% | 49% | 6% |
| The same, ungraded species count as sensitive: combined | 81% | 25% | 62% | 99% | 89% |
| Pump within 100 m: water nearby first | 34% | 40% | 62% | 100% | 15% |
| Pump within 100 m: water missing first | 78% | 19% | 60% | 22% | 8% |
| Pump within 100 m: combined | 44% | 72% | 85% | 92% | 47% |
| Pump within 300 m: water nearby first | 62% | 34% | 62% | 62% | 12% |
| Pump within 300 m: water missing first | 75% | 10% | 57% | 0% | 7% |
| Pump within 300 m: combined | 72% | 21% | 70% | 71% | 100% |
| Pumps of unknown status work: water nearby first | 81% | 34% | 59% | 81% | 13% |
| Pumps of unknown status work: water missing first | 90% | 15% | 60% | 0% | 7% |
| Pumps of unknown status work: combined | 90% | 30% | 70% | 89% | 85% |
| Social status in four steps: equity first | 51% | 14% | 43% | 40% | 100% |
| Social status in four steps: combined | 66% | 65% | 98% | 100% | 46% |
| Logs of 2025 only: today's pattern | 56% | 37% | 61% | 47% | 6% |
| Watered trees instead of logs: today's pattern | 79% | 47% | 66% | 51% | 9% |
<!-- end alternatives -->

- **The care limits now matter little.** Only Spandau and Marzahn-Hellersdorf state none; assuming 10 or 12 years there moves less than 1% of need-first support. Mitte's limit of 5 years dates from 2020. If Mitte watered to 10 years, 14% of need-first support would move and its share would fall from 39% to 29%.
- **Drought-sensitive species change the trees, not the pattern.** With species sensitivity as a third part of need, 35% of need-first support moves to other trees. Who is reached stays much the same: 90% high heat, 100% past care, 5% low status. Drought-sensitive species rise from 9% to 44% of supported trees.
- **The combined rule is the most fragile.** Depending on the definition, low-status areas receive 46–100% of its support and high-heat areas 21–72%. It should not be presented as a neutral compromise.
- **The pump radius matters.** At 100 m, only a third of the water nearby support stays with the same trees.
- **Today's pattern shifts between years.** With 2025 alone, 37% of support falls in high-heat areas instead of 47%. The low-status share is 5.5–8.8% in every version, always below the 9.1% of an even spread.

### Other budgets

With 500, 1,000 or 4,000 trees, the single-aim rules reach the same groups in nearly the same shares. The combined rule changes most: low-status areas get all support up to 1,000 trees and 45% of it at 4,000.

## What tree outcomes (RQ3) add

- **Not which rule.** If care helps every tree equally, each rule prevents the same number of losses for the same number of trees. RQ3 cannot choose between them.
- **Whether to pay.** The inconclusive one-year survival estimate implies about €6 saved per tree and year in replacements, at most €26. For 2,000 trees that is about €13,000 a year, at most €52,000, against €140,000–312,000 if contractors watered them. On replacements alone, support would have to cost less than €26 per tree. Shade, cooling and later survival are not counted.

## Limits

- **Logs are not all care.** Today's pattern is where care is logged, not where all care happens.
- **Expected reach is not delivery.** The rules assume that support can be placed at any tree. The one lever tested so far, [pump repairs](../rq2_pump_changes/report.md), gave an inconclusive result.
- **Area averages and straight lines.** Heat and status describe planning areas, and pump distance ignores streets. Pump status is from 27 July 2026.
- **Need leaves out** soil moisture and sealed tree pits. No open data on single pits were found: the city's [sealing map of 2021](https://gdi.berlin.de/data/ua_versiegelung_2021/docs/Datenformatbeschreibung_versiegelung2021.pdf) covers building blocks without their streets, and street surfaces as surveyed in 2014.
- **Drought sensitivity is a check, not part of the main definition.** It rests on [published species grades](../../analysis/drought_grades.py), mainly the Klima-Arten-Matrix of Roloff, Bonn and Gillner (2008). They rate established trees on dry sites, not young ones. 86% of young street trees have a graded species; 8% have one graded as poorly suited to drought.

## Is today's pattern what volunteers do for young trees?

Today's pattern spreads each area's logs, for trees of every age, evenly over its young trees. The [RQ2 reach analysis](../rq2_reach/report.md) counts the young trees actually watered at least once in 2020–2025, so the two can be compared.

| | High heat | Past municipal care | Pump within 200 m | Low status |
| --- | ---: | ---: | ---: | ---: |
| Today's pattern, as modelled | 47% | 66% | 50% | 7% |
| Young trees watered at least once (3,025) | 42% | 62% | 62% | 11% |

The rule is a fair picture except for pumps: within an area, volunteers choose trees close to one. It therefore understates how strongly care follows water access.

## What the corrected care limits changed

| | First run | Corrected |
| --- | ---: | ---: |
| Young trees past municipal care | 42% | 60% |
| Need first: planning areas reached | 71 | 118 |
| Need first: largest district | Friedrichshain-Kreuzberg, 31% | Mitte, 39% |
| Need first: working pump within 200 m | 54% | 49% |
| Support moved by assuming a limit where none is stated | 41–45% | under 1% |
| Mixes that match or beat today's pattern | 17 of 66 | 14 of 66 |
| Stable areas | 6 | 6, of which 4 the same |

The conclusions stand: no rule serves every aim, a minimum for low-status areas costs almost nothing, and the weights decide most of the map. Wassertorplatz and Alvenslebenstraße are no longer stable; Uferstraße and Humboldthain Nordwest are.
