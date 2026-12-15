# What the tree-outcome results rule out, 15 December 2026

**Question.** The survival and crown-health results are inconclusive. Which effects do they still rule out, how much could unlogged watering hide, and does logged care show more clearly where the city no longer waters?

**Answer.**

1. **No survival comparison rules out a benefit that matters, and none shows one.** Read with the two tests of the [four-year plan](../../docs/rq3_four_year_survival_protocol.md), all 13 comparisons of logged care, pumps and the municipal care limit are inconclusive. The one-year test leaves open a reduction of up to 0.76 points a year, against 0.5 as the smallest of interest. It rules out harm of that size.
2. **Unlogged watering cannot make the results clearer.** It shrinks every comparison by the same factor, so an interval that includes zero still includes it. It does widen what stays possible. For the one-year estimate to reach 0.5 points, 58% of never-logged young trees would need the same care without anyone logging it.
3. **Logged care shows no more clearly where municipal watering has ended.** There, watered young trees were removed 0.14 points *more* often than comparable trees (95% from 1.00 more to 0.81 fewer). The gap sits among trees the city still waters: 0.52 points fewer removals, Holm p 0.048 from the cluster-robust error. The bootstrap interval includes zero, however (from 0.29 more to 1.24 fewer), and the gap rests on 8 removals. Water from the city and from volunteers both reach those trees. A gap that appears only there points to selection or chance, not to the logged water.

All of this is exploratory. Steps 1 and 2 recompute nothing about watering: they read the recorded results again. Step 3 adds four tests. Numbers: [`result.json`](result.json). Definitions: [`analysis/rq3_bounds.py`](../../analysis/rq3_bounds.py).

## How the results are read

**All values are turned so that positive means a benefit:** fewer removals, or a greener crown, with care or a working pump. The source reports count fewer removals as negative.

- **Test A, benefit shown.** The 95% interval lies wholly above zero.
- **Test B, a benefit of Δ or more ruled out.** The 90% interval lies wholly below Δ (one-sided 5%; Lakens et al., 2018). Δ is 0.5 points of removal risk a year, as in the four-year plan, and 0.0019 NDVI for crowns, half a year of crown development, as in the [crown-health plan](../../docs/rq3_crown_health_protocol.md).
- **Inconclusive** means neither test holds. Then the upper end of the 90% interval is the largest benefit the data do not rule out.

Each of the 16 survival rows was rerun with its own seed, and each reproduced its archived 95% interval exactly before anything new was read. Three rows are checks: older trees with logged care, older trees near a pump, and the care-limit comparison two years too early.

## Survival

<!-- table survival -->
| Comparison | Benefit (95%) | 90% interval | A: benefit shown | B: benefit of Δ ruled out | Largest benefit not ruled out | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Any log 2020–2024, ages 0–15 (one-year test)** | +0.21 (−0.40 to +0.86) | −0.27 to +0.76 | no | no | +0.76 | Inconclusive |
| S1. Any missing identifier counted as removed | +0.22 (−0.40 to +0.86) | −0.27 to +0.76 | no | no | +0.76 | Inconclusive |
| S2. 500 L or more in a season | +0.67 (−0.64 to +1.67) | −0.37 to +1.49 | no | no | +1.49 | Inconclusive |
| S3. Check: older trees, 16–40 | +0.30 (−0.12 to +0.69) | −0.06 to +0.63 | no | no | +0.63 | Inconclusive |
| S4. Matched within planning area | +0.13 (−0.54 to +0.86) | −0.43 to +0.72 | no | no | +0.72 | Inconclusive |
| x6. Any log, ages 0–5 | +0.21 (−0.90 to +1.37) | −0.72 to +1.21 | no | no | +1.21 | Inconclusive |
| x7. Three or more log days in a season | +0.30 (−0.40 to +1.14) | −0.30 to +1.00 | no | no | +1.00 | Inconclusive |
| x8. Logs in two or more seasons | +0.50 (−0.33 to +1.13) | −0.19 to +1.03 | no | no | +1.03 | Inconclusive |
| **Working pump within 200 m, ages 0–15** | +0.16 (−0.24 to +0.61) | −0.17 to +0.53 | no | no | +0.53 | Inconclusive |
| The same, also matched on genus group | +0.40 (−0.01 to +0.83) | +0.05 to +0.77 | no | no | +0.77 | Inconclusive |
| The same, only trees past municipal watering | +0.44 (−0.24 to +1.19) | −0.14 to +1.05 | no | no | +1.05 | Inconclusive |
| Check: the same, ages 16–40 | −0.04 (−0.35 to +0.27) | −0.31 to +0.22 | no | yes | +0.22 | No benefit detected; a benefit of Δ or more is ruled out |
| Working pump against only a broken one, ages 0–15 | −0.06 (−1.09 to +0.75) | −0.89 to +0.65 | no | no | +0.65 | Inconclusive |
| **Care limit: ages 9–10 to 11–12** | +0.17 (−2.05 to +2.46) | −1.76 to +2.06 | no | no | +2.06 | Inconclusive |
| Care limit: ages 8–10 to 11–13 | −0.23 (−2.04 to +1.36) | −1.76 to +1.09 | no | no | +1.09 | Inconclusive |
| Check: care limit two years early, ages 7–8 to 9–10 | +0.49 (−1.54 to +2.54) | −1.23 to +2.24 | no | no | +2.24 | Inconclusive |
<!-- end survival -->

