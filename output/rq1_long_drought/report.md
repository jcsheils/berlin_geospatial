# Does volunteer watering build or fade as a drought goes on? 15 December 2026

**Question.** As a dry spell lengthens, or a dry month accumulates, do volunteers log more watering or tire of it? The [main RQ1 models](../rq1_hierarchical/report.md) cannot show this. Their dry-spell curve has its last knot at 11 days, so it is straight beyond that, and they hold no measure of dryness over the past month.

**Answer.**

1. **Effort builds, with no sign of fading.** Beyond two dry weeks, logs rise by 1.44 times a week (95% 1.12 to 1.84), no less steeply than between days 7 and 14. After 28 dry days there are 5.4 times as many logs as after a rainy day. This rests on 55 season days with more than 14 dry days, 11 of them with more than 21.
2. **A dry month adds to the current dry spell.** With 30 mm less rain over the previous 30 days, about the spread between the driest and the wettest quarter of season days (25 against 56 mm), there are 1.41 times as many logs (1.23 to 1.62). This holds with the dry spell and yesterday's rain already in the model.
3. **No heat fatigue.** Each hot day (30 °C or more) in the previous fortnight goes with 1.10 times as many logs. The response to today's heat does not weaken after a hot fortnight: 1.50 times at 30 °C against 25 °C after no hot day, 1.54 after six.
4. **One hint of fading, in a description only.** In the seven longest dry spells, logs keep rising week by week, but from the third week on they fall a little short of what the main model expects.

**What this changes.** Part of the main heat response belongs to dry months. With the 30-day rain in the model, a 30 °C day brings 1.50 times as many logs as a 25 °C day instead of 1.62, and 21 dry days 2.95 times instead of 3.87. The main model is not changed. The water stays small however long the drought: logged litres cover 0.28–0.40% of young street trees' need ([RQ1](../rq1_hierarchical/report.md)).

All of this is exploratory: every season had been inspected before. Numbers: [`result.json`](result.json). Definitions: [`analysis/rq1_long_drought.py`](../../analysis/rq1_long_drought.py).

## What was fitted

Each variant changes one thing in the main events model: daily logs on street trees by Bezirksregion, negative binomial, with the same calendar, heat, rain and random effects, and intervals over 14-day blocks.

- **L1, shape.** Straight segments for dry days 0–7, 7–14 and beyond 14 replace the spline. Fading would show as a flatter slope beyond 14 days.
- **L2, slow drought.** Rain over the previous 30 days is added. A slow drought would show as more logs after a dry month, whatever the current spell.
- **L3, heat fatigue.** Hot days in the previous 14 days are added, with their interaction with today's heat. Fatigue would show as a weaker heat response after a hot fortnight.

The three tests are Holm-adjusted.

<!-- table tests -->
| Test | Rate ratio (95%) | p | Holm p |
| --- | ---: | ---: | ---: |
| L1. Slope beyond 14 dry days against the slope from 7 to 14 (ratio of weekly ratios) | 1.21 (0.80–1.84) | 0.37 | 0.75 |
| L2. 30 mm less rain over the previous 30 days | 1.41 (1.23–1.62) | <0.001 | <0.001 |
| L3. Heat response per hot day in the previous 14 days | 1.00 (0.98–1.03) | 0.71 | 0.75 |
<!-- end tests -->

## The dry-spell curve without a fixed shape

<!-- table shape -->
| Logs | Straight segments (L1) | Main model's spline |
| --- | ---: | ---: |
| 7 dry days against none | 2.21 (1.76–2.77) | 2.13 (1.73–2.63) |
| 14 dry days against none | 2.62 (2.10–3.28) | 2.91 (2.36–3.58) |
| 21 dry days against none | 3.77 (2.91–4.88) | 3.87 (3.04–4.93) |
| 28 dry days against none | 5.42 (3.45–8.51) | — |
| Per week, days 0–7 | 2.21 (1.76–2.77) | — |
| Per week, days 7–14 | 1.19 (0.94–1.50) | — |
| Per week, beyond 14 days | 1.44 (1.12–1.84) | — |
<!-- end shape -->

- **The two curves agree up to three weeks.** The main model's straight extension beyond 11 days was not hiding a plateau.
- **Beyond three weeks, data are thin.** Only 11 season days had more than 21 dry days, 9 of them in the spell of August and September 2024. The 28-day value extends the last segment and has a wide interval.

## Heat after a hot fortnight

<!-- table fatigue -->
| Hot days in the previous 14 days | Logs at 30 °C against 25 °C (95%) | Season days with this many |
| --- | ---: | ---: |
| 0 | 1.50 (1.34–1.68) | 586 |
| 3 | 1.52 (1.39–1.66) | 84 |
| 6 | 1.54 (1.38–1.73) | 18 |
<!-- end fatigue -->

Recent heat raises the level of logging, but not the response to the next hot day. Heat-wave spells draw more watering than single hot days, as the [lag windows](../rq1_hierarchical/report.md) already showed.

## The longest dry spells, week by week

Logs observed against the main model's fitted values, summed over Bezirksregionen, in every dry spell of 18 days or more in the panel. A ratio above 1 means more logs than the model expects.

<!-- table spells -->
| Dry spell | Week 1 | Week 2 | Week 3 | Day 22 on |
| --- | ---: | ---: | ---: | ---: |
| 2022-04-01 to 2022-04-04 (20 days) | — | — | 1.40 | — |
| 2022-04-16 to 2022-05-07 (22 days) | 1.50 | 1.45 | 1.16 | 0.71 |
| 2022-07-28 to 2022-08-15 (19 days) | 0.99 | 0.94 | 0.85 | — |
| 2023-05-25 to 2023-06-15 (22 days) | 1.26 | 1.18 | 1.04 | 1.20 |
| 2024-05-05 to 2024-05-22 (18 days) | 1.58 | 1.25 | 0.40 | — |
| 2024-08-11 to 2024-09-09 (30 days) | 1.38 | 0.99 | 0.91 | 0.89 |
| 2025-04-01 to 2025-04-18 (18 days) | 1.08 | 1.05 | 0.69 | — |
| **All of them** | **1.15** | **1.08** | **0.96** | **0.89** |
<!-- end spells -->

- **Logs rise through every long spell,** but the model expects a little more than it gets from the third week on. Pooled over the spells, the ratio falls from 1.15 in the first week to 0.89 after day 21.
- **This is a description, not a test.** The spells differ in season and heat. Five of the seven fall in April to June, and the model fits the first weeks of those spells low. Two began before 1 April, so their first weeks lie outside the panel. The formal test (L1) finds no flatter slope.

## Limits

- **Logs, not watering.** A long spell may also change who logs.
- **Few long spells.** Seven spells of 18 days or more; one of 30 days.
- **Events only.** The litres model was not refitted, so the change in litres per log over a spell is not measured.
- **One station.** Rain and heat come from Berlin-Tempelhof, as in the main models.
