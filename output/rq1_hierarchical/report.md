# RQ1 hierarchical models, 30 November 2026

These are the main RQ1 models from the [analysis plan](../../docs/analysis_plan.md#rq1): hierarchical negative-binomial event models and a two-part daily volume model for logged watering of Berlin street trees. All 2020–2025 seasons had been inspected before the fit, and no plan was registered, so every result here is exploratory. Every model that was fitted is reported. Code: [`analysis/rq1_hierarchical.py`](../../analysis/rq1_hierarchical.py) with [`analysis/glmm.py`](../../analysis/glmm.py); numbers: [`results.json`](results.json).

## Data

- **Logs.** 52,884 platform logs (2,073,445 L) on street trees in the 2025 or 2026 inventory, assigned to 143 Bezirksregionen. Another 3,202 logs on park trees or unmatched identifiers are left out.
- **Days.** 1,044 April–September days from 2020 to 2025. The 2020 season starts on 18 May. The seven days from 16 to 22 June 2023 lack weather data and are dropped.
- **Panel.** 149,292 Bezirksregion-days, zero days included. 88% of them have no log.
- **Stock.** Street-tree stock per Bezirksregion comes from the 2025 inventory, ranging from 187 to 13,830 trees. This is current stock, not a historical risk set.
- **Weather.** DWD station Berlin-Tempelhof.

## Models

| Model | Outcome | Family |
| --- | --- | --- |
| Events | Logs per Bezirksregion-day, with log street-tree stock as offset | Negative binomial |
| Any watering | Whether any litres were logged (part 1 of volume) | Bernoulli, logit |
| Litres | Log litres on days with any log (part 2 of volume) | Gaussian |

- **Fixed effects:** year; weekday; Berlin public holidays; a natural spline of day of season (3 df); a natural spline of maximum temperature (Tmax; 4 df, centred at 25 °C); a natural spline of the dry spell ending yesterday (2 df); rain today and yesterday. The two volume parts also include log stock.
- **Random effects by Bezirksregion:** an intercept, a Tmax slope, and a separate intercept for each season (participation context).
- **Estimation:** modes and variances by penalised Fisher scoring with Laplace-EM.
- **Intervals:** cluster sandwiches over 14-day blocks of the season, so days that share citywide weather are not treated as independent.

All models converged.

## Heat, drought and rain

![Logs against maximum temperature and against days without rain](response.png)

The curves come from the same event model, fitted again on 14 December 2026 to obtain the values between the recorded points ([`curves.json`](curves.json), [`analysis/rq1_report.py`](../../analysis/rq1_report.py)). The new fit reproduces every ratio and interval in the tables below.

Ratios relative to a 25 °C day, with 95% intervals.

| Tmax | Events (rate ratio) | Any watering (odds ratio) | Litres on watering days (ratio) |
| --- | --- | --- | --- |
| 15 °C | 0.42 (0.34–0.51) | 0.42 (0.33–0.53) | 0.78 (0.71–0.87) |
| 20 °C | 0.64 (0.56–0.73) | 0.64 (0.56–0.73) | 0.89 (0.84–0.94) |
| 30 °C | 1.62 (1.45–1.80) | 1.78 (1.59–2.00) | 1.14 (1.09–1.19) |
| 35 °C | 2.62 (2.14–3.22) | 3.33 (2.59–4.30) | 1.29 (1.19–1.40) |

Heat mostly raises how many people log watering. It also raises the amount, but by less: on a 35 °C day a watering day carries 29% more litres than on a 25 °C day.

Event-rate ratios for other conditions:

| Condition | Rate ratio (95% interval) |
| --- | --- |
| 7 dry days before today, against none | 2.14 (1.73–2.63) |
| 14 dry days | 2.91 (2.37–3.58) |
| 21 dry days | 3.87 (3.04–4.93) |
| 10 mm of rain today | 0.64 (0.49–0.82) |
| 10 mm of rain yesterday | 0.78 (0.64–0.94) |
| Public holiday | 1.19 (0.97–1.47) |
| Sunday, against Monday | 1.27 (1.15–1.39) |
| Saturday, against Monday | 0.96 (0.84–1.09) |

## Litres and share of need

The question: how much more water is logged if every season day were 5 °C warmer?
- The answer averages over all modelled days and combines both parts of the volume model, with a smearing factor of 1.60 for the log scale.
- The model's ratio of warm to observed conditions is applied to the observed daily level. The fitted levels are within 6% of the observed ones (events 1.056, litres 0.983).
- Intervals come from 500 draws of the fixed effects.
- Above 31.5 °C, the highest spline knot, the Tmax response is extrapolated linearly on the log scale.

| | Observed per day | 5 °C warmer: ratio | 5 °C warmer: extra per day |
| --- | ---: | --- | --- |
| Logs | 50.7 | 1.66 (1.54–1.82) | +33 (27–42) |
| Litres | 1,986 L | 1.59 (1.50–1.68) | +1,162 L (993–1,342) |

Young street trees (15 years or younger) need 501,800–716,857 L a day under watering guidance.

- **Extra litres.** The extra 1,162 L a day covers **0.16–0.23%** of that need. The upper bound is 0.19–0.27%.
- **Threshold.** The smallest effect of interest is 1% of need, or 5,018–7,169 L a day. The upper bound is far below it, so the result rules out a heat response that large.
- **All logged water.** The whole of the logged water, 1,986 L a day, covers 0.28–0.40% of young street trees' need.
- **Upper bounds.** These shares count logs on street trees of every age, so they are upper bounds for young trees.
- **Logged, not actual.** Logged litres are only what volunteers record on the platform. Unlogged watering is not counted.

The pilot's rough figure was +1,890 L. That figure came from a log(1 + x) model of all linked logs, including park trees. The hierarchical model on street trees alone gives a smaller response of the same order.

## Stability across seasons

From a model with a linear heat slope for each season, the rate ratio per 5 °C around 25 °C was:

| Season | Rate ratio per 5 °C |
| --- | --- |
| 2020 | 1.55 (1.18–2.03) |
| 2021 | 1.80 (1.59–2.03) |
| 2022 | 1.47 (1.34–1.60) |
| 2023 | 1.88 (1.66–2.12) |
| 2024 | 1.45 (1.29–1.63) |
| 2025 | 1.52 (1.28–1.81) |

- **The slopes differ between seasons** (Wald χ²(5) = 19.5, p = 0.002).
- **The differences show no trend.** Early seasons (2020–2022) against late seasons (2023–2025) give a ratio of 1.00 (0.87–1.14).
- **The level of activity changed far more than the response to heat.** Holding weather fixed, the 2024 event rate was 0.14 times that of 2020.

## Held-out seasons

Each season was predicted from a model fitted to the other five, with variances fixed at the full-sample values. Predictions use only the Bezirksregion intercepts and heat slopes, not the season effects of the held-out year. Correlations are between predicted and observed citywide daily logs, on the log scale, so they ignore the season's overall level.

| Held out | Weather model: Pearson | Weather model: Spearman | Calendar only: Pearson | Calendar only: Spearman |
| --- | ---: | ---: | ---: | ---: |
| 2020 | 0.66 | 0.71 | 0.40 | 0.24 |
| 2021 | 0.76 | 0.77 | 0.62 | 0.65 |
| 2022 | 0.86 | 0.87 | 0.54 | 0.53 |
| 2023 | 0.82 | 0.84 | 0.51 | 0.47 |
| 2024 | 0.77 | 0.77 | 0.36 | 0.23 |
| 2025 | 0.74 | 0.74 | 0.33 | 0.32 |

Weather improves the prediction of daily activity in every season.

## Lag windows

These are the pilot's lag windows, refitted in the events model.

| Variant | Term | Rate ratio | 30 °C vs 25 °C | 35 °C vs 25 °C |
| --- | --- | --- | --- | --- |
| Main model | — | — | 1.62 (1.45–1.80) | 2.62 (2.14–3.22) |
| Previous seven days' rain in place of yesterday's rain and the dry spell (148,577 rows) | Per 10 mm | 0.70 (0.62–0.78) | 1.63 (1.47–1.81) | 2.71 (2.23–3.29) |
| Mean Tmax of the three days before, added | Per 5 °C | 1.29 (1.19–1.41) | 1.47 (1.34–1.61) | 2.18 (1.87–2.53) |

Heat builds up over several days. Part of the same-day response belongs to the days before, so a hot spell draws more watering than a single hot day.

## First and repeat watering

Each tree's first log of a season is counted as a first watering, and every later log as a repeat. Of the 52,884 logs:
- 13,909 are first waterings;
- 38,975 (74%) are repeats;
- the repeat share ranged from 69% in 2025 to 77% in 2022.

Event-rate ratios for each type of watering:

| Condition | First waterings | Repeats |
| --- | --- | --- |
| 30 °C vs 25 °C | 1.67 (1.42–1.97) | 1.64 (1.48–1.81) |
| 35 °C vs 25 °C | 3.35 (2.47–4.56) | 2.45 (2.06–2.92) |
| 21 dry days vs none | 5.60 (3.94–7.96) | 3.23 (2.58–4.04) |

- **Heat raises both.** At 30 °C the two responses are almost equal: the ratio of repeat to first is 0.98, with an interval of 0.81–1.18 if the two fits are treated as independent.
- **Extreme heat and long dry spells draw more new trees** into care than they add repeat visits. The intervals overlap, however.
- **Most logged water comes from people who keep returning** to the same trees within a season.

## Bezirksregionen

Watering rates per tree differ widely between Bezirksregionen:
- **Baseline rate:** the standard deviation of the log rate is 1.76, so a Bezirksregion one SD above average logs 5.8 times as much per tree.
- **Year to year:** each Bezirksregion's level also varies by season (SD 0.91).
- **Heat slope:** the slopes vary less (SD 0.19 per 5 °C). Among Bezirksregionen with enough logs, the rate ratio from 25 to 30 °C runs from about 1.1 to 2.5.
- **Weakly identified:** 28 of the 143 Bezirksregionen have fewer than 30 logs over the six seasons. Their slopes are close to the citywide value and not identified locally.

The two volume parts depend on stock differently:
- A larger street-tree stock raises the chance of any watering (log-stock coefficient 1.25).
- It does not raise the litres on watering days (−0.04).

## Limits

- **Logged, not actual.** Logs are only what volunteers record; the platform's coverage of actual watering is unknown. There is no outage calendar, so a zero means no log.
- **Current stock.** Stock comes from the current inventory. Trees felled between 2020 and 2024 are missing from the denominator, and new plantings are counted before they existed.
- **Weather.** A single station stands in for the whole city.
- **Approximate inference.** Laplace-EM estimates of the variances can be biased for binary outcomes. The sandwich intervals treat the random effects as penalised parameters and rest on 81 blocks of 14 days.
- **Not causal.** These are associations between weather and logging. They do not show that heat causes watering independently of campaigns or media attention on hot days.
- **School holidays** are not in these models. The [extensions](../rq1_extensions/report.md) add them, along with a platform-coverage check and planning-area pooling; none changes the results.

## Reading

Logged watering of street trees tracks heat and drought closely.
- **Hotter days:** a 30 °C day draws 62% more logs than a 25 °C day, a 35 °C day 2.6 times as many. Three weeks without rain nearly quadruple the rate.
- **Stability:** the response varies from season to season but shows no trend, and it predicts daily activity in seasons left out of the fit.
- **In litres:** the response is small. A day 5 °C warmer adds about 1,200 L across Berlin, a fifth of a percent of what young street trees need. Even its upper bound is at most about a quarter of the 1% smallest effect of interest.
- **What it means for the thesis:** volunteer watering responds to drought, but as recorded it supplies a small fraction of the water young street trees need. RQ2 and RQ4 should treat it as a complement to municipal watering, not a substitute.
