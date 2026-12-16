# Turnout and votes in the reach comparison, 16 December 2026

**Question.** Is logged care reached differently in planning areas where turnout is low, or where a party wins many votes? The [reach comparison](../rq2_reach/report.md) looked at heat, pumps, municipal care, social status and density. The November design adds turnout. Turnout and second votes come from the state election of 20 September 2026, carried to planning areas by the [crosswalk](../turnout_crosswalk/report.md).

**Answer.**

1. **Where the Greens win many votes, trees are reached far more often.** In the fifth of planning areas with the highest Greens share, 3.19% of young street trees are reached in a season, against 0.37% in the lowest fifth: 8.7 times as often (95% 5.2–16.8). With heat, pumps, municipal care, status, density and district held equal, it is still 3.6 times (1.9–7.7).
2. **Low turnout goes with less reach once social status is held equal.** On its own, the lowest-turnout fifth is reached 0.67 times as often as the highest, and the interval (0.37–1.10) leaves this unresolved. Turnout is lowest where social status is lowest (rank correlation −0.72 across areas), and low-status areas tend to be reached more (1.42, unresolved). With status, density and the rest held equal, the lowest-turnout fifth is reached 0.40 times as often (0.21–0.67). At the same turnout, low-status areas are reached 2.03 times as often as others (1.16–3.19), against 1.25 (0.75–1.79) in the reach model.
3. **Together, neither stands clear.** Turnout and the Greens' share go together across areas (rank correlation 0.60). In one model with both, the lowest-turnout fifth is reached 0.60 times as often (0.29–1.09) and the top Greens fifth 2.34 times (1.13–5.27). Both point the same way as alone, but neither interval lies wholly outside the band, so the data cannot say which of the two goes with reach. Low status stays at 1.98 (1.14–3.06).
4. **The other parties' gaps follow density.** On their own, the areas where Die Linke wins most are reached 4.1 times as often as where it wins least, and those where the CDU or the AfD wins most 0.27 and 0.11 times as often. Die Linke is strongest in the dense inner city, the CDU and the AfD at the edge. Held equal for density and the rest, all three are unresolved (1.34, 0.80 and 0.49). SPD is unresolved either way (1.57 and 1.77).
5. **Regular care and 2025 alone point the same way.** For regular care (three or more log days), the lowest-turnout fifth is reached less even before adjustment: 0.41 (0.22–0.67). The Greens gap holds in both checks (8.5 and 4.5 times). SPD areas are reached more in both checks (2.20 and 2.54 times), though not in the main comparison.

**What this changes.** Each of turnout and the Greens' share describes where logged care is, beyond density, pumps and status, but the two cannot be told apart. Held equal for either, low-status areas are reached 1.75–2.03 times as often as others; neither interval clears the 1.25 mark. They are not levers the city controls, so they describe reach and are not treatments. They describe places, not volunteers: nothing here shows who waters, or how anyone voted.

This is exploratory. It makes twelve main comparisons without a multiplicity correction. A group counts as reached more or less only if the whole 95% interval lies outside 0.80–1.25. The detectable ratio, about 1.8 for every contrast, was computed before reach by turnout or votes was read ([`design.json`](design.json)). Numbers: [`result.json`](result.json). Definitions: [`analysis/rq2_votes.py`](../../analysis/rq2_votes.py).

![Young street trees reached by logged care, by fifth of planning areas](reach_by_fifth.png)

## How it was measured

- **Trees and measure.** As in the [reach comparison](../rq2_reach/report.md): street trees of the 2026 inventory aged 5–19 in the season, 2020–2025, reached if they have at least one log between April and September. Its six contrasts were recomputed first and are identical.
- **Areas.** 530 of the 534 planning areas have a usable turnout (at least 300 eligible voters). 327,241 of the 327,283 tree-seasons lie in them.
- **Groups.** Fifths of planning areas by turnout and by each party's share of valid second votes. The five parties are those above 5% citywide.
- **Contrasts.** For turnout, the lowest fifth is compared with the highest. For each party, the highest fifth is compared with the lowest.
- **Adjusted.** The reach model's Poisson regression (heat, municipal care, pump within 200 m, status, density, residents per tree, age, season, district), with one new group added at a time.
- **Intervals.** Bootstrap over planning areas, 2,000 draws, seed 42.

## Main comparisons

