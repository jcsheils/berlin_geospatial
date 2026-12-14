# RQ4 design: targeting support for volunteer watering

*Written 14 December 2026, before any tree or area was ranked; the comparison ran the same day ([result](../output/rq4_targeting/comparison.md)). Exploratory: the watering data had been inspected long before.*

## Question

> With a fixed budget for supporting volunteer watering, how does the choice of targeting rule change which young street trees and neighbourhoods Berlin reaches, and which choices hold up given what is still uncertain?

The comparison is needed because the three aims do not pick the same trees ([input counts](../output/rq4_targeting/report.md)). Only 5% of young trees in high-heat areas are also in low-status areas, and 71% of young trees have no working pump within 200 m.

It does not ask how to close the water gap with volunteers. All logged water would fully supply only 139–199 of about 50,000 young street trees.

## Budget

The budget is a number of trees supported for one season, because the costs and effects of most kinds of support are unknown.

- **Main budget:** 2,000 trees, about the number volunteers water in a median season (2,081).
- **Also run:** 500, 1,000 and 4,000 trees.
- **In euros:** contractor prices give a reference, €140,000–312,000 for 2,000 trees. Volunteer support should cost less, but the platform's costs still have to be requested from CityLAB.

## Rules compared

Every rule supports the same number of trees, drawn from the 48,825 street trees aged 5–19.

| Rule | Who comes first |
| --- | --- |
| Today's pattern | Trees in proportion to where volunteers log street-tree watering now, by planning area |
| Even spread | Every young street tree has the same chance |
| Need first | Trees in hotter areas and past their district's municipal-care age |
| Water nearby first | Trees within 200 m of a working pump, where volunteers can act |
| Water missing first | Trees with no working pump within 200 m, where volunteers cannot act without help |
| Equity first | Trees in areas of low or very low social status |
| Combined | Equal weight on need, water nearby and equity |

**Water access has two readings, so both are rules.** Support can go where volunteering is practical, or where its absence is the obstacle. The first is cheaper per tree; the second needs water brought to the tree.

**Ties.** Many trees share a score. Trees with the same score have the same chance of support, and results are expected values, so no random draw affects them.

## Definitions

| Input | Definition | If uncertain |
| --- | --- | --- |
| Heat | Thermal burden of the planning area (Environmental Justice Atlas 2023/24): low 0, medium 0.5, high 1 | Cut-off at high only |
| Past municipal care | 1 if older than the district's [stated limit](municipal_care_limits.md) (5 to 12 years) | Two districts state no limit: assume 10, then 12. Mitte at 10 instead of 5 |
| Need | Mean of heat and past municipal care | Each alone; drought sensitivity of the species as a third part ([grades](../analysis/drought_grades.py)). Sealed pits: no open data found |
| Water nearby | Working pump within 200 m, straight line | 100 m and 300 m; unknown status counted as working |
| Equity | Low or very low status in the social monitoring (MSS 2025) | The status score in place of the cut-off |

Drought itself cannot separate trees, because one weather station covers the city. Need therefore means heat, age and missing municipal care, not measured soil moisture.

## Details settled before the run

The rules above left these points open. They were fixed on 14 December 2026, before the comparison ran.

- **Today's pattern.** Street-tree logs of all six seasons (April–September 2020–2025) are totalled by planning area, for trees of every age. Young trees in an area share its total equally. No tree can be supported more than once; what an area cannot use goes to the others in proportion. Checks: the 2025 season alone, and trees watered instead of logs.
- **No stated care limit.** In the districts without one, trees count as not past municipal care. This keeps unknown apart from known need, but it puts those districts behind in need first, so the checks with 10 and 12 years matter. *Corrected on 14 December after the first run: the limits of four districts were wrong in the source table, and two districts state none instead of four. The comparison was run again.*
- **No heat or status class.** The 438 trees without one score zero on both and are left out of the heat and status shares.
- **Overlap.** The share of support that would go to the same trees if ties were broken alike. This is the highest overlap two rules can have. It is also given for planning areas.
- **Areas reached.** The expected number of planning areas with at least one supported tree, treating trees as drawn independently.
- **Top group.** Planning areas with at least 10 young street trees are ranked by the mean combined score of their trees; the top tenth form the top group. An area is *stable* if it is in that group in at least 80% of the 66 weight mixes, and *depends on the weights* if it is there in some mixes but fewer than 80%.
- **Minimum for low-status areas.** Where a rule gives them less than 9.1%, that share is reserved for them and filled by the same rule.
- **Setting a rule aside.** Being near a pump counts as good under one reading of water access and as bad under the other. A rule is set aside only if it is beaten under both.

## What is reported

One table, one row per rule:

1. **Need reached:** share of supported trees in high-heat areas, and share past municipal-care age.
2. **Water:** share within 200 m of a working pump.
3. **Equity:** share in low-status areas, against their 9.1% share of young street trees.
4. **Spread:** planning areas reached, and the largest district's share.
5. **Overlap:** share of supported trees that any two rules have in common.

There is no overall winner by construction. How much heat, access and equity should count is a value choice for the city. A rule is set aside only if another does at least as well on every measure and better on one.

## Does the answer hold?

- **Weights.** The combined rule is recomputed for every mix of the three weights in steps of 0.1. The report names the areas that stay in the top group under most mixes, and those that depend on the weights.
- **Cost of missing water.** Supporting a tree without a pump is priced at one, two and three times a tree with one. This shows when "water missing first" stops being affordable.
- **Minimum for low-status areas.** Every rule is also run with at least 9.1% of support reserved for low-status areas, to show what that guarantee costs on the other measures.
- **Unknown inputs.** The alternatives in the definitions table, one at a time.

## Where tree outcomes (RQ3) enter

RQ3 cannot decide between the rules, and the report will say so.

- **If care helps every tree equally,** each rule prevents the same number of losses for the same number of trees. The size of the effect then decides whether support is worth paying for, not where it should go.
- **If care helps high-need trees more,** need first gains an advantage. No result so far shows this, so it is presented as an assumption.
- **Worth paying for?** The survival estimate implies savings of about €6 per tree and year in avoided replacements, at most €26, with an interval that includes none. The report gives this break-even figure next to the contractor cost. Cooling and shade are left out and named as missing.

This makes the targeting question answerable now, whatever the survival analysis later shows.

## Safeguards

- **Logged care is not proof of need.** Few logs do not show that trees go without water, or that residents are unwilling.
- **No cut in municipal watering.** The rules place extra support. None reduces public care where volunteers are active.
- **No watering by tree age.** The comparison uses logs only as totals per planning area. The [RQ2 care-limit test](../output/rq2_care_limit/report.md) has since run, so young-tree logs can now be compared with today's pattern.

## What it cannot show

- Whether support makes more people water. The first test of a lever, [pump repairs and failures](../output/rq2_pump_changes/report.md), is inconclusive.
- Whether the trees chosen survive longer.
- A delivery plan: distances are straight lines, and heat and status are area averages.

## Steps

1. Input counts: done ([report](../output/rq4_targeting/report.md)).
2. Seven rules at the main budget: done.
3. Checks: done.
4. Report: done ([comparison](../output/rq4_targeting/comparison.md)), recorded in the [results register](results_register.md).
5. Care limits corrected and comparison rerun: done.
6. Drought sensitivity of species added as a check: done.
7. Scale-up, retargeting and break-even: done ([scenarios](../output/rq4_targeting/scenarios.md)).
8. Open: confirm the limits of Spandau, Marzahn-Hellersdorf and Mitte. Sealed pits would need district records.
