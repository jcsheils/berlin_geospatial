# Inputs of the targeting comparison, 14 December 2026

These counts show which inputs the [RQ4 design](../../docs/rq4_targeting_design.md) can use and whether its aims conflict. They read no watering data and rank no tree or area. Numbers: [`inputs.json`](inputs.json). Code: [`analysis/rq4_targeting_inputs.py`](../../analysis/rq4_targeting_inputs.py).

**Population.** 48,825 street trees aged 5–19 in 2026. Heat and social status describe the planning area, not the tree; 438 trees have no class. Pump status is from OpenStreetMap on 27 July 2026, and distances are straight lines.

## Do the aims point to the same trees?

| Group | Young street trees | Within 200 m of a working pump |
| --- | ---: | ---: |
| High-heat areas | 10,433 | 51.9% |
| Medium-heat areas | 17,570 | 28.3% |
| Low-heat areas | 20,384 | 19.5% |
| Low or very low social status | 4,392 | 41.9% |
| Medium or high social status | 43,995 | 28.5% |
| High heat **and** low status | 542 | 50.9% |
| All | 48,825 | 29.4% |

- **Heat and equity mostly pick different trees.** Of the trees in high-heat areas, 5.2% stand in low-status areas. Of the trees in low-status areas, 12.3% stand in high-heat areas.
- **Heat and water access partly agree.** Half the trees in high-heat areas have a working pump within 200 m, against a fifth in low-heat areas (rank correlation across 532 planning areas: 0.39).
- **Most young trees have no pump nearby.** 71% have no working pump within 200 m; 63% if every pump of unknown status works.
- **Repairs alone reach few trees.** 3,116 young trees (6.4%) have only a broken or locked pump within 200 m.
- **Many are past municipal watering.** In the ten districts with a [stated age limit](../../docs/municipal_care_limits.md), 29,156 of 42,834 young trees (68.1%) are older than that limit. Spandau and Marzahn-Hellersdorf state none. (An earlier version of this count used wrong limits for four districts.)

## How large is the problem?

- **Logged water.** All logs on street trees average 1,986 L a day in season. At the reference need of 10–14 L a day, that would fully water 139–199 of the 50,180 street trees aged 15 or younger.
- **A supported tree.** Supporting 2,000 trees, about as many as volunteers water in a median season (2,081), takes 2.8–5.2 million litres at the reference need. That is 4 to 33 times what volunteers log in a season.
- **Cost if contractors did it.** €140,000–312,000 a season for 2,000 trees, at €7–12 per watering and 10–13 waterings.
- **Break-even.** The [one-year survival estimate](../rq3_one_year_survival/corrected.json) is 0.21 percentage points fewer removals a year (95% interval: 0.86 fewer to 0.40 more). At €3,000 per replacement, care would save about €6 per tree and year, and at most €26. This uses an inconclusive association, counts replacements only and leaves out shade, cooling and any later benefit.

## Limits

- Heat and status are area classes, so trees in one planning area share them.
- A pump counts as working if OpenStreetMap says so; the status may be out of date.
- No open data on sealed tree pits were found. Species drought grades cover 86% of these trees: 78% are graded suitable for dry sites, 8% poorly suited, 14% not graded ([sources](../../analysis/drought_grades.py)).