- **Every comparison that matters is inconclusive.** The intervals are wide because removals are rare: 1.0–1.4% a year among young trees.
- **Harm is ruled out more often than benefit.** For the one-year test, and for trees near a working pump, the data exclude an increase in removals of 0.5 points or more.
- **The checks behave as checks should.** Older trees near a pump, which depend less on watering, are the only row where a benefit of Δ is ruled out. Older trees with logged care are not: their gap (0.30 points) is as large as young trees', as the [one-year note](../../docs/rq3_one_year_survival_deviation.md) already reported.
- **Closest to a benefit.** Matched on genus as well, trees near a working pump have a 90% interval wholly above zero (0.05 to 0.77 points), but the 95% interval just includes zero. The [levers report](../rq3_levers/report.md) already treats this as a reason to repeat the test with more years.

## Crown health

<!-- table crown -->
| Comparison | Benefit (95%) | 90% interval | A: benefit shown | B: benefit of Δ ruled out | Largest benefit not ruled out | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Trend over levels of care (primary)** | +0.0055 (−0.0016 to +0.0123) | −0.0005 to +0.0112 | no | no | +0.0112 | Inconclusive |
| Check: change before the platform, 2015–2020 | −0.0018 (−0.0115 to +0.0081) | −0.0098 to +0.0067 | no | no | +0.0067 | Inconclusive |
| Check: older trees, 16–40 | +0.0014 (−0.0045 to +0.0066) | −0.0034 to +0.0058 | no | no | +0.0058 | Inconclusive |
| S3. Sustained care only | +0.0118 (−0.0005 to +0.0224) | +0.0018 to +0.0207 | no | no | +0.0207 | Inconclusive |
| S4. Any log | +0.0026 (−0.0013 to +0.0065) | −0.0007 to +0.0059 | no | no | +0.0059 | Inconclusive |
| S5. 500 L or more in a season | +0.0041 (−0.0089 to +0.0157) | −0.0062 to +0.0140 | no | no | +0.0140 | Inconclusive |
| S6. Logs in the dry 2022 season | −0.0001 (−0.0046 to +0.0049) | −0.0039 to +0.0041 | no | no | +0.0041 | Inconclusive |
<!-- end crown -->

The primary crown result leaves open a gain of up to 0.0112 NDVI at one-sided 5%, three years of crown development. The [crown-health report](../rq3_crown_health/report.md) gives 0.0123, the end of the 95% interval. Sustained care alone has a 90% interval above zero (0.0018 to 0.0207), as that report notes for its cluster-robust interval. Its 95% interval includes zero.

## If some comparison trees were watered without a log

People who water without logging, other initiatives and district contractors also reach trees counted as never watered. If a share u of those trees received the same care as the logged trees, every logged-care difference shrinks by the factor 1 − u. The table divides estimates and intervals by 1 − u. Nothing measures u. Municipal watering reaches both groups and is a separate question, taken up in the next section.

<!-- table unlogged survival -->
| Comparison | As observed (95%) | If 10% of controls had unlogged care | If 25% of controls had unlogged care | If 50% of controls had unlogged care | Share for the estimate to reach Δ |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Any log 2020–2024, ages 0–15 (one-year test)** | +0.21 (−0.40 to +0.86) | +0.23 (−0.44 to +0.96) | +0.28 (−0.53 to +1.15) | +0.42 (−0.80 to +1.72) | 58% |
| S1. Any missing identifier counted as removed | +0.22 (−0.40 to +0.86) | +0.24 (−0.44 to +0.96) | +0.29 (−0.53 to +1.15) | +0.44 (−0.80 to +1.72) | 56% |
| S2. 500 L or more in a season | +0.67 (−0.64 to +1.67) | +0.74 (−0.71 to +1.86) | +0.89 (−0.85 to +2.23) | +1.34 (−1.28 to +3.34) | already |
| S4. Matched within planning area | +0.13 (−0.54 to +0.86) | +0.14 (−0.60 to +0.96) | +0.17 (−0.72 to +1.15) | +0.26 (−1.08 to +1.72) | 74% |
| x6. Any log, ages 0–5 | +0.21 (−0.90 to +1.37) | +0.23 (−1.00 to +1.52) | +0.28 (−1.20 to +1.83) | +0.42 (−1.80 to +2.74) | 58% |
| x7. Three or more log days in a season | +0.30 (−0.40 to +1.14) | +0.33 (−0.44 to +1.27) | +0.40 (−0.53 to +1.52) | +0.60 (−0.80 to +2.28) | 40% |
| x8. Logs in two or more seasons | +0.50 (−0.33 to +1.13) | +0.56 (−0.37 to +1.26) | +0.67 (−0.44 to +1.51) | +1.00 (−0.66 to +2.26) | already |
<!-- end unlogged survival -->

