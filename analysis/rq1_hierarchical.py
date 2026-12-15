"""RQ1 main models: hierarchical event and two-part volume models for street-tree watering logs.

Exploratory: the 2020-2025 seasons have all been inspected, and no plan was registered before
the fit. Every model specified here is reported.

Data
  Logs from the platform export (cleaned as for the tree-day table) on street trees found in
  the 2025 or 2026 inventory, April-September on the RQ1 pilot's 1,051 season days, summed by
  Bezirksregion (143) and day. Street-tree stock per Bezirksregion comes from the 2025
  inventory; it is current stock, not a historical risk set. Weather is DWD Berlin-Tempelhof.

Models (one row per Bezirksregion-day)
  events   negative binomial, offset log street-tree stock
  any      Bernoulli: any litres logged (part 1 of the volume model)
  litres   Gaussian on log litres, positive days only (part 2)
  Fixed: year, weekday, public holiday, natural spline of day of season (3 df), natural spline
  of Tmax (4 df), natural spline of the dry spell ending yesterday (2 df), rain today and
  yesterday. Random by Bezirksregion: intercept, Tmax slope and a season intercept for each
  year (participation context). Intervals are cluster sandwiches over 14-day blocks.

Derived
  Tmax, dry-spell and rain responses; citywide extra events and litres on a day 5 C warmer,
  in litres and as a share of young street trees' daily guidance need (smallest effect of
  interest: 1% of need); year-specific linear heat slopes with early/late contrast; held-out
  seasons (correlation of predicted and observed citywide daily events, weather against
  calendar-only model); Bezirksregionen with too few logs to identify a slope.

Lag windows (events model, as in the pilot's grid)
  rain7  the previous seven days' rain replaces yesterday's rain and the dry spell
  heat3  adds the mean Tmax of the three days before

Persistence
  The events model fitted separately to each tree's first log of the season and to its
  repeat logs, so heat responses of new and continued care can be compared.

    PYTHONPATH=src:. python analysis/rq1_hierarchical.py --inventory data/Berlin_trees.gpkg
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio
from scipy import stats

from analysis import glmm
from analysis import rq3_four_year_projection as four_year
from analysis import rq3_one_year_survival as one_year

ROOT = one_year.ROOT
OUT = ROOT / "output/rq1_hierarchical"
PANEL = ROOT / "data/processed/rq1/lor_day_recorded_watering_apr_sep_2020_2025.csv.gz"
WEATHER = ROOT / "output/rq1_daily/tables/daily_weather_features.csv"
CROSSWALK = ROOT / "data/processed/foundation/recorded_tree_lor_crosswalk_2020_2025.csv"
BENCHMARKS = ROOT / "output/feedback_benchmarks/benchmarks.json"
YEARS = list(range(2020, 2026))
REFERENCE_TMAX = 25.0
WARMER = 5.0
BLOCK_DAYS = 14
DRAWS = 500
SEED = 42
WEAK_EVENTS = 30
SESOI_SHARE_OF_NEED = 0.01
TMAX_GRID = [15.0, 20.0, 30.0, 35.0]
START = time.time()


def log(message: str) -> None:
    print(f"[{time.time() - START:6.0f}s] {message}", flush=True)


# ---------------------------------------------------------------- calendar

def easter(year: int) -> dt.date:
    """Gregorian Easter Sunday (anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def berlin_holidays(years) -> set[dt.date]:
    """Berlin public holidays, including the one-off 8 May holidays of 2020 and 2025."""
    out = set()
    for year in years:
        sunday = easter(year)
        out |= {dt.date(year, 1, 1), dt.date(year, 5, 1), dt.date(year, 10, 3), dt.date(year, 12, 25), dt.date(year, 12, 26),
                sunday - dt.timedelta(days=2), sunday + dt.timedelta(days=1), sunday + dt.timedelta(days=39),
                sunday + dt.timedelta(days=50)}
        if year >= 2019:
            out.add(dt.date(year, 3, 8))
        if year in (2020, 2025):
            out.add(dt.date(year, 5, 8))
    return out


# ---------------------------------------------------------------- data

def street_trees(inventory_2026: Path) -> tuple[pd.DataFrame, set]:
    """2025 street trees with Bezirksregion and age, and street-tree identifiers in 2025 or 2026."""
    trees = four_year.load_trees()
    later = pyogrio.read_dataframe(inventory_2026, layer="Berlin_trees", columns=["id", "pitid"], read_geometry=False)
    street_2026 = set(later.loc[later["id"].str.startswith("strassenbaeume."), "pitid"].dropna())
    return trees, set(trees["pitid"]) | street_2026


def street_logs(inventory_2026: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    trees, street_ids = street_trees(inventory_2026)
    logs = one_year.load_raw_logs()
    days = set(pd.to_datetime(pd.read_csv(PANEL, usecols=["date"])["date"].unique()).date)
    logs = logs[logs["date"].isin(days)].copy()
    crosswalk = pd.read_csv(CROSSWALK, dtype={"tree_id": str}).set_index("tree_id")["bzr_id"]
    region = logs["tree_id"].map(crosswalk).fillna(logs["tree_id"].map(trees.set_index("pitid")["bzr_id"]))
    logs["bzr_id"] = pd.to_numeric(region, errors="coerce")
    logs["street"] = logs["tree_id"].isin(street_ids)
    keep = logs["street"] & logs["bzr_id"].notna()
    audit = {
        "season_logs": int(len(logs)), "season_litres": float(logs["recorded_litres"].sum()),
        "street_logs_with_region": int(keep.sum()), "street_litres_with_region": float(logs.loc[keep, "recorded_litres"].sum()),
        "street_logs_without_region": int((logs["street"] & logs["bzr_id"].isna()).sum()),
        "other_or_unmatched_logs": int((~logs["street"]).sum()),
        "events_above_500_l": int((logs.loc[keep, "recorded_litres"] > 500).sum()),
    }
    return logs[keep], trees, audit


def first_of_season(logs: pd.DataFrame) -> pd.DataFrame:
    """Flag each tree's first log of the season; later logs, including same-day ones, are repeats."""
    logs = logs.sort_values("date", kind="stable")
    return logs.assign(first=~logs.duplicated(["tree_id", "year"]))


def region_days(logs: pd.DataFrame, trees: pd.DataFrame) -> pd.DataFrame:
    stock = trees.dropna(subset=["bzr_id"]).groupby("bzr_id").agg(
        stock=("pitid", "size"), young=("planting_year", lambda s: int(((one_year.COHORT_YEAR - s) <= 15).sum())))
    stock.index = stock.index.astype(int)
    dates = pd.to_datetime(pd.read_csv(PANEL, usecols=["date"])["date"].unique()).sort_values()
    grid = pd.MultiIndex.from_product([stock.index, dates.date], names=["bzr_id", "date"]).to_frame(index=False)
    logs = first_of_season(logs)
    daily = logs.groupby(["bzr_id", "date"]).agg(events=("recorded_litres", "size"), litres=("recorded_litres", "sum"),
                                                 events_first=("first", "sum")).reset_index()
    daily["events_repeat"] = daily["events"] - daily["events_first"]
    daily["bzr_id"] = daily["bzr_id"].astype(int)
    frame = grid.merge(daily, on=["bzr_id", "date"], how="left").fillna(
        {"events": 0, "litres": 0.0, "events_first": 0, "events_repeat": 0})
    frame = frame.join(stock, on="bzr_id")
    weather = pd.read_csv(WEATHER, parse_dates=["date"]).sort_values("date")
    if not (weather["date"].diff().dropna().dt.days == 1).all():
        raise ValueError("weather calendar has gaps; row lags would be wrong")
    weather["tmax_previous_3d"] = weather["air_temperature_max_c"].shift(1).rolling(3).mean()
    weather["date"] = weather["date"].dt.date
    frame = frame.merge(weather[["date", "air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days",
                                 "previous_7d_rain_mm", "tmax_previous_3d"]], on="date", how="left")
    stamp = pd.to_datetime(frame["date"])
    frame["year"] = stamp.dt.year
    frame["weekday"] = stamp.dt.weekday
    frame["doy"] = stamp.dt.dayofyear
    frame["holiday"] = frame["date"].isin(sorted(berlin_holidays(YEARS)))
    season_start = pd.to_datetime(frame["year"].astype(str) + "-04-01")
    frame["block"] = frame["year"] * 100 + ((stamp - season_start).dt.days // BLOCK_DAYS)
    return frame


# ---------------------------------------------------------------- design

class Spec:
    """Spline knots fixed on the full sample so every refit and counterfactual shares one basis."""

    def __init__(self, frame: pd.DataFrame):
        days = frame.drop_duplicates("date")
        self.tmax_knots = np.quantile(days["air_temperature_max_c"] / 5, [0.05, 0.275, 0.5, 0.725, 0.95])
        self.dry_knots = np.quantile(days["antecedent_dry_days"] / 7, [0.1, 0.5, 0.9])
        self.doy_knots = np.quantile(days["doy"] / 30, [0.05, 0.35, 0.65, 0.95])
        self.regions = {r: i for i, r in enumerate(sorted(frame["bzr_id"].unique()))}
        self.extra: list[str] = []  # frame columns added as fixed effects by variant fits

    def fixed(self, frame: pd.DataFrame, weather: bool = True, linear_heat_by_year: bool = False,
              shift: float = 0.0, stock_column: bool = False, lags: str = "main") -> tuple[np.ndarray, list[str]]:
        n = len(frame)
        cols, names = [np.ones(n)], ["intercept"]
        for year in YEARS[1:]:
            cols.append((frame["year"] == year).to_numpy(float)); names.append(f"year_{year}")
        for day in range(1, 7):
            cols.append((frame["weekday"] == day).to_numpy(float)); names.append(f"weekday_{day}")
        cols.append(frame["holiday"].to_numpy(float)); names.append("holiday")
        for column in self.extra:
            cols.append(frame[column].to_numpy(float)); names.append(column)
        doy = glmm.natural_spline(frame["doy"].to_numpy(float) / 30, self.doy_knots, center=self.doy_knots[1])
        cols += list(doy.T); names += [f"season_{j}" for j in range(doy.shape[1])]
        if stock_column:
            cols.append(np.log(frame["stock"].to_numpy(float))); names.append("log_stock")
        if weather:
            tmax = (frame["air_temperature_max_c"].to_numpy(float) + shift) / 5
            if linear_heat_by_year:
                heat = tmax - REFERENCE_TMAX / 5
                for year in YEARS:
                    cols.append(heat * (frame["year"] == year).to_numpy(float)); names.append(f"heat_{year}")
            else:
                spline = glmm.natural_spline(tmax, self.tmax_knots, center=REFERENCE_TMAX / 5)
                cols += list(spline.T); names += [f"tmax_{j}" for j in range(spline.shape[1])]
            if lags == "rain7":
                cols.append(frame["previous_7d_rain_mm"].to_numpy(float) / 10); names.append("rain_previous_7d_10mm")
            else:
                dry = glmm.natural_spline(frame["antecedent_dry_days"].to_numpy(float) / 7, self.dry_knots, center=0.0)
                cols += list(dry.T); names += [f"dry_{j}" for j in range(dry.shape[1])]
            cols.append(frame["rainfall_mm"].to_numpy(float) / 10); names.append("rain_today_10mm")
            if lags != "rain7":
                cols.append(frame["previous_day_rain_mm"].to_numpy(float) / 10); names.append("rain_yesterday_10mm")
            if lags == "heat3":
                cols.append((frame["tmax_previous_3d"].to_numpy(float) - REFERENCE_TMAX) / 5); names.append("tmax_previous_3d_5c")
        return np.column_stack(cols), names

    @staticmethod
    def random(frame: pd.DataFrame, slope: bool = True, shift: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
        cols, components = [np.ones(len(frame))], [0]
        if slope:
            cols.append((frame["air_temperature_max_c"].to_numpy(float) + shift - REFERENCE_TMAX) / 5); components.append(1)
        for year in YEARS:
            cols.append((frame["year"] == year).to_numpy(float)); components.append(2)
        return np.column_stack(cols), np.array(components)


def design(frame: pd.DataFrame, spec: Spec, outcome: str, weather: bool = True, linear_heat_by_year: bool = False,
           shift: float = 0.0, lags: str = "main") -> glmm.Design:
    count = outcome.startswith("events")
    X, names = spec.fixed(frame, weather, linear_heat_by_year, shift, stock_column=not count, lags=lags)
    Z, components = Spec.random(frame, slope=weather, shift=shift)
    if count:
        y, offset = frame[outcome].to_numpy(float), np.log(frame["stock"].to_numpy(float))
    elif outcome == "any":
        y, offset = (frame["litres"] > 0).to_numpy(float), None
    else:
        y, offset = np.log(np.maximum(frame["litres"].to_numpy(float), 1e-9)), None
    return glmm.Design(y=y, X=X, group=frame["bzr_id"].map(spec.regions).to_numpy(), Z=Z, components=components,
                       offset=offset, names=names, n_groups=len(spec.regions))


FAMILY = {"events": "negbin", "events_first": "negbin", "events_repeat": "negbin", "any": "bernoulli", "litres": "gaussian"}
LAG_COLUMNS = {"main": [], "rain7": ["previous_7d_rain_mm"], "heat3": ["tmax_previous_3d"]}


def fit_model(frame: pd.DataFrame, spec: Spec, outcome: str, **kwargs) -> tuple[glmm.Design, glmm.Fit]:
    rows = frame if outcome != "litres" else frame[frame["litres"] > 0]
    rows = rows.dropna(subset=LAG_COLUMNS[kwargs.get("lags", "main")])
    d = design(rows, spec, outcome, **kwargs)
    f = glmm.fit(d, FAMILY[outcome])
    f.cov_beta = glmm.sandwich(d, f, rows["block"].to_numpy())
    log(f"{outcome} {kwargs or ''}: rows={len(rows)}, converged={f.converged}, "
        f"variance rounds={f.iterations}, tau={np.round(f.tau, 4).tolist()}, scale={f.scale:.4g}")
    return d, f


# ---------------------------------------------------------------- derived quantities

def contrast(f: glmm.Fit, names: list[str], weights: np.ndarray) -> dict:
    index = [f.names.index(n) for n in names]
    value = float(weights @ f.beta[index])
    se = math.sqrt(float(weights @ f.cov_beta[np.ix_(index, index)] @ weights))
    return {"log": value, "se": se, "ratio": math.exp(value),
            "ci95": [math.exp(value - 1.959964 * se), math.exp(value + 1.959964 * se)]}


def spline_terms(f: glmm.Fit, prefix: str) -> list[str]:
    """Spline columns only (tmax_0, tmax_1, ...), not other terms that share the prefix."""
    return [n for n in f.names if n.startswith(prefix + "_") and n[len(prefix) + 1:].isdigit()]


def tmax_curve(spec: Spec, f: glmm.Fit) -> dict:
    names = spline_terms(f, "tmax")
    out = {}
    for t in TMAX_GRID:
        basis = glmm.natural_spline(np.array([t / 5]), spec.tmax_knots, center=REFERENCE_TMAX / 5)[0]
        out[f"{t:g}C_vs_25C"] = contrast(f, names, basis)
    return out


def dry_curve(spec: Spec, f: glmm.Fit) -> dict:
    names = spline_terms(f, "dry")
    out = {}
    for days in (7, 14, 21):
        basis = glmm.natural_spline(np.array([days / 7]), spec.dry_knots, center=0.0)[0]
        out[f"{days}_dry_days_vs_0"] = contrast(f, names, basis)
    return out


def predictions(frame: pd.DataFrame, spec: Spec, fits: dict, shift: float, draws: np.ndarray | None) -> dict:
    """Citywide mean daily events and expected litres (two-part), at observed or shifted Tmax."""
    out = {}
    for outcome in ("events", "any", "litres"):
        d = design(frame, spec, outcome, shift=shift)
        f = fits[outcome][1]
        random_part = d.offset + np.einsum("ij,ij->i", d.Z, f.gamma[d.group])
        betas = f.beta[None, :] if draws is None else draws[outcome]
        out[outcome] = (random_part[:, None] + d.X @ betas.T)
    days = frame["date"].nunique()
    events = np.exp(out["events"]).sum(axis=0) / days
    smear = fits["litres"][1].smear
    litres = (1 / (1 + np.exp(-out["any"])) * np.exp(out["litres"]) * smear).sum(axis=0) / days
    return {"events": events, "litres": litres}


def warmer_day(frame: pd.DataFrame, spec: Spec, fits: dict, need: list[float]) -> dict:
    """Extra citywide events and litres per day if every day were 5 C warmer.

    Model-based values are differences of fitted citywide means. Calibrated values apply the
    model's ratio (warm / base) to the observed mean daily level, so a fitted level that misses
    the observed one does not carry into the effect.
    """
    rng = np.random.default_rng(SEED)
    draws = {k: rng.multivariate_normal(fits[k][1].beta, fits[k][1].cov_beta, size=DRAWS) for k in fits}
    base_point = predictions(frame, spec, fits, 0.0, None)
    warm_point = predictions(frame, spec, fits, WARMER, None)
    diffs, ratios = {}, {}
    for chunk in range(0, DRAWS, 50):
        part = {k: v[chunk:chunk + 50] for k, v in draws.items()}
        base, warm = predictions(frame, spec, fits, 0.0, part), predictions(frame, spec, fits, WARMER, part)
        for key in ("events", "litres"):
            diffs.setdefault(key, []).append(warm[key] - base[key])
            ratios.setdefault(key, []).append(warm[key] / base[key])
    observed = {"events": float(frame.groupby("date")["events"].sum().mean()),
                "litres": float(frame.groupby("date")["litres"].sum().mean())}
    result = {"observed_mean_daily": observed}
    for key in ("events", "litres"):
        sims, ratio_sims = np.concatenate(diffs[key]), np.concatenate(ratios[key])
        point_ratio = float(warm_point[key][0] / base_point[key][0])
        result[f"extra_{key}_per_day"] = {
            "model_mean_daily": float(base_point[key][0]),
            "fitted_over_observed": float(base_point[key][0]) / observed[key],
            "ratio_warm_over_base": point_ratio,
            "ratio_ci95": [float(q) for q in np.quantile(ratio_sims, [0.025, 0.975])],
            "model_point": float(warm_point[key][0] - base_point[key][0]),
            "model_ci95": [float(q) for q in np.quantile(sims, [0.025, 0.975])],
            "calibrated_point": observed[key] * (point_ratio - 1),
            "calibrated_ci95": [observed[key] * (float(q) - 1) for q in np.quantile(ratio_sims, [0.025, 0.975])],
        }
    litres = result["extra_litres_per_day"]
    result["share_of_young_street_tree_need"] = {
        "need_l_per_day": need,
        "basis": "calibrated extra litres per day",
        "point": [litres["calibrated_point"] / n for n in need],
        "ci95": [[q / n for q in litres["calibrated_ci95"]] for n in need],
        "sesoi_share": SESOI_SHARE_OF_NEED,
        "sesoi_l_per_day": [SESOI_SHARE_OF_NEED * n for n in need],
        "upper_bound_below_sesoi": litres["calibrated_ci95"][1] < SESOI_SHARE_OF_NEED * min(need),
        "lower_bound_above_sesoi": litres["calibrated_ci95"][0] > SESOI_SHARE_OF_NEED * max(need),
    }
    return result


def annual_slopes(frame: pd.DataFrame, spec: Spec) -> dict:
    d, f = fit_model(frame, spec, "events", linear_heat_by_year=True)
    names = [f"heat_{y}" for y in YEARS]
    out = {str(y): contrast(f, [n], np.array([1.0])) for y, n in zip(YEARS, names)}
    index = [f.names.index(n) for n in names]
    b, V = f.beta[index], f.cov_beta[np.ix_(index, index)]
    L = np.column_stack([np.ones(5), -np.eye(5)])  # 2020 against each later year
    diff = L @ b
    wald = float(diff @ np.linalg.solve(L @ V @ L.T, diff))
    early_late = np.array([1, 1, 1, -1, -1, -1]) / 3
    return {"rate_ratio_per_5C_by_year": out,
            "equal_slopes_wald_chi2_5df": wald, "equal_slopes_p": float(stats.chi2.sf(wald, 5)),
            "early_2020_2022_minus_late_2023_2025_log": float(early_late @ b),
            "early_minus_late_se": math.sqrt(float(early_late @ V @ early_late))}


def held_out_prediction(frame: pd.DataFrame, spec: Spec, tau: np.ndarray, year: int, weather: bool) -> pd.Series:
    """Log of predicted citywide events on each day of `year`, from a fit to the other five seasons."""
    train, test = frame[frame["year"] != year], frame[frame["year"] == year]
    # The held-out year's dummy is empty in training; without 2020, 2021 becomes the baseline.
    drop = {f"year_{year}", "year_2021" if year == 2020 else None}
    d = design(train, spec, "events", weather=weather)
    keep = np.array([n not in drop for n in d.names])
    d.X, d.names = d.X[:, keep], [n for n, k in zip(d.names, keep) if k]
    f = glmm.fit(d, "negbin", tau=tau, update_tau=False)
    dt_ = design(test, spec, "events", weather=weather)
    region_effect = np.einsum("ij,ij->i", dt_.Z[:, :-len(YEARS)], f.gamma[dt_.group][:, :-len(YEARS)])
    eta = dt_.offset + dt_.X[:, keep] @ f.beta + region_effect
    return np.log(pd.Series(np.exp(eta)).groupby(test["date"].to_numpy()).sum())


def held_out(frame: pd.DataFrame, spec: Spec, tau: dict) -> dict:
    """Train on five seasons, predict citywide daily events in the sixth; correlations are level-free."""
    out = {}
    for year in YEARS:
        observed = np.log1p(frame[frame["year"] == year].groupby("date")["events"].sum().to_numpy())
        row = {}
        for label, weather in (("weather", True), ("calendar_only", False)):
            predicted = held_out_prediction(frame, spec, tau[label], year, weather).to_numpy()
            row[label] = {"pearson_log": float(np.corrcoef(predicted, observed)[0, 1]),
                          "spearman": float(stats.spearmanr(predicted, observed).statistic)}
        out[str(year)] = row
        log(f"held-out {year}: weather r={row['weather']['pearson_log']:.3f}, calendar-only r={row['calendar_only']['pearson_log']:.3f}")
    return out


def lag_windows(frame: pd.DataFrame, spec: Spec) -> dict:
    """Pilot lag windows in the events model: 7-day rain in place of yesterday's rain and dry spell; 3-day heat added."""
    out = {}
    for lags, terms in (("rain7", ["rain_previous_7d_10mm", "rain_today_10mm"]), ("heat3", ["tmax_previous_3d_5c"])):
        d, f = fit_model(frame, spec, "events", lags=lags)
        out[lags] = {"rows": int(len(d.y)), "converged": f.converged,
                     "terms": {n: contrast(f, [n], np.array([1.0])) for n in terms},
                     "tmax_rate_ratio": tmax_curve(spec, f)}
    return out


def persistence(frame: pd.DataFrame, spec: Spec) -> dict:
    """Heat response of each tree's first log of the season against its repeat logs."""
    out = {"first_logs": int(frame["events_first"].sum()), "repeat_logs": int(frame["events_repeat"].sum()),
           "repeat_share": float(frame["events_repeat"].sum() / frame["events"].sum()),
           "repeat_share_by_year": {str(y): float(g["events_repeat"].sum() / g["events"].sum()) for y, g in frame.groupby("year")}}
    slopes = {}
    for outcome in ("events_first", "events_repeat"):
        d, f = fit_model(frame, spec, outcome)
        out[outcome] = {"converged": f.converged, "scale": f.scale, "variances": [float(t) for t in f.tau],
                        "tmax_rate_ratio": tmax_curve(spec, f), "dry_spell_rate_ratio": dry_curve(spec, f)}
        names = spline_terms(f, "tmax")
        basis = glmm.natural_spline(np.array([REFERENCE_TMAX + WARMER]) / 5, spec.tmax_knots, center=REFERENCE_TMAX / 5)[0]
        slopes[outcome] = (float(basis @ f.beta[[f.names.index(n) for n in names]]),
                           float(basis @ f.cov_beta[np.ix_([f.names.index(n) for n in names], [f.names.index(n) for n in names])] @ basis))
    (a, va), (b, vb) = slopes["events_first"], slopes["events_repeat"]
    # The two fits share days, so their errors correlate; treating them as independent is conservative
    # when they correlate positively (as citywide weather makes them).
    out["repeat_minus_first_log_ratio_30C"] = {"log": b - a, "se_if_independent": math.sqrt(va + vb),
                                                "ratio": math.exp(b - a)}
    return out


def region_summary(frame: pd.DataFrame, fits: dict) -> dict:
    f = fits["events"][1]
    totals = frame.groupby("bzr_id")["events"].sum().sort_index()
    slopes = f.gamma[:, 1]
    weak = totals.to_numpy() < WEAK_EVENTS
    return {"regions": int(len(totals)), "weakly_identified_regions": int(weak.sum()), "weak_threshold_events": WEAK_EVENTS,
            "heat_slope_sd_log_per_5C": math.sqrt(f.tau[1]),
            "region_slope_deviation_range_identified": [float(slopes[~weak].min()), float(slopes[~weak].max())]}


def summary(f: glmm.Fit) -> dict:
    return {"converged": f.converged, "outer_iterations": f.iterations, "scale": f.scale,
            "variances": {"region": float(f.tau[0]), "heat_slope": float(f.tau[1]) if len(f.tau) > 2 else None,
                          "region_season": float(f.tau[-1])},
            "coefficients": {n: {"estimate": float(b), "se": math.sqrt(float(v))}
                             for n, b, v in zip(f.names, f.beta, np.diag(f.cov_beta))}}


def run(inventory: Path) -> dict:
    logs, trees, audit = street_logs(inventory)
    frame = region_days(logs, trees)
    log(f"frame built: {len(frame)} region-days")
    complete = frame[["air_temperature_max_c", "rainfall_mm", "previous_day_rain_mm", "antecedent_dry_days"]].notna().all(axis=1)
    dropped = sorted({str(d) for d in frame.loc[~complete, "date"]})
    frame = frame[complete & (frame["stock"] > 0)].reset_index(drop=True)
    spec = Spec(frame)
    fits = {k: fit_model(frame, spec, k) for k in ("events", "any", "litres")}
    d, f = fits["litres"]
    f.smear = float(np.mean(np.exp(d.y - f.eta)))
    need = json.loads(BENCHMARKS.read_text())["heat_response_in_litres"]["street_age_le15_need_l_per_day"]
    calendar_only = glmm.fit(design(frame, spec, "events", weather=False), "negbin")
    log(f"calendar-only: converged={calendar_only.converged}, tau={np.round(calendar_only.tau, 4).tolist()}")
    result = {
        "stage": "exploratory main models; seasons 2020-2025 all inspected before this fit",
        "audit": {**audit, "region_days": int(len(frame)), "days": int(frame["date"].nunique()),
                  "dates_dropped_for_missing_weather": dropped, "street_events_modelled": int(frame["events"].sum()),
                  "street_litres_modelled": float(frame["litres"].sum()),
                  "events_by_year": {str(k): int(v) for k, v in frame.groupby("year")["events"].sum().items()}},
        "models": {k: summary(v[1]) for k, v in fits.items()},
        "smearing_factor_litres": f.smear,
        "tmax_rate_ratio_events": tmax_curve(spec, fits["events"][1]),
        "tmax_odds_ratio_any": tmax_curve(spec, fits["any"][1]),
        "tmax_ratio_litres_when_positive": tmax_curve(spec, fits["litres"][1]),
        "dry_spell_rate_ratio_events": dry_curve(spec, fits["events"][1]),
        "rain_rate_ratio_events": {n: contrast(fits["events"][1], [n], np.array([1.0])) for n in ("rain_today_10mm", "rain_yesterday_10mm")},
        "holiday_rate_ratio_events": contrast(fits["events"][1], ["holiday"], np.array([1.0])),
        "warmer_day": warmer_day(frame, spec, fits, need),
        "annual": annual_slopes(frame, spec),
        "held_out_seasons": held_out(frame, spec, {"weather": fits["events"][1].tau, "calendar_only": calendar_only.tau}),
        "regions": region_summary(frame, fits),
        "lag_windows": lag_windows(frame, spec),
        "persistence": persistence(frame, spec),
        "knots": {"tmax_c": (spec.tmax_knots * 5).tolist(), "dry_days": (spec.dry_knots * 7).tolist(), "doy": (spec.doy_knots * 30).tolist()},
    }
    log("done")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/Berlin_trees.gpkg", help="2026 inventory")
    args = parser.parse_args()
    result = run(args.inventory)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("audit", "tmax_rate_ratio_events", "warmer_day", "annual", "held_out_seasons", "regions")},
                     indent=1, default=str)[:8000])


if __name__ == "__main__":
    main()
