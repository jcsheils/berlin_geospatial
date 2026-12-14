# Who logged watering reaches, 14 December 2026

**Question.** Does logged care reach the young street trees with the greatest need, the least water access and the lowest social status?

**Answer.**

1. **Water access matters most.** In a season, 3.0% of young street trees with a working pump within 200 m are watered, against 0.6% of those without. The gap remains inside the same planning area: trees without a pump nearby are reached 0.44 times as often (95% 0.37–0.53).
2. **Heat: yes, but not clearly on its own.** Trees in high-heat areas are reached five times as often as in low-heat areas. Once density, pumps and district are held equal, the gap shrinks to 1.34 (0.91–2.00) and is no longer clear.
3. **Municipal care: no sign of filling the gap.** Trees past their district's watering limit are reached about half as often as those still watered. The [care-limit test](../rq2_care_limit/report.md) finds no sign that volunteers step in when municipal watering stops.
4. **Social status: unresolved.** Low-status areas are reached 1.42 times as often, but the interval (0.83–2.20) includes equal and lower reach.
5. **Reach is low everywhere.** Even in the best-placed group, hot areas with a pump nearby, 96 of 100 young trees have no logged watering in a season.

This is exploratory and describes places and trees. It does not show that a pump causes watering.

**Files.** Numbers: [`result.json`](result.json). Definitions: [`analysis/rq2_reach.py`](../../analysis/rq2_reach.py). Care limits: [sources](../../docs/municipal_care_limits.md).

![Share of young street trees watered in a season, by group](reach.png)

## How it was measured

- **Trees.** Street trees of the 2026 inventory, aged 5–19 in the season: 74,648 trees and 327,283 trees-by-season in 534 planning areas, 2020–2025.
- **Reached.** At least one log between April and September. On average 1.3% of trees are reached in a season, and 0.5% on three or more days.
- **About equal.** A ratio between 0.80 and 1.25, the four-fifths convention. A group counts as reached less or more only if the whole interval lies outside that band.

## Main comparisons

<!-- table contrasts -->
| Comparison | Reached a season | Ratio (95% interval) | Smallest detectable ratio | Reading |
| --- | ---: | ---: | ---: | ---: |
| High-heat against low-heat areas | 2.7% against 0.5% | 5.17 (3.79 to 7.29) | 1.7× | reached more |
| No working pump within 200 m against one | 0.6% against 3.0% | 0.21 (0.17 to 0.26) | 1.5× | reached less |
| Municipal watering ended against still running | 1.2% against 2.1% | 0.56 (0.47 to 0.67) | 1.5× | reached less |
| Low-status areas against the rest | 1.7% against 1.2% | 1.42 (0.83 to 2.20) | 1.7× | unresolved |
| Least dense fifth against densest | 0.4% against 3.5% | 0.10 (0.06 to 0.15) | 1.9× | reached less |
| Fewest residents per street tree against most | 0.4% against 3.0% | 0.13 (0.09 to 0.20) | 1.9× | reached less |
<!-- end contrasts -->

With 2025 alone the order is the same: no pump 0.26, high heat 2.90, municipal watering ended 0.28, low status 1.07 (0.51–1.77). For regular care (three or more days), low-status areas drop to 0.70 (0.39–1.11), also unresolved.

## Need and water together

Share of young street trees reached in a season:

<!-- table need -->
| Heat of the area | Pump within 200 m | No pump within 200 m |
| --- | ---: | ---: |
| High | 4.3% | 1.2% |
| Medium | 3.0% | 0.6% |
| Low | 1.0% | 0.4% |
<!-- end need -->

Trees in hot areas without a pump nearby are reached no more often than trees in medium-heat areas overall (1.2%). They are 11% of young street trees: need is high there, and volunteers rarely act.

## With other differences held equal

One Poisson model with heat, municipal watering, pump, status, density, residents per street tree, age, season and district:

<!-- table adjusted -->
| Comparison, all else in the model equal | Ratio (95% interval) | Reading |
| --- | ---: | ---: |
| No working pump within 200 m | 0.40 (0.34 to 0.47) | reached less |
| High heat against low | 1.34 (0.91 to 2.00) | unresolved |
| Low status against the rest | 1.25 (0.75 to 1.79) | unresolved |
| Least dense fifth against densest | 0.43 (0.23 to 0.80) | unresolved |
| Municipal watering ended against still running | 1.34 (1.07 to 1.67) | unresolved |
<!-- end adjusted -->

- **Only pump access stays clear** among the factors the city can change.
- **"Municipal watering ended" changes direction** because the model compares trees of the same age. This is the pattern examined in the [care-limit test](../rq2_care_limit/report.md), where false limits give the same result. It is not evidence that volunteers step in.

## Is it really the pump?

These checks were added after the first run. Pumps stand in denser areas, and platform users may report pump status themselves.

<!-- table pumps -->
| Check | Planning areas with both | Ratio (95% interval) | Reading |
| --- | ---: | ---: | ---: |
| No working pump against one, same planning area | 446 | 0.44 (0.37 to 0.53) | reached less |
| No pump of any status against one, same planning area | 491 | 0.45 (0.37 to 0.55) | reached less |
| Only a broken or locked pump against a working one, same planning area | 241 | 0.58 (0.46 to 0.72) | reached less |
| Only a broken or locked pump against none, same planning area | 246 | 1.58 (1.12 to 2.24) | unresolved |
<!-- end pumps -->

- **Not only neighbourhood.** The gap persists among trees of the same planning area.
- **Not only who reports status.** Counting every mapped pump, working or not, gives the same ratio.
- **Working matters.** Trees whose only nearby pump is broken or locked are reached 0.58 times as often as trees near a working pump in the same area.
- **What remains open.** Pump status is from July 2026, while the logs run from 2020. A pump may also be recorded as broken because nobody nearby uses it. Only dated repairs can show whether repairing a pump brings more watering.

## Who the watered trees are

The trees used in the [targeting comparison](../rq4_targeting/comparison.md):

<!-- table profile -->
| Trees aged 5–19 in 2026 | Trees | High heat | Municipal watering ended | Pump within 200 m | Low status |
| --- | ---: | ---: | ---: | ---: | ---: |
| All young street trees | 48,825 | 22% | 60% | 29% | 9% |
| Watered at least once | 3,025 | 42% | 62% | 62% | 11% |
| Watered in two or more seasons | 800 | 44% | 64% | 66% | 10% |
| Three or more log days in a season | 1,203 | 43% | 62% | 59% | 8% |
<!-- end profile -->

Volunteers already lean towards heat (42% against 22%) and even more towards pumps (62% against 29%). On municipal care and social status, the watered trees resemble all young trees.

## What this means for targeting

- **The gap to close is water access.** 71% of young street trees have no working pump within 200 m, and they are rarely reached.
- **Repairs look promising but are unproven.** 3,116 young trees have only a broken or locked pump within 200 m. The comparison above is a reason to request the dated repair records.
- **Support in low-status areas should aim at regular care.** Single waterings are not clearly rarer there; regular ones may be.

## Limits

- **Logged care is not all care.** Trees with no log may still be watered.
- **Trees removed before 2026 are missing,** as in every analysis based on the current inventory.
- **Area classes.** Heat, status and density describe the planning area. Heat is from 2023/24 and status from 2025.
- **Many comparisons.** Intervals are not corrected for their number. The pump results are far enough from equal for this not to matter; the others should be read with care.
