# Dated appeals to water street trees, 2020–2025

Input for the optional RQ2 appeals test ([`analysis/rq2_appeals.py`](../../../analysis/rq2_appeals.py)). The file lists press releases of the Senate and the twelve district offices that might ask residents to water trees during the watering seasons (April to September) of 2020–2025. Each release is coded as an appeal or not. Compiled by hand on 17 December 2026 from the [press portal of the Land Berlin](https://www.berlin.de/presse/pressemitteilungen/index/search). Only the headline, date, issuer and link of each release are stored, with a one-line note of our own.

| File | Content |
| --- | --- |
| `press_releases_2020_2025.csv` | 40 screened press releases: date, issuer, scope (`district` or `citywide`), district, category, what the category was coded from (`title` or `text`), headline, link and note |

## How the list was built

**Search.** Three searches in the portal's full-text search, all with the option that requires every word and the dates 1 April 2020 to 30 September 2025:
- `gießen Straßenbäume`: 154 results;
- `gießen Bäume`: 1,052 results;
- `Bewässerung Straßenbäume`: 179 results.

The portal's date filter only partly limits results, so out-of-season releases were dropped by date.

**Screening.** A result was kept if it fell between April and September and its headline matched one of the stems gieß, Wasser, Eimer, Trocken, Dürre, Bewässer, Hitze, Niederschl, Durst, Gießkanne or Pate. That kept 40 releases. The third search added only two new ones, both unrelated, so the list looks saturated.

**Coding.** Each kept release falls into one category:
- **`appeal_explicit`**: asks residents directly to water street or park trees, for example "Jeder Eimer hilft!" or a request to water young trees in their 4th to 12th year.
- **`appeal_soft`**: invites or supports residents' watering without a direct request. Examples are lending watering bags, endorsing a watering-bag campaign, starting tree sponsorships, or thanking residents and welcoming more watering.
- **`event`**: a single local watering event.
- **`not_appeal`**: anything else, such as fountains, irrigation installations, heat protection for people, or advice to owners of private garden trees.

Where the headline was clear, the code rests on it (`coded_from = title`). For the other 14, the opening paragraphs were read (`text`). The yearly "Rettet unsere Bäume" releases of 2023 and 2024 repeat the headline of the 2022 release and were coded from that text.

## Result

| Category | Releases |
| --- | ---: |
| Explicit appeal | 16 (15 district, 1 Senate) |
| Soft appeal | 6 (all district) |
| Single event | 2 |
| Not an appeal | 16 |

Five district appeals (20–27 April 2020) came before the platform's first log on 18 May 2020 and cannot be tested. The Senate release of 18 June 2025 is the only citywide appeal found.

## Limits

- **Press releases only.** Appeals by social media, newsletters, the platform itself, newspapers or radio are not in the list. A district that appealed in those ways counts as not appealing on those days.
- **Release date.** The release date stands for the day residents heard of the appeal. Media coverage may come a day or more later.
- **Search coverage.** The portal search may miss releases that use other words, and its result counts change as the archive grows.
- **One coder.** The coding has no second coder. The category and its basis are stored for every release, so others can recode it.
