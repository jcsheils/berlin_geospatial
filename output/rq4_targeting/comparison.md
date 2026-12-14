# Comparison of seven targeting rules, 14 December 2026

**Question.** With support for 2,000 young street trees, how does the targeting rule change which trees and neighbourhoods are reached, and which choices hold up given what is uncertain?

**Answer.**

1. **No rule serves every aim.** Need first reaches only hot areas and trees past municipal care, but gives 6% of support to low-status areas. Equity first reaches only low-status areas, but puts 12% of support in high-heat areas.
2. **Today's pattern already leans towards heat and water.** 47% of it goes to high-heat areas (even spread: 22%) and 50% near a working pump (29%). It is slightly below an even spread for trees past municipal care and for low-status areas.
3. **Several aims can be improved at once, at the price of spread.** 17 of 66 weight mixes match or beat today's pattern on heat, past care, pumps and low status together. They reach 68–120 planning areas; today's pattern reaches about 331.
4. **The weights decide most of the map.** Only 6 of 506 planning areas stay in the top group under at least 80% of mixes; 156 enter or leave it with the weights.
5. **A minimum for low-status areas costs almost nothing.** Reserving 9.1% of support moves the other shares by less than half a percentage point.

This is exploratory. It compares who is reached. It does not show that support brings more watering or healthier trees.

**Files.** Numbers: [`comparison.json`](comparison.json) and, per planning area, [`areas.csv`](areas.csv). Rules, definitions and checks: [design](../../docs/rq4_targeting_design.md). Inputs: [input counts](report.md). Code: [`analysis/rq4_targeting.py`](../../analysis/rq4_targeting.py).

## Who each rule reaches

![Share of supported trees in each group, by rule](comparison.png)

<!-- table main -->
| Rule | High-heat areas | Past municipal care | Working pump within 200 m | Low-status areas | Planning areas reached | Largest district's share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Today's pattern | 47% | 38% | 50% | 7% | 331 | 15% |
| Even spread | 22% | 42% | 29% | 9% | 439 | 15% |
| Need first | 100% | 100% | 54% | 6% | 71 | 31% |
| Water nearby first | 38% | 40% | 100% | 13% | 358 | 14% |
| Water missing first | 15% | 43% | 0% | 8% | 402 | 19% |
| Equity first | 12% | 33% | 42% | 100% | 89 | 16% |
| Combined, equal weights | 36% | 53% | 99% | 79% | 127 | 18% |
<!-- end main -->

Values are expected values for 2,000 of 48,825 street trees aged 5–19. "Past municipal care" counts only the eight districts that state an age limit.

- **No rule is set aside.** None is matched on every measure and beaten on one, under either reading of water access.
- **Equal weights are not equal influence.** The combined rule puts 99% of support near pumps and 79% in low-status areas, but only 36% in high-heat areas, less than today's pattern. Pump access and status are yes-or-no, while need is the mean of two parts, so need rarely decides. A mix of 0.5 on need, 0.3 on water nearby and 0.2 on equity puts 84% in high-heat areas, all of it near pumps and 22% in low-status areas.
- **Some rules barely choose.** 14,372 trees share the top score under water nearby first, and 3,526 under need first. A real programme would need a second criterion.
- **Need first is concentrated.** It reaches about 71 planning areas, with 31% of support in Friedrichshain-Kreuzberg.

## How different the rules are

<!-- table overlap -->
| Same trees under | Even spread | Need first | Water nearby first | Water missing first | Equity first | Combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Today's pattern | 49% | 16% | 41% | 34% | 6% | 12% |
| Even spread |  | 7% | 29% | 71% | 9% | 8% |
| Need first |  |  | 13% | 5% | 5% | 25% |
| Water nearby first |  |  |  | 0% | 13% | 25% |
| Water missing first |  |  |  |  | 7% | 0% |
| Equity first |  |  |  |  |  | 39% |
<!-- end overlap -->

This is the highest possible overlap, with ties broken alike. Need first and equity first have about 5% of trees in common at most.

## Does the answer hold?

### Weights

The combined rule was recomputed for 66 mixes of need, water nearby and equity. Planning areas with at least 10 young street trees were ranked by mean score; the top group holds 51 of 506.

- **Stable, in at least 80% of mixes (6):** Oranienplatz, Moritzplatz and Wassertorplatz (Friedrichshain-Kreuzberg), Glasower Straße (Neukölln), Rollbergesiedlung (Reinickendorf) and Alvenslebenstraße (Tempelhof-Schöneberg). All have low status, medium or high heat, and a working pump near most trees.
- **Dependent on the weights:** 156 areas. **Never in the top group:** 344. No area is in it under every mix.

The count of mixes that match or beat today's pattern was not in the design and was added after the first run. Part of that result is built in, because the mixes are scored on the same aims they select for. The useful part is its price: 21–36% of support falls in one district, against 15% today.

### Cost of missing water

<!-- table cost -->
| Trees supported when a tree without a pump costs | 1× | 2× | 3× |
| --- | ---: | ---: | ---: |
| Today's pattern | 2,000 | 1,334 | 1,000 |
| Even spread | 2,000 | 1,173 | 829 |
| Need first | 2,000 | 1,374 | 1,047 |
| Water nearby first | 2,000 | 2,000 | 2,000 |
| Water missing first | 2,000 | 1,000 | 667 |
| Equity first | 2,000 | 1,265 | 925 |
| Combined, equal weights | 2,000 | 1,977 | 1,955 |
<!-- end cost -->

