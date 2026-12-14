"""Write the tables of the pump-change, lever-survival and scenario reports from their recorded results.

Computes nothing new. The text around the tables is written by hand and kept as it is:

    PYTHONPATH=src:. python -m analysis.levers_report
"""
from __future__ import annotations

import json
from pathlib import Path

from analysis.rq2_report import rows, signed, span

ROOT = Path(__file__).resolve().parents[1]
PUMPS, LEVERS, SCENARIOS = (ROOT / p for p in ("output/rq2_pump_changes", "output/rq3_levers", "output/rq4_targeting"))


def ratio_row(label: str, r: dict) -> list[str]:
    return [label, str(r["changes"]), str(r["changes_with_any_log"]), f"{r['ratio_with_against_without_pump']:.2f} ({span(r['ci95'])})"]


def change_table(r: dict) -> str:
    labels = {"all": "**All changes**", "repairs": "Repairs only", "failures": "Failures only", "trees_watered_instead_of_waterings": "Trees watered, not waterings"}
    return rows(["Watering with a working pump against without", "Changes", "With any log", "Ratio (95% interval)"],
                [ratio_row(f"{label}, {when}", r[part][key]) for part, when in (("short_run", "8 weeks"), ("next_season", "next season")) for key, label in labels.items()])


def change_checks_table(r: dict) -> str:
    labels = {"another_working_pump_stays": "Trees that keep another working pump", "same_pumps_8_weeks_too_early": "Same pumps, false date 8 weeks early",
              "within_100_m": "Trees within 100 m", "backed_by_same_day_check": "Changes backed by a check on the day",
              "comparison_in_same_district": "Comparison trees in the same district"}
    body = [ratio_row(f"{labels[k]}, {when}", v) for part, when in (("checks_short_run", "8 weeks"), ("checks_next_season", "next season")) for k, v in r[part].items()]
    return rows(["Check", "Changes", "With any log", "Ratio (95% interval)"], body)


def weeks_table(r: dict) -> str:
    return rows(["Weeks from the change", "Ratio to the 4 weeks before it (95% interval)"],
                [[f"{a} to {b}".replace("-", "−"), f"{s['ratio_with_against_without_pump']:.2f} ({span(s['ci95'])})"]
                 for s in r["profile_four_week_steps"] for a, b in [s["weeks_from_change"]]])


def survival_table(r: dict) -> str:
    labels = {"main_ages_0_15": "**Working pump within 200 m against none, ages 0–15**", "matched_on_genus_too": "The same, also matched on genus group",
              "past_municipal_watering": "The same, only trees past municipal watering", "older_trees_16_40": "The same, ages 16–40",
              "only_broken_against_working": "Only a broken pump against a working one, ages 0–15"}
    return rows(["Comparison within planning area and planting year", "Trees", "Removed", "Comparison trees removed", "Difference in points (95%)", "Smallest detectable"],
                [[label, f"{x['treated']:,}", f"{x['risk_treated_pct']:.2f}%", f"{x['risk_matched_control_pct']:.2f}%",
                  f"{signed(x['risk_difference_pp'])} ({span(x['ci95_pp_cluster_bootstrap'])})", f"{x['mde_pp_design_effect_1_and_2'][0]:.1f}–{x['mde_pp_design_effect_1_and_2'][1]:.1f}"]
                 for k, label in labels.items() for x in [r["pumps"][k]]])


def limit_table(r: dict) -> str:
    labels = {"main_9_10_to_11_12": "**Ages 9–10 to 11–12**", "november_bands_8_10_to_11_13": "Ages 8–10 to 11–13", "two_years_earlier_7_8_to_9_10": "Two years earlier: ages 7–8 to 9–10"}
    change = lambda g: f"{g['younger']:.2f}% → {g['older']:.2f}%"
    return rows(["Ages compared", "Watering stops at 10", "Goes on to 12", "Difference in points (95%)", "Smallest detectable"],
                [[label, change(x["stop_at_10"]), change(x["go_on_to_12"]), f"{signed(x['estimate'])} ({span(x['ci95'])})", f"{d['1']:.1f}–{d['2']:.1f}"]
                 for k, label in labels.items() for x, d in [(r["care_limit"][k], r["design"]["care_limit"][k]["mde_pp_by_design_effect"])]])