<!-- table unlogged crown -->
| Comparison | As observed (95%) | If 10% of controls had unlogged care | If 25% of controls had unlogged care | If 50% of controls had unlogged care | Share for the estimate to reach Δ |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Trend over levels of care (primary)** | +0.0055 (−0.0016 to +0.0123) | +0.0061 (−0.0018 to +0.0137) | +0.0073 (−0.0022 to +0.0164) | +0.0109 (−0.0033 to +0.0247) | already |
| S3. Sustained care only | +0.0118 (−0.0005 to +0.0224) | +0.0131 (−0.0005 to +0.0249) | +0.0157 (−0.0006 to +0.0298) | +0.0236 (−0.0009 to +0.0448) | already |
| S4. Any log | +0.0026 (−0.0013 to +0.0065) | +0.0029 (−0.0014 to +0.0073) | +0.0035 (−0.0017 to +0.0087) | +0.0053 (−0.0026 to +0.0131) | already |
| S5. 500 L or more in a season | +0.0041 (−0.0089 to +0.0157) | +0.0045 (−0.0099 to +0.0174) | +0.0054 (−0.0118 to +0.0209) | +0.0081 (−0.0178 to +0.0314) | already |
| S6. Logs in the dry 2022 season | −0.0001 (−0.0046 to +0.0049) | −0.0001 (−0.0052 to +0.0055) | −0.0001 (−0.0062 to +0.0065) | −0.0001 (−0.0093 to +0.0098) | never |
<!-- end unlogged crown -->

- **Whether zero lies inside an interval never changes.** Unlogged care cannot turn these inconclusive results into clear ones, in either direction.
- **What stays possible grows.** With half the comparison trees cared for unlogged, the one-year test would leave open a reduction of up to 1.72 points, twice the 0.86 it leaves open now.
- **Survival point estimates.** Two (500 L in a season, logs in two seasons) already reach Δ; they rest on 1 and 3 removals among watered trees. The others would reach it at shares of 40–74%.
- **Crown point estimates** already exceed Δ, which is why the crown result is inconclusive rather than null.

## Where the city no longer waters

Logs should matter most where they are the main extra water: past the age at which the district stops watering ([limits](../../docs/municipal_care_limits.md)). These four comparisons split the planned tests at that age. Survival uses the 2025 season. Crowns use trees past the age in every season from 2020 to 2025, against the other trees of the same districts. Spandau and Marzahn-Hellersdorf state no age and are left out.

<!-- table municipal -->
| Comparison | Trees with care | Benefit (95%) | p | Holm p | Reading |
| --- | ---: | ---: | ---: | ---: | ---: |
| One-year test, trees past municipal watering in 2025 | 1,066 | −0.14 (−1.00 to +0.81) | 0.590 | 1.000 | Inconclusive |
| One-year test, trees still under it in 2025 | 1,059 | +0.52 (−0.29 to +1.24) | 0.012 | 0.048 | Inconclusive |
| Crown trend, trees past municipal watering in every season 2020–2025 | 569 | +0.0031 (−0.0076 to +0.0135) | 0.558 | 1.000 | Inconclusive |
| Crown trend, the other trees of the same districts | 1,183 | +0.0062 (−0.0028 to +0.0150) | 0.170 | 0.511 | Inconclusive |
<!-- end municipal -->

- **No larger gap past municipal care.** Past it, the survival estimate points the other way (−0.14 points), and the crown estimate is half that among the other trees (+0.0031 against +0.0062 NDVI). All four intervals are wide.
- **The survival gap among trees under municipal care** is the only Holm-adjusted p-value below 0.05 in the RQ3 test batches. It comes from the cluster-robust standard error. The bootstrap over planning areas, used for every interval in these reports, gives an interval that includes zero. The two disagree because removals are so rare (8 among 1,059 watered trees), which is also what happened with x8 in the [exploratory tests](../rq3_exploratory/report.md). It is one of four tests, run after many others on the same trees, and in a place where logged water should matter least. It is not evidence that logged care helps.
- **Crowns past municipal care** rest on 569 trees with care, 54 of them sustained.

## Use in the thesis

- RQ3 reports each result with the largest benefit it leaves open, not only with "inconclusive".
- [RQ4](../../docs/rq4_targeting_design.md) keeps carrying the whole interval. Unlogged care would widen it upwards, which favours support, but only by an amount nothing measures.
- The four-year test, which could narrow these intervals, is future work: the thesis does not count on CityLAB's earlier tree tables.

## Limits

- **One year of removals,** 2025 to 2026, for any reason, building work included.
- **The unlogged model is simple.** It assumes unlogged care works like logged care and is not more common near logged trees. Care that reaches only some trees partly would shrink the factor less.
- **The past-care split** uses the districts' latest statements, which may not match practice in every street.

## Reference

Lakens, D., Scheel, A. M., and Isager, P. M. (2018). Equivalence testing for psychological research: A tutorial. *Advances in Methods and Practices in Psychological Science*, 1(2), 259–269. https://doi.org/10.1177/2515245918770963
