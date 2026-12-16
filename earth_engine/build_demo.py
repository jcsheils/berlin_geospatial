"""Build a self-contained Earth Engine demo from audited repository outputs."""
from pathlib import Path
import gzip
import hashlib
import json
import geopandas as gpd
import pandas as pd
import shapely
from shapely.ops import linemerge
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'earth_engine'
g = gpd.read_file(ROOT / 'output/equity/lor_watering_equity_2020_2025.gpkg')
p = pd.read_csv(ROOT / 'data/processed/foundation/lor_month_recorded_watering_2020_2025.csv', dtype={'plr_id': str})
assert not p.duplicated(['plr_id', 'month']).any()
assert len(g) == 542 and len(p) == 542 * 68
assert int(p.recorded_watering_events.sum()) == 57786
assert abs(p.recorded_litres.sum() - 2249502) < .01
months = sorted(p.month.unique())
cols = ['plr_id','plr_name','District','inventory_trees','watering_reach_pct','social_status_score','thermal_burden','green_provision']
g = g[cols + ['geometry']].copy()

# Voting layer: 2026 turnout and second votes by planning area (analysis/turnout_crosswalk.py),
# classed by the fifths of the reach comparison (analysis/rq2_votes.py).
votes_csv = ROOT / 'data/processed/turnout_2026/planning_areas.csv'
votes = pd.read_csv(votes_csv, dtype={'plr_id': str}).set_index('plr_id')
crosswalk = json.loads((ROOT / 'output/turnout_crosswalk/result.json').read_text())
reach = json.loads((ROOT / 'output/rq2_votes/result.json').read_text())
assert len(votes) == 542 and set(votes.index) == set(g.plr_id)
assert hashlib.sha256(votes_csv.read_bytes()).hexdigest() == reach['inputs_sha256']['data/processed/turnout_2026/planning_areas.csv']
assert round(votes.eligible.sum()) == crosswalk['totals']['eligible'] and round(votes.voters.sum()) == crosswalk['totals']['voters']
SHARES = ['share_linke', 'share_cdu', 'share_afd', 'share_gruene', 'share_spd', 'share_other']
COLUMNS = ['turnout', *SHARES[:5]]
CONTRASTS = {'turnout': 'lowest_turnout_fifth', **{c: f'most_{c[6:]}_votes_fifth' for c in SHARES[:5]}}
usable = ~votes.small
assert (votes.loc[usable, SHARES].sum(axis=1) - 1).abs().max() < 1e-3
v = votes.reindex(g.plr_id)
g['vote_small'] = v.small.to_numpy(bool)
g['eligible'] = v.eligible.round().to_numpy()
g['precincts'] = v.precincts.to_numpy(int)
g['from_whole_precincts'] = v.from_whole_precincts.where(~v.small).round(3).to_numpy()
for c in ['turnout', *SHARES]:
    g[c] = v[c].where(~v.small).round(4).to_numpy()
cuts = reach['areas']['fifth_cuts']
assert set(cuts) == set(COLUMNS) and all(len(cuts[c]) == 4 and cuts[c] == sorted(cuts[c]) for c in COLUMNS)
vote_data = {
    'areas': reach['areas']['planning_areas'],
    'cuts': {c: cuts[c] for c in COLUMNS},
    'reach': {c: [x['reached_pct'] for x in sorted(reach['groups'][c], key=lambda x: x['group'])] for c in COLUMNS},
    'contrasts': {c: {'ratio': reach['contrasts'][n]['ratio'], 'ci95': reach['contrasts'][n]['ci95'], 'reading': reach['contrasts'][n]['reading'],
                      'adjusted': reach['adjusted'][c]['ratios'][reach['contrasts'][n]['asked']]} for c, n in CONTRASTS.items()},
    'berlin': {'turnout': crosswalk['totals']['turnout'], **{f'share_{k}': x['berlin_share'] for k, x in crosswalk['votes'].items()}},
}
assert all(len(vote_data['reach'][c]) == 5 for c in COLUMNS)

# Polling-precinct outlines, display only: each shared edge once, simplified by 20 m and stored
# as steps of 0.00001 degrees from ORIGIN, which the script adds back up.
ORIGIN = [13.0, 52.3]
u = gpd.read_file(gzip.open(ROOT / 'data/raw/elections_2026/agh2026_uwb.geojson.gz'))
assert u.crs.to_epsg() == 25833 and u.uwb.nunique() == 2542
edges = linemerge(shapely.union_all(u.boundary.values))
# Each inner edge once: about half the summed perimeters (neighbours' borders do not match exactly).
expected = (u.length.sum() + shapely.union_all(u.geometry.values).boundary.length) / 2
assert abs(edges.length / expected - 1) < 1e-3
lines = []
for line in gpd.GeoSeries(list(edges.geoms), crs=u.crs).simplify(20).to_crs(4326):
    points = [(round((x - ORIGIN[0]) * 1e5), round((y - ORIGIN[1]) * 1e5)) for x, y in line.coords]
    points = [q for i, q in enumerate(points) if i == 0 or q != points[i - 1]]
    if len(points) > 1:
        lines.append([list(points[0])] + [[b[0] - a[0], b[1] - a[1]] for a, b in zip(points, points[1:])])
# Display only: analytical boundaries and numbers remain unchanged upstream.
g.geometry = g.geometry.simplify(20, preserve_topology=True)
g = g.to_crs(4326)
features = json.loads(g.to_json(drop_id=True))['features']
series = {}
for key, group in p.groupby('plr_id'):
    group = group.set_index('month').reindex(months)
    assert group.recorded_watering_events.notna().all()
    series[key] = [[int(r.recorded_watering_events), round(r.recorded_litres, 3)] for r in group.itertuples()]
assert set(series) == set(g.plr_id)
daily = pd.read_csv(ROOT / 'output/rq1_daily/tables/city_day_linked_baseline.csv')
daily = json.loads(daily[['date','events','air_temperature_max_c','rainfall_mm']].to_json(orient='records'))
payload = {'features': features, 'months': [m[:7] for m in months], 'series': series, 'daily': daily,
           'votes': vote_data, 'precincts': {'origin': ORIGIN, 'lines': lines}}
text = '// GENERATED by build_demo.py. Paste this entire file into the Earth Engine Code Editor.\nvar DATA = ' + json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n'
text += (OUT / 'atlas_ui.js').read_text()
(OUT / 'berlin_atlas_demo.js').write_text(text)
points = sum(len(x) for x in lines)
print(f'Validated 542 areas, 68 months, 57,786 events, 2,249,502 litres; 2026 votes for {int(usable.sum())} areas; '
      f'2,542 precincts as {len(lines):,} outline pieces, {points:,} points. Script: {len(text.encode()):,} bytes')
