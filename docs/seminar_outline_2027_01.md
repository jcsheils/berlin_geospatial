# Outline of the seminar presentation, 12 January 2027

Twelve slides with about one minute of speech each, so it can be cut to ten or stretched to fifteen minutes. Each slide title is the sentence the audience should remember. Every number comes from the linked report.

**The talk in three sentences.** Volunteers in Berlin respond clearly to heat and drought, but everything they log would fully water only about 140–200 of 50,000 young street trees. They mostly reach trees close to a working pump. Whether their care improves tree health is unresolved. So the thesis asks which trees limited support should reach first: no rule serves every aim, and only a few neighbourhoods come out on top whatever the city values most.

| # | Slide title | What to show | Source |
| --- | --- | --- | --- |
| 1 | Where should Berlin support volunteer tree watering? | Main question, name, date | [Proposal](proposal/README.md) |
| 2 | Young street trees need water that the city provides only for some years | 1,400–2,600 L a season in district guidance; municipal watering ends after 5 to 12 years, depending on the district | [Benchmarks](policy_feedback_2026_11.md), [care limits](municipal_care_limits.md) |
| 3 | Six years of logs show who waters what, and when | One map of logged watering; 57,786 logs, 11,127 trees, 2020–2025; logged care is not all care | [README](../README.md) |
| 4 | Volunteers respond strongly to heat and drought | The [heat and drought curves](../output/rq1_hierarchical/response.png): ×1.6 at 30 °C, ×2.6 at 35 °C; three dry weeks ×3.9 | [RQ1](../output/rq1_hierarchical/report.md) |
| 5 | But the water is tiny against the need | 1,986 L a day against 501,800–716,857 L; enough for 139–199 of 50,180 trees | [RQ1](../output/rq1_hierarchical/report.md), [counts](../output/rq4_targeting/report.md) |
| 6 | Care follows water: trees near a working pump are watered far more often | The [reach chart](../output/rq2_reach/reach.png). 3.0% of young trees with a pump within 200 m a season, 0.6% without; 0.44 times as often in the same neighbourhood. Social status: unresolved | [RQ2](../output/rq2_reach/report.md) |
| 7 | We measured crown health from the air, and the result is inconclusive | The chart of [every comparison](../output/rq3_crown_health/comparisons.png) with its interval. Point to the blue line only: +0.0055 NDVI, −0.0016 to 0.0123 | [RQ3](../output/rq3_crown_health/report.md) |
| 8 | What the data rule out, and what they cannot | Rules out more than about three years of extra crown growth; cannot separate no gain from a small one. One-year survival: also inconclusive, leaving open up to 0.76 fewer removals per 100 young trees a year; unlogged watering cannot make either result clear | [RQ3](../output/rq3_crown_health/report.md), [survival](rq3_one_year_survival_deviation.md), [bounds](../output/rq3_bounds/report.md) |
| 9 | The city still has to decide, and its aims conflict | Only 5% of young trees in high-heat areas are also in low-status areas; 71% have no working pump within 200 m | [Counts](../output/rq4_targeting/report.md) |
| 10 | Seven ways to place support for 2,000 trees | The rules side by side: today, even, need, water nearby, water missing, equity, combined | [RQ4 design](rq4_targeting_design.md) |
| 11 | No rule serves every aim | The [five-panel chart](../output/rq4_targeting/comparison.png). Point to three rows: today's pattern leans to heat and pumps; need first gives low-status areas 5%; equity first gives hot areas 12% | [RQ4 result](../output/rq4_targeting/comparison.md) |
| 12 | What comes next | Official pump repair dates, only if they arrive by the cut-off; four-year survival as future work; then writing | [Analysis plan](analysis_plan.md) |

## Questions to expect

**If you found no effect on trees, why target watering at all?**
The result is inconclusive, which is different from no effect. Any support the city gives still has to go somewhere. If care helps every tree equally, the size of the effect decides how much support is worth paying for, not where it goes.

**Why not improve the model until the effect is clear?**
The plan was fixed before the images were read. The trees available could detect only gains four to six times the smallest one of interest. More variants on the same trees cannot fix that. The 2020 tree table or more trees with sustained care could.

**Several checks are close to zero. Is the main estimate real?**
It may not be. Subtracting the surroundings gives −0.0015, and adjusting for 2020 greenness gives +0.0006. All comparisons are shown for that reason.

**If volunteers supply so little water, why does this matter?**
Across the city it is small, but a single tree can receive a meaningful dose: 8% of watered tree-seasons of young trees reach 500 L. Targeting is about which trees get such care.

**Do the logs represent real watering?**
Only in part. Unlogged and municipal watering are not observed, so few logs are never read as no water.

**Is this causal?**
No. Weather, places and trees are compared, not assigned. The study of pump repairs and failures comes closest, and it is inconclusive.

**Do volunteers take over when the city stops watering?**
There is no sign of it. 1.8% of trees are watered in the last year of municipal care and 1.8% in the first year after. The comparison between districts is inconclusive: it cannot rule out a gain of up to 2.2 points.

**Do pumps cause the watering?**
Unresolved. Trees whose only nearby pump is broken are watered 0.58 times as often as trees near a working one in the same neighbourhood. But around 256 repairs and failures dated in OpenStreetMap, watering was only 1.22 times as high with a working pump, and the interval (0.79 to 1.86) includes no difference. Official repair dates could settle it.

**What if many more people joined?**
With 100,000 people giving 1,000 L each, young street trees would get 28–52% of their need, because only 36% of the litres go to them today. Which trees get the water matters as much as how many people join.

**Would it pay for the city to water these trees?**
Not through avoided replacements alone. Even if watering prevented every removal, that would be worth €45 per tree and year, against €70–156 for a contractor. Shade and cooling are not counted.

**Where is the data science?**
Hierarchical models of 52,884 logs with every quiet day included and checked against a pretrained neural network (next question), a tree-level measurement of 232,000 crowns in each of five image layers, and a budget comparison that carries uncertainty through.

**Is the weather model too simple?**
Not for these inputs. TabPFN, a neural network for small tables, predicts left-out seasons about as well: a mean correlation of 0.768 against 0.767 ([benchmark](../output/rq1_benchmark/report.md)). The simpler model stays because it also gives effects with intervals.

**Which rule do you recommend?**
None outright, because the weight given to heat, access and equity is a choice for the city. Two things can be said. Reserving a 9% minimum for low-status areas costs almost nothing. And putting need first with that minimum beats today's pattern on heat, past care and low status and is half a point lower on pumps, but reaches about 118 neighbourhoods instead of 331.

**Is the combined rule the fair compromise?**
No. With equal weights it mostly follows pumps and social status, and puts less support in hot areas than today's pattern. Changing one definition can move the share for low-status areas from 46% to 100%.

**Are these just the results of your own criteria?**
Partly. A rule that selects hot areas will reach hot areas. The informative part is what it gives up elsewhere, and how few areas stay on top under different weights.

## Before the talk

- Confirm the length of the slot and whether questions are included.
