"""Interactive web map in one HTML file: rounds worldwide, block polygons when you zoom in.

* Zoomed out, each round is a point coloured by status; click it for the round's record.
* From zoom level ``block_zoom`` (default 5), the official block outlines of the rounds
  appear. Click a block for its own attributes (block id, area, bids, depth range, source
  layer, retrieval date) together with the round's metadata and source link.
* A side table lists the blocks in the current view; click a row to zoom to the block.

Everything (Leaflet, the Natural Earth basemap and the data) is embedded, so the file works
offline and can be emailed, hosted on GitHub Pages or opened from a shared drive. When the
viewer is online, an OpenStreetMap background can be switched on.
"""
from __future__ import annotations

import json
from importlib import resources

import pandas as pd

from .gis_layers import round_points
from .plots import COLORS

ROUND_FIELDS = ["round_id", "country", "round_name", "authority", "terrain", "regime", "status",
                "launch_date", "bid_deadline", "award_date", "blocks_offered", "blocks_awarded",
                "companies_bidding", "bids_received", "high_bids_usd", "notes", "source_url",
                "source_type", "last_verified"]


def _read(name):
    return resources.files("bidrounds").joinpath(name).read_text(encoding="utf-8")


def _jsonable(df: pd.DataFrame) -> list[dict]:
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            prec = out.get(c + "_precision")
            out[c] = [None if pd.isna(v) else (v.strftime("%Y-%m") if (prec is not None and p == "month")
                                               else v.strftime("%Y-%m-%d"))
                      for v, p in zip(out[c], prec if prec is not None else [None] * len(out))]
    return json.loads(out.to_json(orient="records"))


LAYERS_BASE = "https://raw.githubusercontent.com/mvittorio-dev/licensing-rounds-tracker/main/layers/"
SITE_URL = "https://mvittorio-dev.github.io/licensing-rounds-tracker/"   # for link previews; None to leave them out


def visit_counter() -> str:
    """Code of the GoatCounter site that counts visits to the hosted map, or "" for none.

    Set ``goatcounter`` in ``data/site.json`` (the code chosen when signing up at
    goatcounter.com, e.g. "lrt" for lrt.goatcounter.com). GoatCounter sets no cookies and
    keeps no personal data; it records page views, referrer, browser, screen size and country.
    """
    import re
    try:
        code = json.loads(_read("data/site.json")).get("goatcounter") or ""
    except FileNotFoundError:
        return ""
    if code and not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", code):
        raise ValueError(f"data/site.json: goatcounter code {code!r} is not a valid site code")
    return code


