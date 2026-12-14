# Until when districts water young street trees

*14 December 2026. Source of the limits in [`analysis/care_limits.py`](../analysis/care_limits.py), used in RQ2 and RQ4.*

Each district decides how long it waters young street trees. The statements below come from district answers to parliamentary questions. "To year 10" means that a tree is watered up to its tenth year at the site.

| District | Limit used | What the district stated | Source |
| --- | ---: | --- | --- |
| Mitte | 5 | Years 1–5 (2019, 2020). No age given in 2023 | 18/20179, 18/23637, 19/16001 |
| Charlottenburg-Wilmersdorf | 6 | First six years, later only case by case (2023); at least three to five years (2020) | 19/16001, 18/23637 |
| Steglitz-Zehlendorf | 8 | To year 8 at most (2022); year 15 only at poorly supplied sites (2023) | 19/11368, 19/16001 |
| Neukölln | 10 | To year 10 (2022, 2023) | 19/11368, 19/13095, 19/16001 |
| Treptow-Köpenick | 10 | To year 10 (2019, 2022, 2023); before 2019 to year 8 | 18/20179, 19/13095, 19/16001 |
| Lichtenberg | 10 | To year 10 (2023) | 19/16001 |
| Reinickendorf | 10 | To year 10, longer in special cases (2023) | 19/16001 |
| Pankow | 11 | To age 11 (2023); to year 12 (2022) | 19/16001, 19/11368 |
| Friedrichshain-Kreuzberg | 12 | To age 12 (2023) | 19/16001 |
| Tempelhof-Schöneberg | 12 | Years 5–12 after establishment care (2023); to year 10 (2022) | 19/16001, 19/11368 |
| Spandau | not stated | Waters as far as resources allow (2022); no answer on age | 19/11368 |
| Marzahn-Hellersdorf | not stated | Regularly, until trees mature (2023) | 19/16001 |

Limits that differed in earlier seasons are used for those seasons in RQ2: Charlottenburg-Wilmersdorf 5, Pankow 12 and Tempelhof-Schöneberg 10, each up to 2022. Treptow-Köpenick's change came before the first season studied.

## Check against the number of trees watered

Some districts also state how many young trees they water. The last column counts their street trees up to the limit in the 2026 inventory.

| District and year | Trees the district says it waters | Street trees up to the limit |
| --- | ---: | ---: |
| Mitte, 2023 | about 2,000 | 2,096 |
| Treptow-Köpenick, 2022 | 4,552 | 4,415 |
| Tempelhof-Schöneberg, 2023 | about 4,100 | 4,439 |
| Lichtenberg, 2023 | about 4,000 | 3,286 |
| Steglitz-Zehlendorf, 2022 | 1,916 | 2,729 |
| Spandau, 2022 | about 2,000 | no limit stated; 1,986 trees are 11 or younger |

- **Mitte's limit of 5 is old but fits.** The count for 2023 matches it. At 10 years the number would be 3,750.
- **Lichtenberg and Steglitz-Zehlendorf fit less well.** Their lists may include park trees or leave out sites that need no water.
- **Spandau probably waters to about 11 years.** This is an inference from one number, so it is not used.

## Correction

The table used until 14 December 2026 was wrong for four districts. It gave Pankow 10 years, applied Steglitz-Zehlendorf's 15 years to every tree, and listed Mitte and Charlottenburg-Wilmersdorf as not stated. This affected:

- **RQ4:** the first targeting comparison (commit f886c95). It was run again the same day with the limits above; the [report](../output/rq4_targeting/comparison.md) lists what changed.
- **RQ2:** the feasibility counts for the care-limit test in the [November design](revised_research_design_2026_11.md) and the [benchmarks](policy_feedback_2026_11.md). The [test](../output/rq2_care_limit/report.md) uses the corrected districts.

No result of RQ1 or RQ3 depends on these limits.

## Still open

Spandau and Marzahn-Hellersdorf should confirm an age. Mitte should confirm that year 5 still applies. District watering lists would show which trees are watered in practice.

## Sources

Abgeordnetenhaus Berlin, written questions: [18/20179](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/18/SchrAnfr/s18-20179.pdf) (20 July 2019), [18/23637](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/18/SchrAnfr/s18-23637.pdf) (15 June 2020), [19/11368](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-11368.pdf) (4 April 2022), [19/13095](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-13095.pdf) (18 September 2022), [19/16001](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-16001.pdf) (14 July 2023).