<!-- table contrasts -->
| Contrast | Reached in a season | Ratio (95%) | Reading | Adjusted ratio (95%) | Adjusted reading | Detectable |
| --- | --- | --- | --- | --- | --- | --- |
| Lowest turnout fifth against highest | 1.06% / 1.58% | 0.67 (0.37–1.10) | unresolved | 0.40 (0.21–0.67) | reached less | 1.80 |
| Most Die Linke votes: top fifth against bottom | 2.83% / 0.69% | 4.10 (2.87–6.06) | reached more | 1.34 (0.68–2.73) | unresolved | 1.81 |
| Most CDU votes: top fifth against bottom | 0.70% / 2.61% | 0.27 (0.19–0.38) | reached less | 0.80 (0.48–1.31) | unresolved | 1.82 |
| Most AfD votes: top fifth against bottom | 0.36% / 3.10% | 0.11 (0.05–0.19) | reached less | 0.49 (0.19–0.94) | unresolved | 1.80 |
| Most Greens votes: top fifth against bottom | 3.19% / 0.37% | 8.70 (5.22–16.81) | reached more | 3.61 (1.93–7.74) | reached more | 1.81 |
| Most SPD votes: top fifth against bottom | 1.56% / 0.99% | 1.57 (1.00–2.55) | unresolved | 1.77 (1.10–2.79) | unresolved | 1.82 |
<!-- end contrasts -->

## Turnout and the Greens together

Added after the first run: turnout and the Greens' share go together across areas (rank correlation 0.60) and both stood out, so one model holds both.

<!-- table together -->
| Adjusted ratio | Alone (95%) | Together (95%) | Reading |
| --- | --- | --- | --- |
| Lowest turnout fifth against highest | 0.40 (0.21–0.67) | 0.60 (0.29–1.09) | unresolved |
| Most Greens votes: top fifth against bottom | 3.61 (1.93–7.74) | 2.34 (1.13–5.27) | unresolved |
| Low status against medium or high |  | 1.98 (1.14–3.06) | unresolved |
<!-- end together -->

## Reach by fifth

<!-- table fifths -->
| Fifth of planning areas (1 = lowest) | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Turnout | 1.06% | 0.99% | 1.17% | 1.22% | 1.58% |
| Die Linke share | 0.69% | 0.61% | 0.91% | 1.54% | 2.83% |
| CDU share | 2.61% | 1.33% | 1.13% | 0.84% | 0.70% |
| AfD share | 3.10% | 2.02% | 0.81% | 0.41% | 0.36% |
| Greens share | 0.37% | 0.37% | 1.00% | 1.46% | 3.19% |
| SPD share | 0.99% | 1.32% | 1.17% | 1.34% | 1.56% |
<!-- end fifths -->

## How the groups line up

Rank correlations across the 530 planning areas. Lower social status is the MSS 2025 status index (1 high to 4 very low).

<!-- table correlations -->
| Across planning areas | Population density | Lower social status | Turnout |
| --- | --- | --- | --- |
| Turnout | -0.20 | -0.72 |  |
| Die Linke share | +0.61 | +0.35 | -0.20 |
| CDU share | -0.58 | -0.43 | +0.30 |
| AfD share | -0.41 | +0.14 | -0.43 |
| Greens share | +0.35 | -0.28 | +0.60 |
| SPD share | -0.18 | -0.10 | +0.10 |
<!-- end correlations -->

## Checks

<!-- table checks -->
| Contrast | Regular care (3+ log days) | Reading | 2025 only | Reading |
| --- | --- | --- | --- | --- |
| Lowest turnout fifth against highest | 0.41 (0.22–0.67) | reached less | 0.65 (0.27–1.20) | unresolved |
| Most Die Linke votes: top fifth against bottom | 2.47 (1.62–3.90) | reached more | 1.72 (1.07–2.87) | unresolved |
| Most CDU votes: top fifth against bottom | 0.41 (0.27–0.61) | reached less | 0.60 (0.36–0.95) | unresolved |
| Most AfD votes: top fifth against bottom | 0.13 (0.05–0.25) | reached less | 0.21 (0.08–0.40) | reached less |
| Most Greens votes: top fifth against bottom | 8.52 (4.65–19.10) | reached more | 4.54 (2.24–14.36) | reached more |
| Most SPD votes: top fifth against bottom | 2.20 (1.40–3.62) | reached more | 2.54 (1.43–4.90) | reached more |
<!-- end checks -->

## Limits

- **Places, not people.** An area's turnout and votes are those of its eligible voters, and the platform's users are not known. A gap between areas cannot be read as a gap between voters, or between parties' supporters.
- **Timing.** The election came after the 2020–2025 seasons. Areas' voting patterns change slowly, but 2026 shares are not those of the seasons themselves.
- **Who votes.** Only German citizens vote in a state election. Where many residents are not citizens, turnout and votes describe a smaller part of the population (`eligible_per_resident` in the [crosswalk](../turnout_crosswalk/report.md)).
- **What the Greens' share stands for.** It may mark an inner-city milieu, renters or younger residents, which density fifths, the status index and district do not capture. The data cannot separate these.
- **One group at a time.** Apart from the model with turnout and the Greens together, each new group enters the model alone, and the parties' shares are not independent of each other.