def build_webmap(rounds: pd.DataFrame, blocks=None, title="Oil and gas licensing rounds",
                 block_zoom: int = 5, countries: pd.DataFrame | None = None, split_dir=None,
                 layers_index: dict | None = None, layers_base: str = LAYERS_BASE, site_url: str | None = SITE_URL) -> str:
    """Return the page's HTML.

    By default the block outlines are embedded, so the single file works offline. With
    ``split_dir`` (for a hosted site) each round's blocks are written to
    ``<split_dir>/<round_id>.json`` and the page fetches a round only when it is in view or
    chosen, so the first load stays small. Put the folder next to the page as ``blocks/``.

    ``layers_index`` (the ``INDEX.json`` written by ``layers.fetch_layers``) adds the context
    layers: awarded licences, wells, pipelines, facilities and fields from official open data.
    They are not embedded: the page fetches a layer file from ``layers_base`` only when that
    kind of layer is switched on and the layer's extent is in view.
    """
    from .availability import outline_status
    av = outline_status(rounds, blocks)
    av["block_outlines"] = av["outline_label"] + av["n_blocks"].map(lambda n: f" ({n} blocks)" if n else "")
    av["why_no_outlines"] = (av["reason"] + " " + av["detail"]).str.strip().where(av["n_blocks"] == 0, "")
    av["open_sources_found"] = av["open_sources"]
    av["outlines_checked"] = av["last_checked"]
    av_cols = ["block_outlines", "why_no_outlines", "open_sources_found", "outlines_checked"]
    pts = round_points(rounds).merge(av[["round_id"] + av_cols], on="round_id", how="left")
    if "status" in rounds:
        from .status import urgency
        u = urgency(rounds.drop(columns=[c for c in ("status", "days_to_deadline", "needs_review", "review_reason")
                                         if c in rounds]))
        pts = pts.merge(u[["round_id", "urgency_rank"]], on="round_id", how="left")
        if "days_to_deadline" not in pts:
            pts = pts.merge(u[["round_id", "days_to_deadline"]], on="round_id", how="left")
    pts = pts[pts["lat"].notna()]
    outline_summary = av["outline_label"].value_counts().to_dict()
    recs = _jsonable(pts[[c for c in ROUND_FIELDS + av_cols + ["urgency_rank", "days_to_deadline"] if c in pts]
                        + ["lat", "lon", "point_type"]
                        + [c + "_precision" for c in ("launch_date", "bid_deadline", "award_date")
                           if c + "_precision" in pts]])
    for r in recs:
        for k in [k for k in r if k.endswith("_precision")]:
            r.pop(k)
    block_fc, index = {"type": "FeatureCollection", "features": []}, {}
    if blocks is not None and len(blocks):
        bl = blocks.copy()
        bl["area_km2"] = bl["area_km2"].round(1)
        bl = bl.drop(columns=[c for c in ("lon", "lat") if c in bl])
        if split_dir is None:
            block_fc = json.loads(bl.to_json(na="drop"))
        else:
            import pathlib
            out = pathlib.Path(split_dir)
            out.mkdir(parents=True, exist_ok=True)
            for old in out.glob("*.json"):
                old.unlink()
            for rid, grp in bl.groupby("round_id"):
                (out / f"{rid}.json").write_text(grp.to_json(na="drop"), encoding="utf-8")
                x0, y0, x1, y1 = (round(float(v), 4) for v in grp.total_bounds)
                index[rid] = {"n": int(len(grp)), "bbox": [x0, y0, x1, y1]}
    from .countries import SYSTEM_COLORS, country_features, load_countries
    from .layers import GROUP_COLORS
    if countries is None:
        try:
            countries = load_countries()
        except FileNotFoundError:
            countries = None
    country_fc = country_features(countries) if countries is not None and len(countries) else \
        {"type": "FeatureCollection", "features": []}
    import html as _html

    def js(obj) -> str:
        # Safe inside <script>: a "</script>" in a source attribute must not end the script.
        return json.dumps(obj).replace("</", "<\\/")
    lv = pd.to_datetime(rounds.get("last_verified"), errors="coerce").max() if "last_verified" in rounds else None
    ly = max((e.get("retrieved") or "" for e in (layers_index or {}).values()), default="")
    updated = " &middot; ".join(x for x in [
        f"Rounds checked up to {lv:%d %b %Y}" if lv is not None and lv == lv else "",
        f"licences, wells and pipelines updated {pd.Timestamp(ly):%d %b %Y}" if ly else ""] if x)
    page = TEMPLATE
    desc = (f"Open map of {len(rounds)} oil and gas licensing rounds and lease sales worldwide, with licences, wells, "
            "pipelines, facilities and fields from official open data. Every record links to its source; updated weekly.")
    og = ""
    if site_url:
        e = _html.escape
        og = "\n".join([
            f'<meta name="description" content="{e(desc)}">',
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(desc)}">',
            f'<meta property="og:url" content="{e(site_url)}webmap/">',
            f'<meta property="og:image" content="{e(site_url)}img/webmap.png">',
            '<meta property="og:image:alt" content="Web map of oil and gas licences, wells and pipelines with the rounds dashboard">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<link rel="canonical" href="{e(site_url)}webmap/">'])
        code = visit_counter()
        if code:
            # Count one view per page load of the hosted map. The path is fixed so shared
            # links to a view (which carry the view in the address) count as the same page.
            og += ("\n<script>window.goatcounter = {path: function () { return location.pathname; }};</script>"
                   f'\n<script data-goatcounter="https://{code}.goatcounter.com/count" async '
                   'src="https://gc.zgo.at/count.js"></script>')
    for k, v in {"__TITLE__": _html.escape(title), "__OGMETA__": og, "__UPDATED__": updated, "__LEAFLET_CSS__": _read("data/vendor/leaflet.css"),
                 "__LEAFLET_JS__": _read("data/vendor/leaflet.js"),
                 "__COUNTRIES__": _read("data/countries_110m.geojson"),
                 "__ROUNDS__": js(recs), "__BLOCKS__": js(block_fc), "__BLOCK_INDEX__": js(index),
                 "__COLORS__": js(COLORS), "__BLOCK_ZOOM__": str(block_zoom),
                 "__LAYER_INDEX__": js(layers_index or {}), "__LAYERS_BASE__": js(layers_base),
                 "__STATUS__": js(country_fc), "__OUTLINES__": js(outline_summary), "__SYS_COLORS__": js(SYSTEM_COLORS),
                 "__GROUP_COLORS__": js(GROUP_COLORS)}.items():
        page = page.replace(k, v)
    return page


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
__OGMETA__
<style>__LEAFLET_CSS__</style>
<style>
 body{margin:0;font:13px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#222}
 :root{--dash:38vh}
 body.dclosed{--dash:36px}
 #wrap{display:flex;height:calc(100vh - var(--dash))}
 #dash{height:var(--dash);display:flex;flex-direction:column;border-top:2px solid #1b4f8a;background:#fff}
 #dashbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:5px 10px;background:#f2f5fa;border-bottom:1px solid #d5dbe5;font-size:12px}
 #dashbar b{font-size:13px} #dashbar input[type=search]{font:inherit;padding:2px 6px;width:230px} #dashbar select,#dashbar button{font:inherit;padding:1px 6px}
 #kpis span{margin-right:10px} #kpis .n{font-weight:700}
 #dtable{flex:1;overflow:auto} body.dclosed #dtable{display:none}
 #dtable th{cursor:pointer;white-space:nowrap} #dtable th.s:after{content:' \25B4'} #dtable th.s.desc:after{content:' \25BE'}
 #dtable tr.sel td{background:#ffe08a} #dtable td.soon{color:#b00020;font-weight:600}
 .st{display:inline-block;padding:0 6px;border-radius:8px;color:#fff;font-size:11px}
 #map{flex:1;background:#dfe9f2}
 #side{width:380px;display:flex;flex-direction:column;border-left:1px solid #ccc;background:#fafafa;overflow-y:auto;overflow-x:hidden;min-height:0}
 #side label,#side li{overflow-wrap:anywhere}
 #side>*{flex-shrink:0}
 #side header{padding:10px 12px;border-bottom:1px solid #ddd}
 #side h1{font-size:15px;margin:0 0 4px}
 #hint{color:#555;font-size:12px}
 #outl{font-size:12px;margin-top:4px} #outl summary{cursor:pointer;color:#1b4f8a} #outlbody{padding:4px 0 0 8px;color:#333}
 #nextbox{padding:6px 12px;border-bottom:1px solid #ddd;font-size:12px;max-height:34vh;overflow:auto}
 #nextbox summary{cursor:pointer;font-weight:600}
 #nextlist{margin:4px 0 0;padding-left:20px} #nextlist li{margin:2px 0;cursor:pointer} #nextlist li:hover{background:#fff4cc}
 #nextlist .d{font-weight:600} #nextlist .soon{color:#b00020}
 #controls{padding:8px 12px;border-bottom:1px solid #ddd;display:flex;gap:6px;flex-wrap:wrap}
 #controls select,#controls button{font:inherit;padding:2px 6px}
 #tablewrap{flex:1 0 180px;overflow:auto;min-height:180px}
 table{border-collapse:collapse;width:100%}
 th,td{padding:4px 6px;border-bottom:1px solid #e3e3e3;text-align:left;font-size:12px}
 th{position:sticky;top:0;background:#eee}
 tr:hover td{background:#fff4cc;cursor:pointer}
 .pop table td{border:none;padding:1px 4px;vertical-align:top}
 .pop h3{margin:0 0 4px;font-size:13px}
 .leaflet-popup-scrolled{overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;border:0;padding-right:4px}
 .pop .k{color:#666;white-space:nowrap}
 .legend{background:#fff;padding:6px 8px;border-radius:4px;box-shadow:0 0 4px #0003;font-size:12px}
 .sw{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;border:1px solid #999;box-sizing:border-box}
 .gen{color:#b5179e}
 #ctxbox{padding:6px 12px;border-bottom:1px solid #ddd;font-size:12px;max-height:55vh;overflow:auto}
 #ctxbox summary{cursor:pointer;font-weight:600} #ctxkinds label{display:block;margin:2px 0}
 #ctxview{background:#eef4fb;border:1px solid #cfdcec;border-radius:3px;padding:3px 6px;margin:4px 0}
 .tk{margin:5px 0 2px} .tk.none{color:#999} .tk .cnt{color:#555} .tk.none .cnt{color:#999}
 .tl{display:block;margin:1px 0 1px 18px;color:#333} .tl .cnt{color:#666} .tag{font-size:10px;padding:0 4px;border-radius:3px;background:#fff3cd;color:#7a5b00;margin-left:3px}
 .tk .z{color:#b05a00;margin-left:4px}
 #ctxnote{color:#555;margin-top:4px} .pop details summary{cursor:pointer;color:#1b4f8a}
 .pop .btn{display:inline-block;margin:3px 0;padding:2px 8px;background:#1b4f8a;color:#fff;border-radius:3px;text-decoration:none}
 #opq{width:100%;box-sizing:border-box;padding:3px 5px;margin:2px 0 3px;font-size:12px}
 #opres button{display:block;width:100%;text-align:left;border:0;border-bottom:1px solid #eee;background:#fff;padding:2px 3px;font-size:12px;cursor:pointer}
 #opres button:hover{background:#eef4fb} #opres .cnt{color:#666}
 #updated{font-size:11px;color:#666;margin:-2px 0 4px}
 #share{font:inherit;font-size:11px;padding:1px 6px;margin:2px 0 4px;cursor:pointer}
 .legend details>summary{cursor:pointer;font-weight:600} .legend{max-height:60vh;overflow:auto}
 @media (max-width: 820px) {
  body{overflow-x:hidden} #dash{max-width:100vw}
  #wrap{flex-direction:column;height:auto}
  #map{flex:none;height:62vh;height:62svh}
  #side{width:auto;border-left:0;border-top:2px solid #1b4f8a;overflow:visible}
  #ctxbox,#nextbox{max-height:none}
  body.popopen #map .leaflet-left{display:none}
  #tablewrap{flex:none;max-height:50vh}
  #dash{height:auto} #dtable{flex:none;max-height:65vh}
  #dashbar input[type=search]{width:100%;box-sizing:border-box}
  .legend{max-height:40vh}
 }
 footer{padding:6px 12px;font-size:11px;color:#666;border-top:1px solid #ddd}
 .leaflet-control-layers-toggle{background-image:none!important;width:auto!important;height:auto!important;padding:4px 8px;font-size:12px;color:#333;text-decoration:none}
 .leaflet-control-layers-toggle:after{content:'Basemap'}
</style></head><body>
<div id="wrap"><div id="map"></div>
<aside id="side">
 <header><h1>__TITLE__</h1><div id="updated">__UPDATED__</div><button id="share" type="button" title="Copy a link that opens the map at this view, with the same layers and operator">Copy link to this view</button><div id="hint"></div>
  <details id="outl"><summary>Block outlines: which rounds have them, and why some do not</summary><div id="outlbody"></div></details></header>
 <details id="ctxbox" open><summary>Licences, wells and pipelines in this view</summary>
  <div id="opsearch"><input id="opq" type="search" placeholder="Find an operator or licence holder, e.g. Equinor" autocomplete="off">
   <div id="opres"></div></div>
  <div id="ctxview">Loading what is in view...</div><div id="ctxkinds"></div><label style="display:block;margin:4px 0 2px"><input type="checkbox" id="ctxcompiled" checked>
  Fill gaps with compiled and community data (OGIM, Global Energy Monitor, OpenStreetMap; not official)</label><div id="ctxnote"></div></details>
 <details id="nextbox" open><summary>Next deadlines (most urgent first)</summary><ol id="nextlist"></ol></details>
 <div id="controls">
  <select id="roundSel"><option value="">All rounds</option></select>
  <button id="dl">Download blocks in view (GeoJSON)</button>
 </div>
 <div id="tablewrap"><table><thead><tr><th>Block</th><th>Round</th><th>km²</th><th>Status</th><th>Bids</th></tr></thead>
 <tbody id="rows"></tbody></table></div>
 <footer>Round points are approximate round areas. Block outlines come from the regulators' own GIS layers
 (source and retrieval date in each popup) and are drawn exactly as published. Dashed magenta outlines were generated by this app from coordinates or block numbers in official documents; dotted orange outlines are approximate, traced from official map images. Where two authorities publish adjoining areas (for example across a maritime boundary) their outlines can disagree slightly: each is shown as its source publishes it. Basemap: &copy; OpenStreetMap contributors (Natural Earth offline). Map library: Leaflet.</footer>
</aside></div>
<section id="dash"><div id="dashbar"><b>Dashboard</b><span id="kpis"></span>
 <input type="search" id="dq" placeholder="Search country, round, authority, id">
 <select id="dstat"><option value="">All statuses</option></select>
 <select id="dterr"><option value="">Onshore and offshore</option></select>
 <label><input type="checkbox" id="donly" checked> map shows only these rounds</label>
 <button id="dcsv">Download table (CSV)</button>
 <button id="dtoggle">Hide table</button></div>
 <div id="dtable"><table><thead><tr id="dhead"></tr></thead><tbody id="drows"></tbody></table></div></section>
<script>__LEAFLET_JS__</script>
<script>
const COUNTRIES = __COUNTRIES__, ROUNDS = __ROUNDS__, BLOCKS = __BLOCKS__, COLORS = __COLORS__, BLOCK_ZOOM = __BLOCK_ZOOM__, OUTLINES = __OUTLINES__;
const STATUS = __STATUS__, SYS_COLORS = __SYS_COLORS__;
const LAYER_INDEX = __LAYER_INDEX__, LAYERS_BASE = __LAYERS_BASE__;
// Hosted build: blocks live in blocks/<round_id>.json and load on demand (INDEX has their extents).
const INDEX = __BLOCK_INDEX__, SPLIT = Object.keys(INDEX).length > 0, loaded = new Set(), loading = new Set();
const totalBlocks = () => SPLIT ? Object.values(INDEX).reduce((s, v) => s + v.n, 0) : BLOCKS.features.length;
const byRound = Object.fromEntries(ROUNDS.map(r => [r.round_id, r]));
const map = L.map('map', {worldCopyJump: true, preferCanvas: true}).setView([20, 10], 2);
// Popups never grow taller (or wider) than the map: long ones get a scroll bar, so the bottom
// of the box is always reachable, also on phones and when the dashboard is open.
function fitPopup(p) {
  const s = map.getSize();
  p.options.maxHeight = Math.max(140, s.y - 90);
  p.options.maxWidth = Math.min(p.options.maxWidth || 300, Math.max(200, s.x - 60));
  p.options.autoPanPadding = L.point(10, 10);
  p.update();
}
let openPopup = null;
map.on('popupopen', e => { openPopup = e.popup; document.body.classList.add('popopen'); fitPopup(e.popup); });
map.on('popupclose', e => { if (openPopup === e.popup) { openPopup = null; document.body.classList.remove('popopen'); } });
map.on('resize', () => { if (openPopup) fitPopup(openPopup); });
// Basemap: OpenStreetMap (accurate coastlines and borders) by default; the generalised Natural Earth
// outline (1:110m) is only an offline fallback and is not accurate at close zoom.
const outline = L.geoJSON(COUNTRIES, {style: {color: '#b9b5aa', weight: 0.6, fillColor: '#eceae4', fillOpacity: 1}, interactive: false});
const osm = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'}).addTo(map);
let tileErrors = 0;
osm.on('tileerror', () => { if (++tileErrors === 8 && !map.hasLayer(outline)) { map.removeLayer(osm); outline.addTo(map); outline.bringToBack(); } });

const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt = v => (typeof v === 'number' ? v.toLocaleString() : esc(v));
function links(v) {
  const urls = String(v).split(' ; ').filter(u => /^https?:/.test(u));
  return urls.map((u, i) => `<a href="${esc(u)}" target="_blank" rel="noopener">${urls.length > 1 ? 'link ' + (i + 1) : 'source'}</a>`).join(' · ');
}
function rows(obj, skip) {
  return Object.entries(obj).filter(([k, v]) => v !== null && v !== '' && !(skip || []).includes(k))
    .map(([k, v]) => `<tr><td class="k">${esc(k.replace(/_/g, ' '))}</td><td>${
      /^https?:/.test(v) ? links(v) : fmt(v)}</td></tr>`).join('');
}
function roundPopup(r) {
  return `<div class="pop"><h3>${esc(r.round_name)}</h3><table>${rows(r, ['round_name','lat','lon','point_type'])}</table></div>`;
}
function blockPopup(p) {
  const r = byRound[p.round_id] || {};
  const ROUNDKEYS = ['round_id','name','country','round_name','authority','terrain','regime','status','bid_deadline','award_date','source_url'];
  const own = Object.fromEntries(Object.entries(p).filter(([k]) => !ROUNDKEYS.includes(k)));
  const gen = p.geometry_source === 'map_digitised'
    ? `<p style="color:#c0631a;margin:2px 0 4px"><b>Approximate outline</b> traced by this app from an official map image (error about ${esc(p.error_km)} km). Not for legal or operational use.</p>`
    : p.geometry_source && p.geometry_source !== 'official_gis'
    ? `<p style="color:#b5179e;margin:2px 0 4px"><b>Outline generated by this app</b> from an official document (${esc(p.geometry_source)}), not published as GIS by the regulator.</p>` : '';
  return `<div class="pop"><h3>Block ${esc(p.block_id)}</h3>${gen}<table>${rows(own)}</table>
   <h3 style="margin-top:6px">Round: ${esc(r.round_name || p.round_id)}</h3>
   <table>${rows({country: r.country, authority: r.authority, status: r.status, bid_deadline: r.bid_deadline,
                  award_date: r.award_date, regime: r.regime, source_url: r.source_url})}</table></div>`;
}
function applyBox(p) {
  if (!p.procedure_official_url && !p.procedure_secondary_url && !p.application_timing && !p.how_to_verify
      && !p.current_situation) return '';
  const a = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t || u)}</a>`;
  return `<h3 style="margin-top:6px">How to apply</h3><table>`
    + (p.current_situation ? `<tr><td class="k">situation now</td><td>${esc(p.current_situation)}${p.situation_source_url ? ' (' + a(p.situation_source_url, 'source') + ')' : ''}</td></tr>` : '')
    + (p.remaining_routes ? `<tr><td class="k">still possible</td><td>${esc(p.remaining_routes)}</td></tr>` : '')
    + (p.procedure_steps ? `<tr><td class="k">steps</td><td>${esc(p.procedure_steps)}</td></tr>` : '')
    + (p.procedure_official_url ? `<tr><td class="k">official procedure</td><td>${a(p.procedure_official_url, p.procedure_official_title)}</td></tr>`
                                : `<tr><td class="k">official procedure</td><td>no official page found</td></tr>`)
    + (p.procedure_secondary_url ? `<tr><td class="k">secondary guide</td><td>${a(p.procedure_secondary_url, p.procedure_secondary_title)} <i>(not official)</i></td></tr>` : '')
    + (p.application_timing ? `<tr><td class="k">when</td><td>${esc(p.application_timing)}${p.timing_source_url ? ' (' + a(p.timing_source_url, 'source') + ')' : ''}</td></tr>` : '')
    + (p.how_to_verify ? `<tr><td class="k">verify first</td><td>${esc(p.how_to_verify)}</td></tr>` : '')
    + `<tr><td class="k">checked</td><td>${esc(p.procedure_checked || '')}. First-pass link found by web search, page not yet reviewed. Always confirm with the regulator before applying.</td></tr></table>`;
}
// Country colours (how acreage is awarded) use generalised 1:110m outlines, so they are shown only at
// overview zooms; closer in they stay clickable but invisible and the basemap shows the true borders.
const SYS_MAXZOOM = 4;
const sysStyle = f => map.getZoom() <= SYS_MAXZOOM
  ? {color: '#888', weight: 0.5, dashArray: f.properties.acreage_system === 'not yet verified' ? '3 3' : null, fillColor: SYS_COLORS[f.properties.acreage_system] || '#eee', fillOpacity: 0.55}
  : {stroke: false, fillColor: '#000', fillOpacity: 0};
const systems = L.geoJSON(STATUS, {
  style: sysStyle, smoothFactor: 0,
  onEachFeature: (f, l) => { const p = f.properties;
    l.bindPopup(`<div class="pop"><h3>${esc(p.country)}</h3><table>${rows({acreage_system: p.acreage_system,
      regulator: p.regulator, terrain: p.terrain, status: p.status_summary, rounds: (p.round_ids || '').replace(/;/g, ', '),
      notes: p.notes, source_type: p.source_type, last_verified: p.last_verified, source_url: p.source_url})}</table>${applyBox(p)}</div>`, {maxWidth: 420});
    l.bindTooltip(`${esc(p.country)}: ${esc(p.acreage_system)}`, {sticky: true}); }
}).addTo(map);
map.on('zoomend', () => systems.setStyle(sysStyle));
L.control.layers({'OpenStreetMap': osm, 'Natural Earth 1:110m (offline, generalised)': outline},
                 {'How acreage is awarded (countries)': systems}, {position: 'topleft'}).addTo(map);
const markers = {};
const points = L.layerGroup(ROUNDS.map(r => markers[r.round_id] = L.circleMarker([r.lat, r.lon], {radius: 7, color: '#fff', weight: 1,
  fillColor: COLORS[r.status] || '#888', fillOpacity: 0.9}).bindPopup(roundPopup(r), {maxWidth: 380})
  .bindTooltip(`${esc(r.round_name)} (${esc(r.status)})`))).addTo(map);
let selected = '';
const blocks = L.geoJSON(BLOCKS, {
  smoothFactor: 0,   // draw official outlines exactly as published (no on-screen simplification)
  filter: f => !selected || f.properties.round_id === selected,
  style: f => { const g = f.properties.geometry_source; return {
    color: g === 'official_gis' ? '#333' : g === 'map_digitised' ? '#e67e22' : '#b5179e', weight: g === 'map_digitised' ? 1.6 : 0.8,
    dashArray: g === 'official_gis' ? null : g === 'map_digitised' ? '1 4' : '4 3',
    fillColor: COLORS[(byRound[f.properties.round_id] || {}).status] || '#888', fillOpacity: 0.45}; },
  onEachFeature: (f, l) => { l.bindPopup(blockPopup(f.properties), {maxWidth: 420}); l.bindTooltip(String(f.properties.block_id)); }
});
const legend = L.control({position: 'bottomleft'});
legend.onAdd = () => { const d = L.DomUtil.create('div', 'legend'); L.DomEvent.disableClickPropagation(d); L.DomEvent.disableScrollPropagation(d);
  d.innerHTML = `<details${window.innerWidth > 820 ? ' open' : ''}><summary>Legend</summary>` + '<b>Round status</b><br>' + Object.entries(COLORS).map(([k, c]) => `<span class="sw" style="background:${c}"></span>${k}`).join('<br>')
    + (STATUS.features.length ? '<br><b>Country: how acreage is awarded</b><br>' + Object.entries(SYS_COLORS).map(([k, c]) =>
      `<span class="sw" style="background:${c};border-radius:2px"></span>${k}`).join('<br>') : '') + '</details>'; return d; };
legend.addTo(map);
document.getElementById('outlbody').innerHTML = Object.entries(OUTLINES).map(([k, n]) =>
  `<div>${esc(k)}: <b>${n}</b> round${n > 1 ? 's' : ''}</div>`).join('')
  + '<div style="color:#666;margin-top:3px">Click a round marker to see the reason and the open sources that were found. '
  + 'Outlines are added as soon as an official source is found and reviewed.</div>';
const sel = document.getElementById('roundSel');
(SPLIT ? Object.keys(INDEX) : [...new Set(BLOCKS.features.map(f => f.properties.round_id))]).sort().forEach(id =>
  sel.insertAdjacentHTML('beforeend', `<option value="${esc(id)}">${esc((byRound[id] || {}).round_name || id)}</option>`));
function load(ids) {
  return Promise.all(ids.filter(id => !loaded.has(id) && !loading.has(id)).map(id => {
    loading.add(id);
    return fetch('blocks/' + encodeURIComponent(id) + '.json').then(r => r.json()).then(fc => {
      BLOCKS.features.push(...fc.features); blocks.addData(fc); loaded.add(id);
    }).catch(() => { loaded.add(id); console.warn('could not load blocks for ' + id); })   // no retry loop
      .finally(() => loading.delete(id));
  }));
}
sel.onchange = () => { selected = sel.value; blocks.clearLayers(); blocks.addData(BLOCKS);
  if (selected && SPLIT && INDEX[selected]) { const b = INDEX[selected].bbox; map.fitBounds([[b[1], b[0]], [b[3], b[2]]], {maxZoom: 8});
    load([selected]).then(refresh); return; }
  if (selected) { const b = blocks.getBounds(); if (b.isValid()) map.fitBounds(b, {maxZoom: 8}); } refresh(); };
const showBlocks = () => map.getZoom() >= BLOCK_ZOOM || !!selected;   // a chosen round shows at any zoom
function inView() {
  if (!showBlocks()) return [];
  const view = map.getBounds(), out = [];
  blocks.eachLayer(l => { if (view.intersects(l.getBounds())) out.push(l); });
  return out;
}
function wanted() {
  const v = map.getBounds();
  return Object.entries(INDEX).filter(([id, e]) => (!selected || id === selected) &&
    v.intersects(L.latLngBounds([e.bbox[1], e.bbox[0]], [e.bbox[3], e.bbox[2]]))).map(([id]) => id);
}
function refresh() {
  const show = showBlocks();
  if (SPLIT && show) { const ids = wanted().filter(id => !loaded.has(id) && !loading.has(id)); if (ids.length) load(ids).then(refresh); }
  if (show && !map.hasLayer(blocks)) map.addLayer(blocks);
  if (!show && map.hasLayer(blocks)) map.removeLayer(blocks);
  const vis = inView();
  document.getElementById('hint').textContent = show
    ? `${vis.length} block(s) in view. Click a block or a table row for details.`
    : `${ROUNDS.length} rounds. Zoom in (level ${BLOCK_ZOOM}+) to see the ${totalBlocks()} block outlines on file.`;
  document.getElementById('rows').innerHTML = vis.slice(0, 500).map((l, i) => { const p = l.feature.properties;
    return `<tr data-i="${i}"><td>${esc(p.block_id)}</td><td>${esc(p.round_id)}</td><td>${fmt(p.area_km2)}</td><td>${esc(p.block_status)}</td><td>${fmt(p.bids_received ?? '')}</td></tr>`; }).join('');
  [...document.querySelectorAll('#rows tr')].forEach(tr => tr.onclick = () => {
    const l = vis[+tr.dataset.i]; map.fitBounds(l.getBounds(), {maxZoom: 10}); l.openPopup(); });
  window._vis = vis;
}
// Open and announced rounds, ordered by urgency (open with a deadline soonest first).
const nextRounds = ROUNDS.filter(r => r.status === 'open' || r.status === 'announced')
  .sort((a, b) => (a.urgency_rank ?? 1e9) - (b.urgency_rank ?? 1e9));
document.getElementById('nextlist').innerHTML = nextRounds.map(r => {
  const d = r.days_to_deadline, when = r.bid_deadline
    ? `<span class="d ${d !== null && d <= 30 ? 'soon' : ''}">${esc(r.bid_deadline)}</span> (${d === null || d === undefined ? '' : d + ' days'})`
    : `<span class="d">${r.status === 'announced' ? 'announced, no date' : 'open, no deadline on file'}</span>`;
  return `<li data-id="${esc(r.round_id)}">${when}: ${esc(r.country)}, ${esc(r.round_name)}</li>`; }).join('');
[...document.querySelectorAll('#nextlist li')].forEach(li => li.onclick = () => {
  const m = markers[li.dataset.id]; if (m) { map.setView(m.getLatLng(), Math.max(map.getZoom(), 4)); m.openPopup(); } });
document.getElementById('dl').onclick = () => {
  if (!(window._vis || []).length) { alert('No blocks in view: zoom in or choose a round first.'); return; }
  const fc = {type: 'FeatureCollection', features: (window._vis || []).map(l => l.feature)};
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(fc)], {type: 'application/geo+json'}));
  a.download = 'blocks_in_view.geojson'; a.click();
};
map.on('zoomend moveend', refresh);
refresh();

// ---- Dashboard: every round, linked to the map ----
const DCOLS = [['bid_deadline', 'Deadline'], ['days_to_deadline', 'Days left'], ['status', 'Status'], ['country', 'Country'],
  ['round_name', 'Round'], ['terrain', 'Terrain'], ['regime', 'Regime'], ['blocks_offered', 'Blocks offered'],
  ['blocks_awarded', 'Awarded'], ['block_outlines', 'Outlines on map'], ['last_verified', 'Checked'], ['source_url', 'Source']];
let dsort = {k: 'urgency_rank', dir: 1}, dsel = '', dshown = ROUNDS;
const dval = (r, k) => r[k] === null || r[k] === undefined || r[k] === '' ? null : r[k];
function dfilter() {
  const q = document.getElementById('dq').value.trim().toLowerCase(), st = document.getElementById('dstat').value,
        te = document.getElementById('dterr').value;
  return ROUNDS.filter(r => (!st || r.status === st) && (!te || r.terrain === te) &&
    (!q || ['round_id', 'country', 'round_name', 'authority', 'regime'].some(k => String(r[k] || '').toLowerCase().includes(q))));
}
function drender() {
  dshown = dfilter().slice().sort((a, b) => { const x = dval(a, dsort.k), y = dval(b, dsort.k);
    if (x === null && y === null) return 0; if (x === null) return 1; if (y === null) return -1;
    return (x < y ? -1 : x > y ? 1 : 0) * dsort.dir; });
  document.getElementById('dhead').innerHTML = DCOLS.map(([k, t]) =>
    `<th data-k="${k}" class="${dsort.k === k ? 's' + (dsort.dir < 0 ? ' desc' : '') : ''}">${t}</th>`).join('');
  [...document.querySelectorAll('#dhead th')].forEach(th => th.onclick = () => {
    dsort = {k: th.dataset.k, dir: dsort.k === th.dataset.k ? -dsort.dir : 1}; drender(); });
  document.getElementById('drows').innerHTML = dshown.map(r => `<tr data-id="${esc(r.round_id)}" class="${r.round_id === dsel ? 'sel' : ''}">` +
    DCOLS.map(([k]) => { const v = r[k];
      if (k === 'status') return `<td><span class="st" style="background:${COLORS[v] || '#888'}">${esc(v)}</span></td>`;
      if (k === 'days_to_deadline') return `<td class="${v !== null && v !== undefined && v >= 0 && v <= 30 && r.status === 'open' ? 'soon' : ''}">${v ?? ''}</td>`;
      if (k === 'source_url') return `<td>${v ? links(v) : ''}</td>`;
      return `<td>${fmt(v ?? '')}</td>`; }).join('') + '</tr>').join('');
  [...document.querySelectorAll('#drows tr')].forEach(tr => tr.onclick = ev => {
    if (ev.target.tagName === 'A') return; dselect(tr.dataset.id, false); });
  const st = {}; ROUNDS.forEach(r => st[r.status] = (st[r.status] || 0) + 1);
  const soon = ROUNDS.filter(r => r.status === 'open' && r.days_to_deadline !== null && r.days_to_deadline >= 0 && r.days_to_deadline <= 30).length;
  document.getElementById('kpis').innerHTML = `<span><span class="n">${dshown.length}</span> of ${ROUNDS.length} rounds</span>`
    + `<span><span class="n">${st.open || 0}</span> open</span><span><span class="n" style="color:#b00020">${soon}</span> closing within 30 days</span>`
    + `<span><span class="n">${st.announced || 0}</span> announced</span>`;
  const only = document.getElementById('donly').checked, keep = new Set(dshown.map(r => r.round_id));
  Object.entries(markers).forEach(([id, m]) => { const on = !only || keep.has(id);
    if (on && !points.hasLayer(m)) points.addLayer(m); if (!on && points.hasLayer(m)) points.removeLayer(m); });
}
function dselect(id, fromMap) {
  dsel = id; if (typeof saveHash === 'function') saveHash();
  document.querySelectorAll('#drows tr.sel').forEach(tr => tr.classList.remove('sel'));
  const tr = document.querySelector(`#drows tr[data-id="${CSS.escape(id)}"]`);
  if (tr) { tr.classList.add('sel'); if (fromMap) tr.scrollIntoView({block: 'nearest'}); }
  const m = markers[id];
  if (!fromMap && m) { if (!points.hasLayer(m)) points.addLayer(m); map.setView(m.getLatLng(), Math.max(map.getZoom(), 5)); m.openPopup(); }
}
Object.entries(markers).forEach(([id, m]) => m.on('click', () => {
  if (document.body.classList.contains('dclosed')) document.getElementById('dtoggle').click(); dselect(id, true); }));
[...new Set(ROUNDS.map(r => r.status))].sort().forEach(s => document.getElementById('dstat').insertAdjacentHTML('beforeend', `<option>${esc(s)}</option>`));
[...new Set(ROUNDS.map(r => r.terrain).filter(Boolean))].sort().forEach(s => document.getElementById('dterr').insertAdjacentHTML('beforeend', `<option>${esc(s)}</option>`));
['dq', 'dstat', 'dterr', 'donly'].forEach(id => document.getElementById(id).addEventListener('input', drender));
document.getElementById('dtoggle').onclick = () => { const c = document.body.classList.toggle('dclosed');
  document.getElementById('dtoggle').textContent = c ? 'Show table' : 'Hide table'; setTimeout(() => map.invalidateSize(), 50); };
document.getElementById('dcsv').onclick = () => {
  const q = v => '"' + String(v ?? '').replace(/"/g, '""') + '"';
  const keys = ['round_id', ...DCOLS.map(c => c[0]).filter(k => k !== 'round_id'), 'authority', 'notes'];
  const csv = [keys.join(','), ...dshown.map(r => keys.map(k => q(r[k])).join(','))].join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv'}));
  a.download = 'licensing_rounds.csv'; a.click(); };
if (location.hash.length > 1 && markers[decodeURIComponent(location.hash.slice(1))]) setTimeout(() => dselect(decodeURIComponent(location.hash.slice(1)), false), 300);
drender();

// ---- Context layers: awarded licences, wells, pipelines, facilities, fields (official open data) ----
const KIND_LABEL = {licences: 'Awarded licences / leases', wells: 'Wells (by status)', pipelines: 'Pipelines (existing and planned)',
                    facilities: 'Facilities / platforms', fields: 'Oil and gas fields'};
const KIND_MINZOOM = {licences: 3, wells: 6, pipelines: 3, facilities: 5, fields: 3};
const GROUP_COLORS = __GROUP_COLORS__;
const ctx = {}, ctxLoaded = new Set(), ctxLoading = new Set(), ctxOn = new Set();
Object.keys(KIND_LABEL).forEach(k => ctx[k] = L.layerGroup());
function ctxPopup(p, lid) {
  const e = LAYER_INDEX[lid] || {};
  const main = ['feature_name','feature_status','status_group','operator','country','kind','feature_url','feature_url_kind',
                'source','source_layer','retrieved','layer_id'];
  const rest = Object.fromEntries(Object.entries(p).filter(([k]) => !main.includes(k)));
  const btn = p.feature_url ? `<a class="btn" href="${esc(p.feature_url)}" target="_blank" rel="noopener">${
      p.feature_url_kind === 'regulator page' ? 'Open regulator page' : p.feature_url_kind === 'source cited by OGIM'
      ? 'Open the source OGIM cites' : p.feature_url_kind === 'OpenStreetMap feature' ? 'Open in OpenStreetMap'
      : p.feature_url_kind === 'GEM wiki page' ? 'Open the GEM wiki page'
      : 'Open official service record'}</a>` : '';
  const note = s => `<p style="background:#fff3cd;padding:3px 5px;margin:2px 0 4px">${s}</p>`;
  const compiled = e.official !== false ? '' : p.osm_id ? note(`<b>Community-mapped, not official.</b> From OpenStreetMap
      (&copy; OpenStreetMap contributors, ODbL 1.0); position and attributes are as mapped by volunteers. Check before relying on it.`)
    : p.gem_release ? note(`<b>Compiled, not official.</b> From Global Energy Monitor, ${esc(p.gem_release)} release
      (CC BY 4.0), researched from company, government and press sources and documented on the GEM wiki. Check before relying on it.`)
    : p.well_count ? note(`<b>Summary, not official.</b> Count of wells in this ${esc(p.cell_deg)}&deg; cell, from OGIM v3.1
      (EDF / MethaneSAT, CC BY 4.0); individual wells are left out for size. Sources: ${esc(p.ogim_source || 'not given')}.`)
    : note(`<b>Compiled, not official.</b> From OGIM v3.1 (EDF / MethaneSAT, CC BY 4.0), which compiles public sources;
      original source: ${esc(p.ogim_source || 'not given')}${p.SRC_DATE ? ' (' + esc(p.SRC_DATE) + ')' : ''}. Check the original before relying on it.`);
  return `<div class="pop"><h3>${esc(p.feature_name || '(no name in source)')}</h3>${compiled}${btn}<table>${rows({
      status: p.feature_status, status_group: p.status_group, operator: p.operator, country: p.country,
      layer: e.title || lid, source: p.source, retrieved: p.retrieved})}</table>
    <details><summary>All ${Object.keys(rest).length} fields from the source table</summary><table>${rows(rest)}</table></details>
    <div style="color:#666;margin-top:3px">Status group is a colour key derived from the source status; the source status is authoritative.</div></div>`;
}
function ctxStyle(kind, p, official) {
  const c = GROUP_COLORS[p.status_group] || '#6baed6';
  // compiled (non-official) areas are drawn with a dashed outline
  if (kind === 'licences') return {color: c, weight: 1, fillColor: c, fillOpacity: 0.12, dashArray: official ? null : '5 3'};
  if (kind === 'fields') return {color: c, weight: 1, fillColor: c, fillOpacity: official ? 0.35 : 0.2, dashArray: official ? null : '5 3'};
  if (p.well_count) {                 // well-density summary cell
    const t = Math.min(1, Math.log10(p.well_count) / 4);
    return {color: '#555', weight: 0.3, fillColor: '#4a1486', fillOpacity: 0.08 + 0.6 * t};
  }
  if (kind === 'pipelines') return {color: c, weight: 1.6, dashArray: p.status_group === 'planned / under construction' ? '6 4'
    : p.status_group === 'out of service / abandoned / removed' ? '2 4' : null};
  return {};
}
async function fetchLayer(lid) {
  const e = LAYER_INDEX[lid], r = await fetch(LAYERS_BASE + encodeURIComponent(e.file || lid + '.geojson.gz'));
  if (!r.ok) throw new Error(r.status);
  const txt = (e.file || '').endsWith('.gz') && typeof DecompressionStream !== 'undefined'
    ? await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).text() : await r.text();
  return JSON.parse(txt);
}
// What is in the current view, per layer, from EXTENT_INDEX.json (feature counts per 1-degree cell)
let EXT = null;
const ctxLayerOff = new Set();
function layerInView(lid) {
  const e = LAYER_INDEX[lid]; if (!e || !e.bbox) return 0;
  const v = map.getBounds();
  if (!v.intersects(L.latLngBounds([e.bbox[1], e.bbox[0]], [e.bbox[3], e.bbox[2]]))) return 0;
  if (!EXT) return e.n;                                   // no extent index: the layer extent overlaps the view
  const cells = EXT.layers[lid]; if (!cells) return 0;
  const d = EXT.cell_deg, w = Math.floor(v.getWest() / d), east = Math.floor(v.getEast() / d),
        s = Math.floor(v.getSouth() / d), n = Math.floor(v.getNorth() / d);
  let t = 0;
  for (const [ix, iy, c] of cells) if (iy >= s && iy <= n && ((ix >= w && ix <= east) || (ix + 360 / d >= w && ix + 360 / d <= east) || (ix - 360 / d >= w && ix - 360 / d <= east))) t += c;
  return t;
}
function ctxCandidates(kind) {
  const compiledOn = document.getElementById('ctxcompiled').checked;
  return Object.entries(LAYER_INDEX).filter(([lid, e]) => e.kind === kind && (e.official !== false || compiledOn))
    .map(([lid, e]) => [lid, layerInView(lid)]).filter(([lid, n]) => n > 0).sort((a, b) => b[1] - a[1]);
}
function ctxWanted(kind) {
  if (!ctxOn.has(kind) || map.getZoom() < KIND_MINZOOM[kind]) return [];
  return ctxCandidates(kind).map(([lid]) => lid).filter(lid => !ctxLayerOff.has(lid));
}
function ctxRefresh() {
  Object.keys(KIND_LABEL).forEach(kind => {
    const show = ctxOn.has(kind) && map.getZoom() >= KIND_MINZOOM[kind];
    if (show && !map.hasLayer(ctx[kind])) map.addLayer(ctx[kind]);
    if (!show && map.hasLayer(ctx[kind])) map.removeLayer(ctx[kind]);
    ctxWanted(kind).filter(lid => !ctxLoaded.has(lid) && !ctxLoading.has(lid)).forEach(lid => {
      ctxLoading.add(lid); ctxNote(`Loading ${LAYER_INDEX[lid].title}...`);
      fetchLayer(lid).then(fc => {
        const off = LAYER_INDEX[lid].official !== false, grp = L.geoJSON(fc, {smoothFactor: 0, style: f => ctxStyle(kind, f.properties, off),
          pointToLayer: (f, ll) => L.circleMarker(ll, {radius: kind === 'wells' ? 3 : 4, weight: kind === 'facilities' ? 1.5 : off ? 0.5 : 1,
            color: kind === 'facilities' ? '#000' : off ? '#fff' : '#333', fillColor: GROUP_COLORS[f.properties.status_group] || '#6baed6', fillOpacity: 0.9}),
          onEachFeature: (f, l) => { l.bindPopup(() => ctxPopup(f.properties, lid), {maxWidth: 440});
            l.bindTooltip(`${esc(f.properties.feature_name)} (${esc(f.properties.feature_status || 'no status')})${off ? '' : ' - compiled, not official'}`); }});
        grp.lid = lid; opApply(grp); if (ctxLayerOff.has(lid)) grp.remove(); else ctx[kind].addLayer(grp);
        ctxLoaded.add(lid); ctxNote();
      }).catch(err => { ctxLoaded.add(lid); ctxNote(`Could not load ${lid} (${err}). Open the page from the project website or check your connection.`); })
        .finally(() => ctxLoading.delete(lid));
    });
  });
  tocRender();
}
function setLayerOn(lid, on) {
  on ? ctxLayerOff.delete(lid) : ctxLayerOff.add(lid);
  const kind = LAYER_INDEX[lid].kind;
  Object.values(ctx).forEach(g => g.eachLayer(l => { if (l.lid === lid && !on) { g.removeLayer(l); ctxLoaded.delete(lid); } }));
  ctxRefresh();
}
// Table of contents for the current view: each kind with what it has here, and each layer with features here
function tocRender() {
  const z = map.getZoom(), parts = [], summary = [];
  Object.entries(KIND_LABEL).forEach(([k, lab]) => {
    const cand = ctxCandidates(k);
    const real = cand.filter(([lid]) => !LAYER_INDEX[lid].summary), feat = real.reduce((s, [, n]) => s + n, 0);
    const cells = cand.filter(([lid]) => LAYER_INDEX[lid].summary).reduce((s, [, n]) => s + n, 0);
    if (feat || cells) summary.push(`${lab.split(' (')[0]} ${feat ? '~' + feat.toLocaleString() : ''}${cells ? (feat ? ' + ' : '') + 'density cells' : ''}`);
    const on = ctxOn.has(k), none = !cand.length;
    let h = `<div class="tk${none ? ' none' : ''}"><label><input type="checkbox" data-k="${k}" ${on ? 'checked' : ''} ${none && !on ? 'disabled' : ''}> <b>${esc(lab)}</b>
      <span class="cnt">${none ? '- nothing in this view' : '- about ' + feat.toLocaleString() + ' here' + (cells ? ', plus well-density cells' : '') + ' from ' + cand.length + (cand.length > 1 ? ' sources' : ' source')}</span></label>${
      on && !none && z < KIND_MINZOOM[k] ? `<span class="z">zoom in to level ${KIND_MINZOOM[k]} to draw (now ${z})</span>` : ''}</div>`;
    if (on) h += cand.map(([lid, n]) => { const e = LAYER_INDEX[lid];
      return `<label class="tl"><input type="checkbox" data-l="${esc(lid)}" ${ctxLayerOff.has(lid) ? '' : 'checked'} ${on ? '' : 'disabled'}> ${
        esc(e.title.replace(/\s*\(compiled: OGIM v3\.1, not official\)/, ' (OGIM)').replace(/\(OpenStreetMap, community-mapped, not official\)/, '(OpenStreetMap)')
          .replace(/\s*\(summary of OGIM v3\.1, not official\)/, ' (OGIM)').replace(/;?\s*(compiled, )?not official\)/, ')').replace(/Global Energy Monitor /, 'GEM '))} <span class="cnt">(${
        e.summary ? n.toLocaleString() + ' cells' : '~' + n.toLocaleString()})</span>${e.official === false ? '<span class="tag">not official</span>' : ''}</label>`; }).join('');
    parts.push(h);
  });
  document.getElementById('ctxkinds').innerHTML = parts.join('');
  document.getElementById('ctxview').innerHTML = summary.length
    ? '<b>In this view:</b> ' + esc(summary.join(' · ')) + '. Tick a kind to draw it and list its sources; untick a source to hide it.'
    : '<b>Nothing on file in this view.</b> Zoom out or pan to see what is available.';
  [...document.querySelectorAll('#ctxkinds input[data-k]')].forEach(cb => cb.onchange = () => {
    cb.checked ? ctxOn.add(cb.dataset.k) : ctxOn.delete(cb.dataset.k); ctxRefresh(); ctxNote(); });
  [...document.querySelectorAll('#ctxkinds input[data-l]')].forEach(cb => cb.onchange = () => setLayerOn(cb.dataset.l, cb.checked));
}
function ctxNote(msg) {
  document.getElementById('ctxnote').innerHTML = (msg ? `<b>${esc(msg)}</b><br>` : '')
    + [...ctxOn].map(k => { const n = {};
        ctxWanted(k).forEach(lid => Object.entries(LAYER_INDEX[lid].status_groups || {}).forEach(([g, v]) => n[g] = (n[g] || 0) + v));
        return Object.keys(n).length ? `<div style="margin-top:3px"><b>${esc(KIND_LABEL[k])}</b> colours: ` + Object.entries(n).sort((a, b) => b[1] - a[1]).map(([g]) =>
          `<span class="sw" style="background:${GROUP_COLORS[g] || '#6baed6'}"></span>${esc(g)}`).join(' ') + '</div>' : ''; }).join('')
    + '<div style="margin-top:3px;color:#666">Counts are approximate (per 1° cell). Official layers come from each regulator or EMODnet and link to the official record; '
    + 'sources marked "not official" (OGIM, Global Energy Monitor, OpenStreetMap) fill gaps and are marked in every popup. '
    + 'The colour group is derived from the source status, which the popup shows and which is authoritative.</div>';
}
document.getElementById('ctxcompiled').onchange = ev => {
  if (!ev.target.checked) Object.values(ctx).forEach(g => g.eachLayer(l => { if (l.lid && LAYER_INDEX[l.lid].official === false) {
    g.removeLayer(l); ctxLoaded.delete(l.lid); } }));
  ctxRefresh(); ctxNote(); };
// Operator search: OPERATORS.json lists, per operator or licence holder, the layers naming it with counts and extent
let OPS = null, OPSEL = null, OPLAB = '', OPKEY = '';
function opApply(grp) {
  const one = g => g.eachLayer(l => { if (!l.feature) return;
    if (OPSEL && OPSEL.has(String(l.feature.properties.operator || '').trim())) {
      l.setStyle({color: '#e7298a', weight: l.feature.geometry.type.includes('Point') ? 2.5 : 3, opacity: 1}); if (l.bringToFront) l.bringToFront(); }
    else g.resetStyle(l); });
  if (grp) return one(grp);
  Object.values(ctx).forEach(k => k.eachLayer(g => g.eachLayer && g.resetStyle && one(g)));
}
function opShow(q) {
  const box = document.getElementById('opres');
  if (!OPS) { box.innerHTML = 'Loading the list of operators...'; return; }
  q = q.trim().toLowerCase();
  if (q.length < 2) { box.innerHTML = OPSEL ? `Highlighted: <b>${esc(OPLAB)}</b> <a href="#" id="opclear">clear</a>` : ''; 
    const c = document.getElementById('opclear'); if (c) c.onclick = ev => { ev.preventDefault(); OPSEL = null; OPKEY = ''; opApply(); opShow(''); saveHash(); }; return; }
  const all = Object.entries(OPS).filter(([n]) => n.toLowerCase().includes(q))
    .map(([n, a]) => [n, a, a.reduce((s, x) => s + x[1], 0)]).sort((a, b) => b[2] - a[2]), hits = all.slice(0, 12);
  const allBtn = all.length > 1 ? `<button data-all="1"><b>All ${all.length} names containing "${esc(q)}"</b> <span class="cnt">(${
    all.reduce((s, x) => s + x[2], 0).toLocaleString()} features)</span></button>` : '';
  box.innerHTML = hits.length ? allBtn + hits.map(([n, a, t], i) => `<button data-i="${i}">${esc(n)} <span class="cnt">(${t.toLocaleString()} in ${a.length} ${a.length > 1 ? 'layers' : 'layer'})</span></button>`).join('')
    : 'No operator or licence holder by that name in the layers. Names are as each source writes them; try part of the name.';
  [...box.querySelectorAll('button')].forEach(b => b.onclick = () => b.dataset.all
    ? opSelect(all.map(x => x[0]), `all names containing "${q}"`, 'q:' + q) : opSelect([hits[+b.dataset.i][0]], null, hits[+b.dataset.i][0]));
}
function opSelect(names, label, key, fit = true) {
  OPSEL = new Set(names); OPLAB = label || names[0]; OPKEY = key || names[0]; const a = names.flatMap(n => OPS[n]); let bb = null;
  a.forEach(([lid, n, b]) => { const e = LAYER_INDEX[lid]; if (!e) return;
    if (e.official === false) document.getElementById('ctxcompiled').checked = true;
    ctxOn.add(e.kind); ctxLayerOff.delete(lid);
    const lb = L.latLngBounds([b[1], b[0]], [b[3], b[2]]); bb = bb ? bb.extend(lb) : lb; });
  // Show only the sources that name this operator, for the kinds it appears in; the others can be ticked back on.
  const mine = new Set(a.map(x => x[0])), kinds = new Set([...mine].map(l => (LAYER_INDEX[l] || {}).kind));
  Object.entries(LAYER_INDEX).forEach(([lid, e]) => { if (kinds.has(e.kind) && !mine.has(lid) && !ctxLayerOff.has(lid)) {
    ctxLayerOff.add(lid); Object.values(ctx).forEach(g => g.eachLayer(l => { if (l.lid === lid) { g.removeLayer(l); ctxLoaded.delete(lid); } })); } });
  if (bb && fit) map.fitBounds(bb.pad(0.1), {maxZoom: 9});
  document.getElementById('opq').value = '';
  opApply(); ctxRefresh(); ctxNote(`Highlighted in pink: ${OPLAB}. Only the sources naming it are shown; tick others to add them. Wells draw from zoom 6.`); opShow(''); saveHash();
}
document.getElementById('opq').addEventListener('focus', () => { if (OPS) return;
  fetch(LAYERS_BASE + 'OPERATORS.json').then(r => r.ok ? r.json() : Promise.reject(r.status))
    .then(j => { OPS = j; opShow(document.getElementById('opq').value); })
    .catch(err => document.getElementById('opres').innerHTML = `Could not load the list of operators (${esc(String(err))}).`); });
document.getElementById('opq').addEventListener('input', ev => opShow(ev.target.value));
fetch(LAYERS_BASE + 'EXTENT_INDEX.json').then(r => r.ok ? r.json() : null).then(j => { EXT = j; ctxRefresh(); }).catch(() => ctxRefresh());
ctxNote(); tocRender();
map.on('zoomend moveend', ctxRefresh);
// Shareable links: the address keeps the view, the kinds drawn, the compiled-data switch and the operator
// highlighted, e.g. #map=6/58.500/3.000&show=licences,pipelines&op=Equinor%20Energy%20AS
function stateHash() {
  const c = map.getCenter(), p = new URLSearchParams();
  p.set('map', [map.getZoom(), c.lat.toFixed(3), c.lng.toFixed(3)].join('/'));
  if (ctxOn.size) p.set('show', [...ctxOn].join(','));
  if (!document.getElementById('ctxcompiled').checked) p.set('compiled', '0');
  if (OPSEL && OPKEY) p.set('op', OPKEY);
  if (dsel) p.set('round', dsel);
  return '#' + p.toString().replace(/%2F/g, '/').replace(/%2C/g, ',');
}
var hashT = null, hashReady = false;
function saveHash() { if (!hashReady) return; clearTimeout(hashT);
  hashT = setTimeout(() => { try { history.replaceState(null, '', stateHash()); } catch (e) {} }, 300); }
map.on('moveend', saveHash);
document.getElementById('ctxbox').addEventListener('change', saveHash);
document.getElementById('share').onclick = () => { saveHash(); const btn = document.getElementById('share');
  const url = location.href.split('#')[0] + stateHash(), done = () => { btn.textContent = 'Link copied'; setTimeout(() => btn.textContent = 'Copy link to this view', 2000); };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, () => window.prompt('Copy this link:', url));
  else window.prompt('Copy this link:', url); };
(function restoreHash() {
  const h = location.hash.slice(1);
  if (!h.includes('=')) { hashReady = true; return; }          // '#ROUND-ID' links are handled above
  const p = new URLSearchParams(h), m = (p.get('map') || '').split('/').map(Number);
  const hasView = m.length === 3 && m.every(Number.isFinite);
  if (hasView) map.setView([m[1], m[2]], m[0]);
  (p.get('show') || '').split(',').filter(k => k in KIND_MINZOOM).forEach(k => ctxOn.add(k));
  if (p.get('compiled') === '0') document.getElementById('ctxcompiled').checked = false;
  ctxRefresh(); hashReady = true;
  const rid = p.get('round');
  if (rid && markers[rid]) setTimeout(() => { if (hasView) { dselect(rid, true); const mk = markers[rid];
    if (!points.hasLayer(mk)) points.addLayer(mk); mk.openPopup(); } else dselect(rid, false); }, 300);
  const op = p.get('op'); if (!op) return;
  fetch(LAYERS_BASE + 'OPERATORS.json').then(r => r.ok ? r.json() : Promise.reject(r.status)).then(j => { OPS = j;
    const q = op.startsWith('q:') ? op.slice(2).toLowerCase() : null;
    const names = q ? Object.keys(OPS).filter(n => n.toLowerCase().includes(q)) : (OPS[op] ? [op] : []);
    if (names.length) opSelect(names, q ? `all names containing "${op.slice(2)}"` : op, op, !hasView);
  }).catch(() => {});
})();
</script></body></html>
"""