def both(values: list, digits: int = 0) -> str:
    return "–".join(f"{v:,.{digits}f}" for v in values)


def scale_table(r: dict) -> str:
    return rows(["Litres per person and season", "Million litres", "Young trees' need covered, today's pattern", "If all went to young trees", "Share of public supply", "Hours per working pump, busiest day"],
                [[f"{int(k):,}", f"{v['million_l']:,.0f}", f"{both(v['pct_of_young_need_at_todays_pattern'])}%", f"{both(v['pct_of_young_need_if_all_went_there'])}%",
                  f"{v['pct_of_public_supply']:.3f}%", f"{v['pump_hours_on_the_busiest_day']:.1f}"] for k, v in r["scale_up"]["by_litres_each"].items()])


def retarget_table(r: dict) -> str:
    def removals(v: dict) -> str:
        return f"{v['estimate']:.1f} ({v['worst_case']:.1f} to {v['best_case']:.1f})".replace("-", "−")
    return rows(["Season and share moved", "Litres moved", "Trees fully supplied", "Or trees given 500 L", "Share of trees aged 11–20", "Fewer removals a year"],
                [[k[0].upper() + k[1:], f"{v['litres_moved']:,}", both(v["trees_fully_supplied"]), f"{v['trees_with_500_l']:,}", f"{v['pct_of_trees_aged_11_20']:.1f}%",
                  removals(v["fewer_removals_a_year"])] for k, v in r["retargeting"]["rows"].items()])


def break_even_table(r: dict) -> str:
    b = r["break_even"]
    w = b["worth_per_tree_and_year_eur"]
    return rows(["Per supported tree and year", "Euros"], [
        ["Avoided replacement, survival estimate", f"{w['survival_estimate']:.0f}"], ["Avoided replacement, upper end of its interval", f"{w['upper_end_of_its_interval']:.0f}"],
        ["If watering prevented every removal", f"{w['if_watering_prevented_every_removal']:.0f}"],
        ["The same at loss rates published elsewhere (3.5–5.1% a year)", both(w["the_same_at_published_loss_rates"])],
        ["**Cost of watering by a contractor**", f"**{both(b['contractor_eur_per_tree_and_year'])}**"]])


def cost_table(r: dict) -> str:
    return rows(["Yearly cost beyond the value of the water", "Avoided losses needed", "Young trees to support, upper end", "Young trees to support, estimate"],
                [[f"€{int(k):,}", f"{v['avoided_losses_needed']:.0f}", f"{v['trees_to_support_at_upper_end']:,}", f"{v['trees_to_support_at_estimate']:,}"]
                 for k, v in r["break_even"]["by_yearly_cost"].items()])


REPORTS = {
    PUMPS / "report.md": (PUMPS / "result.json", {"changes": change_table, "checks": change_checks_table, "weeks": weeks_table}),
    LEVERS / "report.md": (LEVERS / "result.json", {"pumps": survival_table, "limit": limit_table}),
    SCENARIOS / "scenarios.md": (SCENARIOS / "scenarios.json", {"scale": scale_table, "retarget": retarget_table, "break even": break_even_table, "cost": cost_table}),
}


def update(text: str, result: dict, tables: dict) -> str:
    for name, build in tables.items():
        start, end = f"<!-- table {name} -->", f"<!-- end {name} -->"
        head, rest = text.split(start)
        text = f"{head}{start}\n{build(result)}\n{end}{rest.split(end)[1]}"
    return text


def main() -> None:
    for report, (record, tables) in REPORTS.items():
        report.write_text(update(report.read_text(), json.loads(record.read_text()), tables))


if __name__ == "__main__":
    main()