If a tree without a pump costs twice as much to support, water missing first supports half as many trees as water nearby first. The combined rule is hardly affected, because it already sits near pumps.

### Minimum for low-status areas

Three rules give low-status areas less than 9.1%: today's pattern, need first and water missing first. Reserving that share moves their other shares by less than half a percentage point. Even spread sits at the minimum by construction.

Need first with this minimum is the simplest rule that matches or beats today's pattern on all four aims: all support in high-heat areas and past municipal care, 54% near a working pump and 9.1% in low-status areas. It still reaches only about 71 planning areas.

### Other definitions

"Support unchanged" is the share of support that stays with the same trees as in the main version. The other columns use the main definitions.

<!-- table alternatives -->
| Changed definition and rule | Support unchanged | High heat | Past care | Pump nearby | Low status |
| --- | ---: | ---: | ---: | ---: | ---: |
| Only high heat counts: need first | 100% | 100% | 100% | 54% | 6% |
| Only high heat counts: combined | 79% | 53% | 70% | 98% | 63% |
| Unstated care limit is 10 years: need first | 55% | 100% | 55% | 49% | 5% |
| Unstated care limit is 10 years: combined | 87% | 31% | 41% | 99% | 84% |
| Unstated care limit is 12 years: need first | 59% | 100% | 59% | 49% | 5% |
| Unstated care limit is 12 years: combined | 89% | 32% | 43% | 99% | 83% |
| Need is heat alone: need first | 34% | 100% | 34% | 52% | 5% |
| Need is heat alone: combined | 80% | 46% | 34% | 98% | 70% |
| Need is past municipal care alone: need first | 17% | 17% | 100% | 28% | 7% |
| Need is past municipal care alone: combined | 61% | 26% | 88% | 92% | 51% |
| Pump within 100 m: water nearby first | 34% | 40% | 38% | 100% | 15% |
| Pump within 100 m: water missing first | 78% | 19% | 43% | 22% | 8% |
| Pump within 100 m: combined | 47% | 47% | 76% | 86% | 57% |
| Pump within 300 m: water nearby first | 62% | 34% | 40% | 62% | 12% |
| Pump within 300 m: water missing first | 75% | 10% | 45% | 0% | 7% |
| Pump within 300 m: combined | 72% | 21% | 44% | 71% | 100% |
| Pumps of unknown status work: water nearby first | 81% | 34% | 38% | 81% | 13% |
| Pumps of unknown status work: water missing first | 90% | 15% | 45% | 0% | 7% |
| Pumps of unknown status work: combined | 90% | 28% | 49% | 89% | 87% |
| Social status in four steps: equity first | 51% | 14% | 27% | 40% | 100% |
| Social status in four steps: combined | 50% | 81% | 94% | 100% | 31% |
| Logs of 2025 only: today's pattern | 56% | 37% | 35% | 47% | 6% |
| Watered trees instead of logs: today's pattern | 79% | 47% | 38% | 51% | 9% |
<!-- end alternatives -->

- **The care limit matters most for need first.** Four districts state no limit, so their trees count as not past care. Assuming 10 or 12 years there moves 41–45% of the support, and Mitte, which states no limit, then receives the largest share (27–29%). The limits have to be confirmed with the districts.
- **The combined rule is the most fragile.** Depending on the definition, low-status areas receive 31–100% of its support and high-heat areas 21–81%. It should not be presented as a neutral compromise.
- **The pump radius matters.** At 100 m, only a third of the water nearby support stays with the same trees.
- **Today's pattern shifts between years.** With 2025 alone, 37% of support falls in high-heat areas instead of 47%. The low-status share is 5.5–8.8% in every version, always below the 9.1% of an even spread.

### Other budgets

With 500, 1,000 or 4,000 trees, the single-aim rules reach the same groups in nearly the same shares. Need first runs out of high-heat trees past care at 3,526, so at 4,000 its high-heat share falls to 88%. The combined rule changes most: low-status areas get all support up to 1,000 trees and half of it at 4,000.

## What tree outcomes (RQ3) add

- **Not which rule.** If care helps every tree equally, each rule prevents the same number of losses for the same number of trees. RQ3 cannot choose between them.
- **Whether to pay.** The inconclusive one-year survival estimate implies about €6 saved per tree and year in replacements, at most €26. For 2,000 trees that is about €13,000 a year, at most €52,000, against €140,000–312,000 if contractors watered them. On replacements alone, support would have to cost less than €26 per tree. Shade, cooling and later survival are not counted.

## Limits

- **Logs are not all care.** Today's pattern is where care is logged, not where all care happens.
- **Expected reach is not delivery.** The rules assume that support can be placed at any tree. No lever's effect on watering has been measured.
- **Area averages and straight lines.** Heat and status describe planning areas, and pump distance ignores streets. Pump status is from 27 July 2026.
- **Need leaves out** soil moisture, sealed tree pits and the drought sensitivity of each genus.
