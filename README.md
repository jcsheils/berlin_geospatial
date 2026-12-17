# Spatiotemporal Modeling of Citizen Tree Watering for Equitable Climate Adaptation in Berlin

Joseph Carpenter Sheils · Saarland University · M.Sc. Data Science and Artificial Intelligence

This repository supports a thesis on Gieß den Kiez, Berlin's citizen tree-watering platform, as co-produced climate adaptation. It asks how Berlin should target support for volunteer watering, when volunteers respond to drought but supply little of the water young street trees need, and the benefit for trees is uncertain.

## Start here

| Topic | Documents |
| --- | --- |
| Research design | [Analysis plan](docs/analysis_plan.md) (start here) · [proposal](docs/proposal/README.md) · [RQ4 targeting design](docs/rq4_targeting_design.md) · [November revision](docs/revised_research_design_2026_11.md) (background) |
| Results | [Results register](docs/results_register.md) (every run) · [RQ1 drought response](output/rq1_hierarchical/report.md) and [long droughts](output/rq1_long_drought/report.md) · [RQ2 reach](output/rq2_reach/report.md), [care-limit test](output/rq2_care_limit/report.md), [pump changes](output/rq2_pump_changes/report.md), [appeals](output/rq2_appeals/report.md), [turnout by planning area](output/turnout_crosswalk/report.md) and [turnout and votes](output/rq2_votes/report.md) · [RQ3 crown health](output/rq3_crown_health/report.md), [survival near pumps](output/rq3_levers/report.md) and [what they rule out](output/rq3_bounds/report.md) · [RQ4 targeting](output/rq4_targeting/comparison.md) and [scenarios](output/rq4_targeting/scenarios.md) · [benchmarks](docs/policy_feedback_2026_11.md) |
| Earlier results | [RQ1 daily pilot](output/rq1_daily/report.md) · [monthly weather report](output/watering_response/report.html) · [map atlas](examination/atlas/README.md) |
| Methods and literature | [RQ1 daily protocol](docs/rq1_daily_exploratory_protocol.md) · [temporal protocol](docs/temporal_analysis_protocol.md) · [monthly response protocol](docs/watering_response_exploratory_protocol.md) · [related literature](docs/related_literature.md) |
| Data | [Data guide](data/README.md) · [dictionary](examination/data_dictionary.md) · [checksummed inventory](examination/data_inventory.csv) |
| Reproduction | [Reproduction guide](examination/reproducibility.md) · [validation record](examination/validation.md) |
| Interactive maps | [Earth Engine atlas](earth_engine/README.md) · [LOR web map](output/spatial/maps/lor_watering_interactive.html) |
| Seminar | [Outline for 12 January 2027](docs/seminar_outline_2027_01.md) · [October 2026 package](examination/README.md) (earlier proposal, slides, brief and atlas) |

GitHub shows HTML files as source code, so download them to view the reports. The LOR web map also loads tiles from the internet.

## Research questions

The [analysis plan](docs/analysis_plan.md) governs current work.

- **RQ1, response:** how logged watering responds to heat, rain and drought, and how much of young street trees' need it covers. Done.
- **RQ2, reach:** whether logged care reaches the trees and neighbourhoods with the greatest need, the least water access and the lowest social status. Done with the data available.
- **RQ3, tree outcomes:** what the data can say about crown health and survival of watered young street trees. Done with the data available.
- **RQ4, targeting:** how the rule for targeting a fixed support budget changes who is reached, and which choices hold up under uncertainty. Done with the data available.

A pump analysis with official repair dates runs only if its data arrive. A four-year survival test is future work: the thesis does not count on CityLAB's earlier tree tables. The October seminar package keeps its own earlier numbering.

## Current results

- **Volunteers respond to heat and drought.** A 30 °C day brings 1.6 times as many logs as a 25 °C day, and a 35 °C day 2.6 times ([report](output/rq1_hierarchical/report.md)). Effort builds as a drought goes on, with no sign of fading ([long droughts](output/rq1_long_drought/report.md)).
- **The logged water is small.** It averages 1,986 L a day, 0.28–0.40% of what young street trees need.
- **Reach depends on water access.** In a season, 3.0% of young street trees with a working pump within 200 m are watered, against 0.6% without. In the same planning area, trees without a pump are reached 0.44 times as often ([report](output/rq2_reach/report.md)).
- **Whether repairing a pump brings more watering is unresolved.** Around 256 changes dated in OpenStreetMap, trees were watered 1.22 times as often with a working pump (95% 0.79–1.86) ([report](output/rq2_pump_changes/report.md)).
- **No sign that district appeals raise logging.** In the week after one of 15 district appeals to water street trees, the district's logs rose no more than the rest of the city's on the same days: 1.00 times (95% 0.73–1.28) ([report](output/rq2_appeals/report.md)).
- **No sign that volunteers step in when municipal watering ends,** though a small gain is not ruled out. 1.8% of trees are watered in the last year of municipal care and 1.8% in the first year after it ([test](output/rq2_care_limit/report.md)).
- **The effect on trees is unresolved.** Crown health ([report](output/rq3_crown_health/report.md)) and one-year survival ([note](docs/rq3_one_year_survival_deviation.md)) are both inconclusive. Neither shows a benefit or rules out one that matters ([what they rule out](output/rq3_bounds/report.md)).
- **No targeting rule serves every aim.** With support for 2,000 trees, putting need first sends 5% of it to low-status areas, and putting equity first sends 12% to high-heat areas. Only 6 of 506 planning areas rank high whatever the weights ([comparison](output/rq4_targeting/comparison.md)).
- **More volunteers alone are not enough.** 100,000 people giving 1,000 L a season each would cover 28–52% of young street trees' need, unless more of the water went to young trees ([scenarios](output/rq4_targeting/scenarios.md)).

These are associations in logged data, not causal effects, and logs are not all watering. The data cover May 2020 to December 2025: 57,786 linked events, 11,127 distinct trees and 2,249,502 litres across 542 planning areas.

## Quick start

You need Python 3.12. The tree inventory ships as a compressed snapshot, so you need no extra downloads.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-spatial.txt
python tools/restore_tree_inventory.py
PYTHONPATH=src python -m berlin_heat status
PYTHONPATH=src python -m berlin_heat validate
PYTHONPATH=src python -m unittest discover -s tests -v
python tools/verify_examination.py
```

To rebuild the RQ1 pilot:

```bash
MPLCONFIGDIR=/tmp/berlin-rq1-mpl PYTHONPATH=src python pipelines/08_build_rq1_daily.py
```

The [reproduction guide](examination/reproducibility.md) gives the full build order. Each data source keeps its own licence. The supplied monthly LST file and the legacy district aggregates have unresolved provenance, so read the [data guide](data/README.md) before reusing them.

## Layout

| Folder | Contents |
| --- | --- |
| `docs/` | Analysis plan, proposal, RQ4 design, municipal care limits, results register, benchmarks memo, protocols, literature |
| `src/berlin_heat/` | Package: data contracts, panel builders, RQ1 pilot, pump status panel, CLI |
| `pipelines/` | Numbered build scripts (03–09) for the shared panels, RQ1 and the RQ2 pump panel |
| `analysis/` | Notebook, report and benchmark builders |
| `data/` | Frozen source snapshots and processed panels |
| `output/` | Executed notebooks, figures, tables, maps and reports |
| `earth_engine/` | Earth Engine atlas script, its UI source and builder |
| `examination/` | October 2026 seminar package, data inventory, dictionary and validation record |
| `config/`, `tests/`, `tools/` | Dataset contracts, tests, inventory restore and package verification |
