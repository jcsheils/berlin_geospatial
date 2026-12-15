# Is the RQ1 weather model too simple? A benchmark, 14 December 2026

**Question.** The [RQ1 event model](../rq1_hierarchical/report.md) describes heat and drought with a few smooth curves and no interactions. Does a far more flexible model predict left-out seasons better?

**Answer.**

1. **No.** TabPFN reaches a mean correlation of 0.768 with the observed days of a left-out season, the RQ1 model 0.767. The difference is +0.001 (95% −0.015 to 0.020).
2. **The simple curves are enough.** With the same inputs, the flexible model finds no interaction or threshold that improves the prediction.
3. **Weather history adds a little.** Rain over the previous week and heat over the previous three days raise TabPFN's score by +0.032 (0.019 to 0.046). A spline regression gains a similar +0.025 (0.012 to 0.041) from the same two inputs.

This is exploratory. All seasons had been inspected before. The models, checks and reading rule below were settled before the first run. One comparison was added after it: the spline regression with and without weather history.

**Files.** Code: [`analysis/rq1_benchmark.py`](../../analysis/rq1_benchmark.py). Numbers: [`result.json`](result.json), [`daily.csv`](daily.csv), [`tabpfn_predictions.csv`](tabpfn_predictions.csv), [`tabpfn_run.json`](tabpfn_run.json).

## How it was measured

- **Task.** Predict the logs of each April–September day across Berlin in one season from the other five: 1,044 days, 2020–2025.
- **Score.** Correlation between predicted and observed daily logs on the log scale, averaged over the six seasons. It ignores a season's overall level, which weather cannot predict.
- **Inputs.** Maximum temperature, rain today and yesterday, dry days before today, weekday, public holiday and day of year.
- **Reading rule.** A difference of 0.05 matters. Weather itself adds about 0.31 to a model with the calendar alone.
- **Intervals.** 2,000 resamples of 14-day blocks within seasons. They do not include the uncertainty of refitting the models.

| Model | What it is |
| --- | --- |
| RQ1 model | Hierarchical negative-binomial model on 143 Bezirksregionen, summed to the city. The refit reproduces the recorded score of every season |
| Spline regression | The same curves in a linear regression on one citywide row a day |
| TabPFN | TabPFN-2, a neural network for small tables, pretrained on synthetic data ([Hollmann et al. 2025](https://doi.org/10.1038/s41586-024-08328-6)). Same citywide rows and inputs, default settings |

The spline regression separates two things that differ between the RQ1 model and TabPFN: the table and the flexibility.

TabPFN and the spline regression need the level of each training season removed first. This uses season effects estimated on the training seasons only.

## Results

| Left-out season | RQ1 model | Spline regression | TabPFN |
| --- | ---: | ---: | ---: |
| 2020 | 0.656 | 0.638 | 0.620 |
| 2021 | 0.757 | 0.774 | 0.777 |
| 2022 | 0.859 | 0.850 | 0.858 |
| 2023 | 0.823 | 0.848 | 0.812 |
| 2024 | 0.768 | 0.785 | 0.797 |
| 2025 | 0.741 | 0.736 | 0.746 |
| **Mean** | **0.767** | **0.772** | **0.768** |

| Comparison | Difference in mean correlation (95% interval) | Reading |
| --- | ---: | --- |
| TabPFN against the RQ1 model | +0.001 (−0.015 to 0.020) | about as good |
| TabPFN against the spline regression | −0.003 (−0.017 to 0.014) | about as good |
| Spline regression against the RQ1 model | +0.004 (−0.005 to 0.012) | about as good |

TabPFN is ahead of the RQ1 model in three seasons and behind in three. The two models also agree day by day: their predictions correlate at 0.94–0.97 within every season.

## Checks

| Check | Result |
| --- | --- |
| TabPFN without weather | 0.414. The RQ1 model without weather has 0.459, so TabPFN also gains its accuracy from weather |
| Plain season means removed instead of season effects | 0.766, −0.001 against the RQ1 model (−0.016 to 0.018) |
| Eight possible outage days left out | Both 0.789, difference 0.000 (−0.016 to 0.020) |
| Weather history added (1,039 days) | TabPFN 0.801, spline regression 0.799; difference +0.002 (−0.011 to 0.020) |
| Weather history against none, TabPFN | +0.032 (0.019 to 0.046): a clear gain, but below the 0.05 that matters |
| The same for the spline regression (added after the run) | +0.025 (0.012 to 0.041): a similar gain |

The gain from weather history fits the [lag windows](../rq1_hierarchical/report.md#lag-windows) of the main report, where heat of the days before also raised logging.

## What it means

- **For RQ1.** The reported heat and drought curves do not miss structure that a flexible model would find in these inputs. The simpler model stays, because it also gives effects with intervals.
- **What limits the prediction.** Three different models reach the same score. Better prediction more likely needs other information than a more complex model, for example on campaigns, media attention or the number of active volunteers. None of these was tested.

## Limits

- **Prediction only.** A good score does not show that heat causes watering.
- **Citywide days.** The benchmark says nothing about differences between neighbourhoods.
- **One flexible model.** TabPFN-2 was used for its open licence. Newer versions or other methods could do better.
- **Level left out.** No model here predicts how active a whole season will be. Activity fell to 0.14 times the 2020 rate in 2024, with weather held equal.
