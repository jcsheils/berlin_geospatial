/* Runs the generated atlas script against stand-ins for the Earth Engine `ee` and `ui` objects.
 * It checks the script's own logic (every map mode, the party and precinct controls, clicks,
 * month and year changes), not what Earth Engine draws. Run with JavaScriptCore:
 *   jsc tests/earth_engine_stub.js -- earth_engine/berlin_atlas_demo.js
 * Prints one JSON line with what it saw; throws on any error.
 */
var seen = {draws: 0, fills: {}, layers: {}, labels: [], charts: [], features: 0, lines: 0};
var clickAnswer = [];

function chain() {
  var target = function () {};
  var proxy = new Proxy(target, {
    get: function (t, key) {
      if (key === 'evaluate') return function (cb) { cb(clickAnswer, null); };
      if (key === 'map') return function (fn) { fn(proxy); return proxy; };
      return proxy;
    },
    apply: function () { return proxy; }
  });
  return proxy;
}

function Style(initial) {
  var values = Object.assign({}, initial || {});
  return {set: function (k, v) { values[k] = v; return this; }, get: function (k) { return values[k]; }};
}

function Widget(kind, options) {
  options = options || {};
  this.kind = kind;
  this.children = [];
  this.handlers = [];
  this.value = options.value;
  this.items = options.items;
  this.styled = Style(options.style);
}
Widget.prototype.add = function (w) { this.children.push(w); return this; };
Widget.prototype.clear = function () { this.children = []; return this; };
Widget.prototype.style = function () { return this.styled; };
Widget.prototype.getValue = function () { return this.value; };
Widget.prototype.setValue = function (v, trigger) {
  this.value = v;
  if (trigger !== false) this.handlers.forEach(function (h) { h(v); });
  return this;
};
Widget.prototype.onChange = function (h) { this.handlers.push(h); return this; };

var ui = {
  root: new Widget('root'),
  Panel: function (o, layout) {
    var w = new Widget('panel', Array.isArray(o) ? {} : o);
    if (Array.isArray(o)) o.forEach(function (child) { w.add(child); });
    return w;
  },
  Label: function (text, style) {
    var w = new Widget('label', {style: style});
    w.value = text === undefined ? '' : String(text);
    seen.labels.push(w);
    return w;
  },
  Select: function (o) { return new Widget('select', o); },
  Checkbox: function (label, value) {
    var w = typeof label === 'object' ? new Widget('checkbox', label) : new Widget('checkbox', {value: value});
    if (w.value === undefined) w.value = false;
    return w;
  },
  Chart: function (rows) {
    if (!rows.length || rows.slice(1).some(function (r) { return r.length !== rows[0].length; })) throw new Error('ragged chart rows');
    seen.charts.push(rows.length - 1);
    var chart = {setChartType: function () { return chart; }, setOptions: function () { return chart; }};
    return chart;
  },
  Map: function () {
    var layers = [];
    var map = new Widget('map');
    map.setCenter = function () {};
    map.setOptions = function () {};
    map.layers = function () { return {reset: function (l) { layers = l.slice(); }}; };
    map.addLayer = function (obj, vis, name) {
      if (typeof name !== 'string' || !name) throw new Error('unnamed layer');
      layers.push(name);
      seen.layers[name] = (seen.layers[name] || 0) + 1;
    };
    map.onClick = function (h) { map.click = h; };
    return map;
  }
};

ui.Panel.Layout = {Flow: function () { return {}; }};

var HEX = /^[0-9a-f]{6}$/i;
var ee = {
  FeatureCollection: function (list) {
    if (Array.isArray(list)) {
      list.forEach(function (f) {
        if (f && f.styleSet) {
          var fill = f.styleSet.fillColor;
          if (!HEX.test(fill)) throw new Error('bad fill colour ' + fill);
          seen.fills[fill] = (seen.fills[fill] || 0) + 1;
        }
      });
    }
    return chain();
  },
  Geometry: {
    Point: function () { return chain(); },
    MultiLineString: function (lines) {
      lines.forEach(function (line) {
        line.forEach(function (p) {
          if (!(p[0] > 13 && p[0] < 13.8 && p[1] > 52.3 && p[1] < 52.7)) throw new Error('precinct point outside Berlin ' + p);
        });
        seen.lines++;
      });
      return chain();
    }
  },
  Filter: {eq: function () { return chain(); }},
  ImageCollection: function () { return chain(); },
  Image: {constant: function () { return chain(); }},
  Date: function () { return chain(); }
};
// ee.Feature(f).set('style', ...) returns a feature that still carries its style.
ee.Feature = function (f) {
  if (f && f.type === 'Feature') seen.features++;
  var styleSet = null;
  var feature = new Proxy(function () {}, {
    get: function (t, key) {
      if (key === 'set') return function (k, v) { if (k === 'style') styleSet = v; return feature; };
      if (key === 'styleSet') return styleSet;
      return chain();
    },
    apply: function () { return feature; }
  });
  return feature;
};

var script = arguments[0];
load(script);

function labelsNow() { return seen.labels.map(function (l) { return l.value; }).join('\n'); }
function run(fn) { fn(); seen.draws++; }

var modes = metric.items.map(function (m) { return typeof m === 'object' ? m.value : m; });
var parties = typeof party !== 'undefined' ? party.items.map(function (p) { return typeof p === 'object' ? p.value : p; }) : [];
modes.forEach(function (m) { run(function () { metric.setValue(m); }); });
var voteMode = modes.filter(function (m) { return /second-vote/i.test(m); })[0];
if (voteMode) {
  metric.setValue(voteMode);
  parties.forEach(function (p) { run(function () { party.setValue(p); }); });
}
if (typeof precinctBox !== 'undefined') {
  precinctBox.setValue(true);
  modes.forEach(function (m) { run(function () { metric.setValue(m); }); });
  precinctBox.setValue(false);
}
var ids = DATA.features.map(function (f) { return f.properties.plr_id; });
var picks = [ids[0], null];
if (DATA.features[0].properties.vote_small !== undefined) {
  DATA.features.forEach(function (f) {
    var p = f.properties;
    if (p.vote_small && p.eligible === null && picks.indexOf(p.plr_id) < 0) picks.push(p.plr_id);
  });
  var small = DATA.features.filter(function (f) { return f.properties.vote_small && f.properties.eligible !== null; })[0];
  if (small) picks.push(small.properties.plr_id);
}
modes.forEach(function (m) {
  metric.setValue(m);
  picks.forEach(function (id) { clickAnswer = id ? [id] : []; map.click({lon: 13.4, lat: 52.5}); });
});
month.setValue(DATA.months[0]);
month.setValue(DATA.months[DATA.months.length - 1]);
year.items.forEach(function (y) { year.setValue(y); });

print(JSON.stringify({
  modes: modes.length, parties: parties.length, layers: seen.layers, fills: Object.keys(seen.fills).sort(),
  precinct_lines: seen.lines, charts: seen.charts.length, picks: picks.length,
  text: labelsNow().length, has_nan: /NaN|undefined/.test(labelsNow())
}));
