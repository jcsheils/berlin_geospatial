# What would scaling up, retargeting and funding achieve? 14 December 2026

**Question.** How far would more volunteers, a different choice of trees or paid watering go towards what young street trees need?

**Answer.**

1. **More volunteers alone are not enough.** If 100,000 people each gave 1,000 L a season, young street trees would get 28–52% of their need, because only 36% of logged litres go to them. If all of it went to young trees, it would cover 77–142%.
2. **People are the limit, not water.** Even 2,000 L each would add under 0.1% to public supply. If all of it came from street pumps, each working pump would run about 5 hours on the busiest day.
3. **Redirecting today's water helps few trees.** Moving every litre now logged on street trees older than 20 would fully supply 74–137 younger trees in an average season.
4. **Avoided replacements alone do not pay for contractors.** Even if watering prevented every removal of a young tree, that would be worth €45 per tree and year. Contractors cost €70–156. Only at the higher loss rates published elsewhere, and only if every loss were prevented, would the two come close.

This is arithmetic from recorded results. It is not a forecast, and it does not say that anyone would take part.

**Files.** Numbers: [`scenarios.json`](scenarios.json). Definitions: [`analysis/rq4_scenarios.py`](../../analysis/rq4_scenarios.py).

## Scale-up: 100,000 participants

<!-- table scale -->
| Litres per person and season | Million litres | Young trees' need covered, today's pattern | If all went to young trees | Share of public supply | Hours per working pump, busiest day |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100 | 10 | 3–5% | 8–14% | 0.005% | 0.2 |
| 500 | 50 | 14–26% | 38–71% | 0.023% | 1.2 |
| 1,000 | 100 | 28–52% | 77–142% | 0.046% | 2.4 |
| 2,000 | 200 | 56–103% | 153–285% | 0.093% | 4.8 |
<!-- end scale -->

- **Need.** 1,400–2,600 L per young tree and season, for 50,180 street trees up to age 15.
- **What it asks of people.** 1,000 L is 100 cans of 10 L, about four a week. Covering all young trees would take 3.5–5 cans per person every week from April to September.
- **How far from today.** The best season so far, 2022, had 0.77 million logged litres. The smallest row in the table is 13 times that.
- **Busiest day.** 10.1 times the average day of its season, the highest ratio in 2020–2025. With many more people it would probably be lower.
- **Pumps.** 1,536 work, at 1.5 m³ an hour on average ([Drucksache 19/26121](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-26121.pdf)). Watering all 13,913 young trees within 200 m of a working pump would take 25–36 minutes of pumping a week at each. This is an average; some pumps serve many more trees. The other 70% of young trees have no working pump within 200 m.

## Retargeting: from older to younger trees

55% of the litres logged on street trees go to trees older than 20. The table moves part of them to trees aged 11–20, the gap after municipal watering ends.

<!-- table retarget -->
| Season and share moved | Litres moved | Trees fully supplied | Or trees given 500 L | Share of trees aged 11–20 | Fewer removals a year |
| --- | ---: | ---: | ---: | ---: | ---: |
| Average season, 25% | 47,867 | 18–34 | 96 | 0.3% | 0.6 (−0.6 to 1.6) |
| Average season, 50% | 95,733 | 37–68 | 191 | 0.5% | 1.3 (−1.2 to 3.2) |
| Average season, 100% | 191,466 | 74–137 | 383 | 1.1% | 2.6 (−2.5 to 6.4) |
| Best season, 25% | 103,576 | 40–74 | 207 | 0.6% | 1.4 (−1.3 to 3.5) |
| Best season, 50% | 207,151 | 80–148 | 414 | 1.1% | 2.8 (−2.7 to 6.9) |
| Best season, 100% | 414,302 | 159–296 | 829 | 2.3% | 5.6 (−5.3 to 13.8) |
<!-- end retarget -->

- **Fewer removals** applies the survival result for trees given 500 L or more in a season: 0.67 points fewer removals (95% 1.67 fewer to 0.64 more). It is inconclusive, so the last column includes a loss.
- **Not free.** Older trees also suffer in drought, and volunteers may prefer trees near home. Moving their care has a cost this table does not show.

## Break-even

<!-- table break even -->
| Per supported tree and year | Euros |
| --- | ---: |
| Avoided replacement, survival estimate | 6 |
| Avoided replacement, upper end of its interval | 26 |
| If watering prevented every removal | 45 |
| The same at loss rates published elsewhere (3.5–5.1% a year) | 105–153 |
| **Cost of watering by a contractor** | **70–156** |
<!-- end break even -->

- **Why it cannot pay back on its own.** Contractor watering would have to prevent 2.3–5.2 removals per 100 trees a year. Only 1.5 per 100 are removed at all.
- **Today's reach.** On average 768 young street trees are logged in a season. At the survival estimate, that is worth about €4,800 a year in avoided replacements, at most €19,800.
- **What is left out.** Shade, cooling, growth and losses in later years. These, not replacements, would have to carry the case for paying. Replacement is counted at €3,000.

How many young trees a programme would have to support to earn back its yearly cost through avoided replacements:

<!-- table cost -->
| Yearly cost beyond the value of the water | Avoided losses needed | Young trees to support, upper end | Young trees to support, estimate |
| --- | ---: | ---: | ---: |
| €50,000 | 17 | 1,938 | 7,937 |
| €100,000 | 33 | 3,876 | 15,873 |
| €200,000 | 67 | 7,752 | 31,746 |
<!-- end cost -->

The platform's real costs are not known here.

## Limits

- **Every scenario assumes its own success:** that people join, that they follow the advice, and that water reaches the roots.
- **The survival effect is unresolved,** and its range is carried through instead of one number.
- **Need is guidance,** 70–100 L a week for 20–26 weeks. A wet season needs less.
