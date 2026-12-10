"""Context layers from official open data: awarded licences, wells and pipelines.

Each entry of ``data/layer_feeds.json`` names one official layer (an ArcGIS REST layer or a
WFS feature type) and which of its fields hold the feature's name, status, operator and
link. ``fetch_layers`` downloads every layer, keeps **all** the source attributes, adds a
few common columns and writes ``<out_dir>/<layer_id>.geojson.gz`` plus ``INDEX.json``.

Common columns added to every feature:

* ``layer_id``, ``country`` (ISO3), ``kind`` (licences, wells, pipelines, facilities, fields)
* ``feature_name``, ``feature_status``, ``operator`` - copied from the source fields named in
  the feed; blank when the source has no such field (never guessed)
* ``status_group`` - a coarse group used only for map colours, derived from
  ``feature_status`` by the keyword rules in ``STATUS_GROUPS`` (the original status is kept)
* ``feature_url`` - the regulator's own page for the feature when the source gives one
  (a field, or a URL template that the feed documents); otherwise a link that asks the
  official service for this one feature, so every feature has a link to its official record
* ``feature_url_kind`` - "regulator page" or "official service record"
* ``source``, ``source_layer``, ``retrieved``

Coverage is limited to jurisdictions that publish these layers openly; ``coverage()`` says
which countries and kinds are covered. Nothing is filled in for other countries.
"""
from __future__ import annotations

import json
import pathlib
import re
import urllib.parse

import pandas as pd

KINDS = ("licences", "wells", "pipelines", "facilities", "fields")

# Keyword rules for map colours only, checked in order on the lower-cased source status.
STATUS_GROUPS = {
    "wells": [("suspended", r"suspend|shut.?in|closed.?in|temporar|fechad"),
              ("plugged & abandoned", r"p\s*&\s*a|plugged|abandon|arrasad|decom"),
              ("producing / injecting / active", r"produc|produz|inject|injet|online|on stream|observ|^active|operational"),
              ("drilling / planned", r"drilling|perfura|constructing|spud|planned|permit|approved|location|proposed|projet"),
              ("completed / other final", r"complet|conclu|constructed|closed|drilled|junked|dry|seco|present|side.?track|never be drilled")],
    "pipelines": [("out of service / abandoned / removed",
                   r"abandon|remov|decommission|out of service|not in use|disused|left in place|idle|cancel|retired|mothball"),
                  ("planned / under construction",
                   r"plan|propos|approved|consent|construct|pre.?commission|install|develop|future|project|applic"),
                  ("in service", r"operat|in service|active|production|commission|in use")],
    "licences": [("expired / relinquished", r"expir|relinq|surrender|terminat|inactive|revoked|cancel"),
                 ("application", r"appl|pending|offer"),
                 ("open for application", r"^open\b|available for"),
                 ("active", r"activ|current|granted|extant|production|exploration|valid|force|effective|extended|contract|produ")],
    "facilities": [("removed / abandoned", r"remov|abandon|decommission|disused|disposal"),
                   ("shut down / laid up", r"shut|laid up|idle|suspend|out of service|closed down|mothball|retired"),
                   ("planned / installation", r"plan|propos|install|construct|develop|future"),
                   ("in service", r"in service|operat|active|production|use|producing")],
    "fields": [("ceased / suspended", r"cease|shut|abandon|decommission|devolu|relinq|suspend|post.?cop|mothball"),
               ("development / approved", r"develop|desenvolv|approv|pdo|fdp|planned|sanction|construct"),
               ("producing", r"produc|produ[cç]|^operating$"),
               ("discovery / other", r".+")],
}


LINE_TOLERANCE_DEG = 1e-5   # about 1.1 m north-south, less east-west

# Map colour per status group (web map, QGIS styles, MapServer mapfile, ArcGIS symbology).
GROUP_COLORS = {
    'producing / injecting / active': '#1a9850',
    'drilling / planned': '#7b3294',
    'suspended': '#fdae61',
    'plugged & abandoned': '#555555',
    'completed / other final': '#4575b4',
    'in service': '#08519c',
    'planned / under construction': '#c51b8a',
    'out of service / abandoned / removed': '#999999',
    'active': '#238b45',
    'application': '#fd8d3c',
    'open for application': '#e7298a',
    'expired / relinquished': '#bdbdbd',
    'removed / abandoned': '#999999',
    'shut down / laid up': '#fdae61',
    'planned / installation': '#c51b8a',
    'producing': '#d7301f',
    'development / approved': '#fc8d59',
    'ceased / suspended': '#999999',
    'discovery / other': '#fdcc8a',
    'status not given': '#6baed6',
    'other (see source status)': '#6baed6',
}


def _feeds():
    from importlib import resources
    return json.loads(resources.files("bidrounds").joinpath("data/layer_feeds.json").read_text())


def status_group(kind: str, status) -> str:
    s = "" if status is None or (isinstance(status, float) and pd.isna(status)) else str(status).lower()
    if not s:
        return "status not given"
    for group, pattern in STATUS_GROUPS.get(kind, []):
        if re.search(pattern, s):
            return group
    return "other (see source status)"


def _record_url(feed: dict, props: dict) -> str:
    """Link asking the official service for this one feature (HTML page for ArcGIS REST)."""
    oid = feed.get("oid_field", "OBJECTID")
    if props.get(oid) is None or feed.get("type") in ("ogim", "overpass", "gem"):
        return ""
    if feed.get("type", "arcgis_rest") == "arcgis_rest":
        q = urllib.parse.urlencode({"where": f"{oid}={props[oid]}", "outFields": "*", "f": "html"})
        return f"{feed['url'].rstrip('/')}/query?{q}"
    base, _, _ = feed["url"].partition("?")
    # a WFS feature id looks like "typename.123"; a plain value is an attribute, so filter on it
    sel = {"featureID": props[oid]} if oid == "id" and "." in str(props[oid]) else {"cql_filter": f"{oid}='{props[oid]}'"}
    q = urllib.parse.urlencode({"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                                "typeNames": feed["type_name"], "outputFormat": "application/json", **sel})
    return f"{base}?{q}"


def _download_bytes(url: str) -> bytes:
    from .blocks import _download
    return _download(url)


def _download_layer(feed: dict, opener=None):
    from .blocks import arcgis_rest_query, _from_file
    kind = feed.get("type", "arcgis_rest")
    if kind == "arcgis_rest":
        g = arcgis_rest_query(feed["url"], feed.get("where", "1=1"),
                              page_size=feed.get("page_size", 1000), opener=opener,
                              page_by_oid=feed.get("page_by_oid"))
    elif kind == "wfs":
        # Page through the service (startIndex/count) so a server-side feature limit can
        # never truncate a layer silently.
        base, _, _ = feed["url"].partition("?")
        page, start, frames = feed.get("page_size", 10000), 0, []
        common = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": feed["type_name"]}
        expected = None
        if opener is None:                         # how many features the service says it has
            try:
                hits = _download_bytes(f"{base}?{urllib.parse.urlencode({**common, 'resultType': 'hits'})}")
                m = re.search(rb'numberMatched="(\d+)"', hits)
                expected = int(m.group(1)) if m else None
            except Exception:
                expected = None
        while True:
            params = {**common, "outputFormat": "application/json", "srsName": "EPSG:4326",
                      "count": page, "startIndex": start}
            if feed.get("sort_by"):
                params["sortBy"] = feed["sort_by"]
            try:
                part = _from_file({"url": f"{base}?{urllib.parse.urlencode(params)}"}, opener)
            except Exception:
                if start:
                    raise
                # some servers refuse paging on layers without a primary key: one request instead,
                # checked below against the service's own feature count
                q = urllib.parse.urlencode({**common, "outputFormat": "application/json", "srsName": "EPSG:4326"})
                part = _from_file({"url": f"{base}?{q}"}, opener)
                page = len(part) + 1                    # stop after this request
            if part.crs is None:
                part = part.set_crs("EPSG:4326")
            if len(part):
                frames.append(part.to_crs("EPSG:4326"))
            if len(part) < page:
                break
            start += len(part)
        gpd = __import__("geopandas")
        g = pd.concat(frames, ignore_index=True) if frames else gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
        g = gpd.GeoDataFrame(g, geometry="geometry", crs="EPSG:4326")
        if expected is not None and len(g) < expected:
            raise RuntimeError(f"incomplete download: {len(g)} of {expected} features")
    elif kind == "ogim":
        g = _read_ogim(feed)
    elif kind == "gem":
        g = _read_gem(feed)
    elif kind == "overpass":
        g = _read_overpass(feed, opener=opener)
    else:
        raise ValueError(f"unknown layer feed type {kind!r}")
    for col, values in (feed.get("exclude") or {}).items():     # e.g. countries covered by a national feed
        if col in g:
            g = g[~g[col].astype(str).isin(values)]
    return g.reset_index(drop=True)


OGIM_ENV = "OGIM_GPKG"   # path of a local copy of the OGIM GeoPackage (3.8 GB); see _read_ogim
OGIM_KEEP = ["OGIM_ID", "COUNTRY", "STATE_PROV", "ON_OFFSHORE", "NAME", "FAC_NAME", "FAC_ID", "FAC_TYPE",
             "FAC_STATUS", "OGIM_STATUS", "OPERATOR", "RESERVOIR_TYPE", "COMMODITY", "INSTALL_DATE",
             "AREA_KM2", "PIPE_DIAMETER_MM", "PIPE_LENGTH_KM", "SRC_REF_ID", "SRC_DATE", "AGGREGATE_QUALITY_SCORE"]


class SourceUnavailable(RuntimeError):
    """A static source whose file is not present here: the previous layer file is kept."""


def ogim_countries() -> dict:
    from importlib import resources
    return json.loads(resources.files("bidrounds").joinpath("data/ogim_countries.json").read_text())


def _read_ogim(feed: dict, path: str | None = None):
    """Features from the Oil and Gas Infrastructure Mapping database (OGIM, EDF / MethaneSAT,
    CC BY 4.0), a compiled global dataset, used only for countries without an official open
    layer. OGIM is a fixed, versioned release, so it is read from a local copy named by the
    OGIM_GPKG environment variable (download: the feed's url) rather than fetched every week.

    Feed keys: ogim_layers (tables of the GeoPackage), where (OGR SQL on the table),
    exclude_countries (ISO3 codes with an official layer of this kind: a feature is dropped
    when all its countries are listed), exclude_offshore_countries (the same, for official layers
    that cover only the offshore), exclude_where (pandas query on the table, optional)."""
    import os
    import pyogrio
    import shapely
    gpd = __import__("geopandas")
    path = path or os.environ.get(OGIM_ENV)
    if not path or not os.path.exists(path):
        raise SourceUnavailable(f"static release; set {OGIM_ENV} to a local copy of {feed['url']} to re-extract")
    iso = ogim_countries()
    cat = pyogrio.read_dataframe(path, layer="Data_Catalog", read_geometry=False)
    cat = {str(r.SRC_ID): (r.SRC_NAME, r.SRC_URL, r.SRC_TYPE) for r in cat.itertuples()}
    frames = []
    keep = feed.get("ogim_columns") or OGIM_KEEP
    for table in feed["ogim_layers"]:
        cols = [c for c in keep if c in pyogrio.read_info(path, layer=table)["fields"]]
        g = pyogrio.read_dataframe(path, layer=table, columns=cols, where=feed.get("where"))
        if not len(g):
            continue
        g["ogim_table"] = table
        frames.append(g)
    if not frames:
        return gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
    g = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), geometry="geometry", crs=frames[0].crs).to_crs("EPSG:4326")
    g["geometry"] = shapely.force_2d(g.geometry.values)
    g["ISO3"] = [", ".join(iso.get(x.strip(), x.strip()) for x in str(v).split(",")) for v in g["COUNTRY"]]
    excl = set(feed.get("exclude_countries") or [])
    if excl:
        g = g[[not set(x.split(", ")) <= excl for x in g["ISO3"]]]
    off = set(feed.get("exclude_offshore_countries") or [])
    if off:                                   # official layer covers these countries offshore only
        is_off = g["ON_OFFSHORE"].fillna("").str.upper().str.contains("OFFSHORE")
        g = g[~(is_off & pd.Series([set(x.split(", ")) <= off for x in g["ISO3"]], index=g.index))]
    if feed.get("exclude_where"):
        g = g.drop(g.query(feed["exclude_where"], engine="python").index)
    for c in ("OGIM_STATUS", "FAC_STATUS"):                  # "N/A" means the source gave none
        if c in g:
            g[c] = g[c].mask(g[c].isin(["N/A", "NOT AVAILABLE"]))
    # OGIM's harmonised status where it has one, else the status as the source gave it
    g["status_ogim"] = g.get("OGIM_STATUS", pd.Series(None, index=g.index)).fillna(
        g.get("FAC_STATUS", pd.Series(None, index=g.index)))
    if feed.get("grid_deg"):
        return _grid_summary(g, float(feed["grid_deg"]), cat)
    if feed.get("flare_years"):                # satellite flare sites: status from the latest year
        years = [c for c in g.columns if re.fullmatch(r"MMCF_\d{4}", c)]
        last = max(years)
        def flare_status(r):
            seen = [y for y in years if pd.notna(r[y]) and r[y] > 0]
            if pd.notna(r[last]) and r[last] > 0:
                v = r[last]
                return f"flaring detected in {last[5:]} ({v:,.0f} million cubic feet)" if v >= 10 else \
                    f"flaring detected in {last[5:]} ({v:.2g} million cubic feet)"
            return f"no flaring detected in {last[5:]}" + (f" (last seen {seen[-1][5:]})" if seen else "")
        g["status_ogim"] = [flare_status(r) for r in g.to_dict("records")]
        g["flare_group"] = ["in service" if t.startswith("flaring") else "other (see source status)" for t in g["status_ogim"]]
        for c in ("FAC_NAME", "FAC_TYPE", "OPERATOR"):
            g[c] = g[c].mask(g[c] == "N/A")
        g["flare_name"] = g["FAC_NAME"].fillna("Flare site " + g["FAC_ID"].astype(str))
    refs = [[x.strip() for x in str(v).split(",") if x.strip()] for v in g["SRC_REF_ID"]]
    g["ogim_source"] = ["; ".join(cat.get(r, (r,))[0] for r in rs) for rs in refs]
    g["ogim_source_type"] = ["; ".join(sorted({str(cat.get(r, ("", "", ""))[2]) for r in rs})) for rs in refs]
    g["ogim_source_url"] = [next((cat[r][1] for r in rs if r in cat and str(cat[r][1]).startswith("http")), "") for rs in refs]
    return g.reset_index(drop=True)


def _grid_summary(g, d: float, cat: dict):
    """Wells counted per d-degree cell (for well sets too large to ship one by one)."""
    import numpy as np
    from shapely.geometry import box
    gpd = __import__("geopandas")
    x, y = g.geometry.x.to_numpy(), g.geometry.y.to_numpy()
    g = g.assign(ix=np.floor(x / d).astype(int), iy=np.floor(y / d).astype(int))
    st = g["status_ogim"].fillna("STATUS NOT GIVEN").str.upper()
    g["st"] = np.select([st.str.contains("PRODUC|INJECT|ACTIVE|OPERAT"), st.str.contains("ABANDON|PLUG"),
                         st.str.contains("SHUT|INACTIVE|IDLE|SUSPEND|TEMPORAR")],
                        ["active", "abandoned", "inactive"], "other")
    rows = []
    for (ix, iy), c in g.groupby(["ix", "iy"]):
        n = c["st"].value_counts()
        refs = c["SRC_REF_ID"].astype(str).str.split(",").explode().str.strip().value_counts().index[:3]
        rows.append({"well_count": len(c), "cell_deg": d, "ISO3": c["ISO3"].mode().iat[0],
                     "STATE_PROV": "; ".join(c["STATE_PROV"].dropna().astype(str).value_counts().index[:3]),
                     "wells_active": int(n.get("active", 0)), "wells_inactive": int(n.get("inactive", 0)),
                     "wells_abandoned": int(n.get("abandoned", 0)), "wells_other": int(n.get("other", 0)),
                     "grid_name": f"{len(c):,} wells",
                     "grid_status": (f"{int(n.get('active', 0)):,} producing or injecting, "
                                     f"{int(n.get('inactive', 0)):,} shut in or inactive, "
                                     f"{int(n.get('abandoned', 0)):,} plugged or abandoned, {int(n.get('other', 0)):,} other"),
                     "ogim_source": "; ".join(dict.fromkeys(cat.get(r, (r,))[0] for r in refs))})
        rows[-1]["geometry"] = box(ix * d, iy * d, (ix + 1) * d, (iy + 1) * d)
    return gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326")


GEM_ENV = "GEM_DIR"   # folder holding the Global Energy Monitor downloads (see _read_gem)


def _read_gem(feed: dict, folder: str | None = None):
    """Features from Global Energy Monitor trackers (CC BY 4.0), downloaded through GEM's form
    (name and email), so read from a local folder named by GEM_DIR. Feed keys: gem_file (glob
    under the folder), gem_sheet (for the extraction tracker's .xlsx: points from Latitude and
    Longitude, outlines from 'Field outline (WKT)'), country_column, exclude_status, and
    exclude_countries / exclude_offshore_countries as for OGIM."""
    import os
    import pathlib
    import pyogrio
    import shapely
    from shapely import wkt
    from shapely.geometry import Point
    gpd = __import__("geopandas")
    folder = folder or os.environ.get(GEM_ENV)
    files = sorted(pathlib.Path(folder).rglob(feed["gem_file"])) if folder else []
    files = [f for f in files if "__MACOSX" not in f.parts]
    if not files:
        raise SourceUnavailable(f"downloaded through a form; set {GEM_ENV} to a folder with {feed['gem_file']} ({feed['url']})")
    path = files[-1]
    if path.suffix == ".xlsx":
        d = pd.read_excel(path, sheet_name=feed["gem_sheet"])
        def geom(r):
            w = r.get("Field outline (WKT)")
            if isinstance(w, str) and w.strip():
                try:
                    return wkt.loads(w)
                except Exception:
                    pass
            if pd.notna(r.get("Latitude")) and pd.notna(r.get("Longitude")):
                return Point(float(r["Longitude"]), float(r["Latitude"]))
            return None
        g = gpd.GeoDataFrame(d, geometry=[geom(r) for r in d.to_dict("records")], crs="EPSG:4326")
    else:
        g = pyogrio.read_dataframe(path).to_crs("EPSG:4326")
        g["geometry"] = shapely.force_2d(g.geometry.values)
    g.columns = [str(c) for c in g.columns]
    iso = json.loads(__import__("importlib").resources.files("bidrounds").joinpath("data/gem_countries.json").read_text())
    col = feed.get("country_column", "CountriesOrAreas")
    g["ISO3"] = [", ".join(dict.fromkeys(iso.get(x.strip(), x.strip()) for x in str(v).replace(";", ",").split(",")
                                         if x.strip() and x.strip() != "nan")) for v in g[col]]
    g["ISO3"] = [", ".join(dict.fromkeys(y for x in v.split(", ") for y in x.split(", "))) for v in g["ISO3"]]
    if feed.get("exclude_status"):
        g = g[~g["Status"].astype(str).str.lower().isin(feed["exclude_status"])]
    excl, off = set(feed.get("exclude_countries") or []), set(feed.get("exclude_offshore_countries") or [])
    sets = pd.Series([set(x.split(", ")) for x in g["ISO3"]], index=g.index)
    keep = ~sets.map(lambda s: bool(excl) and s <= excl)
    if off:
        oc = next((c for c in ("Onshore/Offshore", "RouteType") if c in g), None)
        if oc:
            is_off = g[oc].astype(str).str.lower().str.contains("offshore")
            keep &= ~(is_off & sets.map(lambda s: s <= off))
    g = g[keep]
    g["gem_release"] = feed.get("gem_release", "")
    return g.reset_index(drop=True)


OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Other public Overpass instances listed on the OSM wiki, tried in turn when the main one is
# overloaded (HTTP 429/502/504)
OVERPASS_MIRRORS = [OVERPASS_URL, "https://overpass.kumi.systems/api/interpreter",
                    "https://overpass.private.coffee/api/interpreter"]
OSM_KEEP = ["name", "name:en", "operator", "substance", "type", "usage", "diameter", "pressure", "ref",
            "start_date", "location", "man_made", "product", "status", "disused", "abandoned"]


def overpass_query(selector: str, iso2: str) -> str:
    return (f'[out:json][timeout:900];area["ISO3166-1"="{iso2}"][admin_level=2]->.a;'
            f'({selector.replace("(area)", "(area.a)")});out tags geom;')


def _read_overpass(feed: dict, opener=None):
    """Community-mapped features from OpenStreetMap (ODbL 1.0) through the Overpass API, one
    query per country. Feed keys: selector (Overpass statements, with (area) where the country
    area goes, e.g. way["man_made"="pipeline"](area);), countries ({ISO2: ISO3}), drop_tags
    ({tag: [values]} to leave out, e.g. distribution gas mains)."""
    import time
    import urllib.request
    from shapely.geometry import LineString, Point, Polygon
    gpd = __import__("geopandas")

    def post(q):
        if opener:
            return opener(q)
        tries = [u for _ in range(3) for u in OVERPASS_MIRRORS]
        for attempt, url in enumerate(tries):
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                             headers={"User-Agent": "licensing-rounds-tracker (GitHub)"})
                return urllib.request.urlopen(req, timeout=1000).read()
            except Exception:                         # busy (429/502/504): next instance, then wait
                if attempt == len(tries) - 1:
                    raise
                time.sleep(20 * (attempt // len(OVERPASS_MIRRORS) + 1))
    rows, geoms = [], []
    drop = feed.get("drop_tags") or {}
    for iso2, iso3 in feed["countries"].items():
        data = json.loads(post(overpass_query(feed["selector"], iso2)))
        for el in data.get("elements", []):
            tags = el.get("tags") or {}
            if any(tags.get(k) in v for k, v in drop.items()):
                continue
            if el["type"] == "node":
                geom = Point(el["lon"], el["lat"])
            elif el["type"] == "way" and len(el.get("geometry") or []) >= 2:
                pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
                closed = pts[0] == pts[-1] and len(pts) >= 4 and feed["kind"] in ("fields", "licences")
                geom = Polygon(pts) if closed else LineString(pts)
            else:
                continue
            rows.append({"osm_id": f"{el['type']}/{el['id']}", "ISO3": iso3,
                         "osm_url": f"https://www.openstreetmap.org/{el['type']}/{el['id']}",
                         **{k: tags.get(k) for k in OSM_KEEP if k in tags}})
            geoms.append(geom)
        time.sleep(0 if opener else 5)
    g = gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")
    for c in OSM_KEEP:
        if c not in g:
            g[c] = None
    g["osm_name"] = g["name:en"].fillna(g["name"])
    return g


def _countries(feed: dict, g) -> list:
    """ISO3 code(s) per feature: the feed's country, or mapped from a country-name field
    (multi-country features such as cross-border pipelines get "DEU;RUS")."""
    cf, cmap = feed.get("country_field"), feed.get("country_map") or {}
    if not cf or cf not in g:
        return [feed["country"]] * len(g)
    return [";".join(cmap.get(x.strip(), x.strip()) for x in str(v).split(",")) if v is not None else feed["country"]
            for v in g[cf]]


def standardize_layer(g, feed: dict, retrieved: str | None = None):
    """Add the common columns to a downloaded layer; all source columns are kept."""
    f = feed.get("fields", {})
    out = g.copy()
    for col in list(out.columns):                  # datetime columns -> ISO text (JSON has no dates)
        if col != "geometry" and (pd.api.types.is_datetime64_any_dtype(out[col]) or
                                  out[col].map(lambda v: isinstance(v, pd.Timestamp)).any()):
            out[col] = out[col].map(lambda v: None if v is None or v is pd.NaT or (isinstance(v, float) and pd.isna(v))
                                    else (v.isoformat()[:10] if isinstance(v, pd.Timestamp) else v)).astype(object)
    for col in list(out.columns):                  # epoch-millisecond dates -> ISO dates
        if col != "geometry" and pd.api.types.is_numeric_dtype(out[col]) and re.search(
                r"date|dato|_dt$|from|to$", col, re.I):
            out[col] = out[col].map(lambda v: pd.Timestamp(int(v), unit="ms").strftime("%Y-%m-%d")
                                    if isinstance(v, (int, float)) and not pd.isna(v) and v > 1e11 else v)

    def col(key):
        names = f.get(key) or []
        for name in ([names] if isinstance(names, str) else names):   # first field present wins
            if name in out:
                return out[name].astype("string")
        return pd.Series("", index=out.index, dtype="string")

    out["layer_id"], out["kind"] = feed["layer_id"], feed["kind"]
    out["country"] = _countries(feed, out)
    out["feature_name"] = col("name").fillna("")
    status = col("status").fillna("")
    if feed.get("status_map"):                     # decode documented status codes, keep the code
        status = status.map(lambda v: f"{v} ({feed['status_map'][v]})" if v in feed["status_map"] else v)
    if feed.get("status_constant"):
        status = status.mask(status == "", feed["status_constant"])
    out["feature_status"] = status
    out["operator"] = col("operator").fillna("")
    out["status_group"] = feed["status_group_constant"] if feed.get("status_group_constant") else \
        g[feed["status_group_column"]].fillna("").astype(str).values if feed.get("status_group_column") in g else \
        [status_group(feed["kind"], s) for s in out["feature_status"]]
    props = out.drop(columns="geometry").to_dict("records")
    urls, kinds = [], []
    links = f.get("link") or []
    links = [links] if isinstance(links, str) else links
    for p in props:
        u = next((str(p[k]) for k in links if p.get(k) and str(p[k]).startswith("http")), "")
        if not u and feed.get("link_template"):
            try:
                u = feed["link_template"].format(**{k: ("" if v is None else v) for k, v in p.items()})
            except (KeyError, IndexError):
                u = ""
        if u.startswith("http"):
            urls.append(u); kinds.append("source cited by OGIM" if feed.get("type") == "ogim" else
                                         "OpenStreetMap feature" if feed.get("type") == "overpass" else
                                         "GEM wiki page" if feed.get("type") == "gem" else "regulator page")
        else:
            urls.append(_record_url(feed, p)); kinds.append("official service record")
    out["feature_url"], out["feature_url_kind"] = urls, kinds
    out["source"] = feed.get("source", "")
    t = feed.get("type", "arcgis_rest")
    out["source_layer"] = feed["url"] if t == "arcgis_rest" else \
        f"{feed['url']} ({', '.join(feed['ogim_layers'])})" if t == "ogim" else \
        f"{feed['url']} ({feed['selector']})" if t == "overpass" else \
        f"{feed['url']} ({feed['gem_file']})" if t == "gem" else \
        f"{feed['url'].partition('?')[0]} ({feed['type_name']})"
    out["retrieved"] = retrieved or pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
    keep = ~out.geometry.isna() & ~out.geometry.is_empty
    res = out[keep].copy()
    res.attrs["without_geometry"] = int((~keep).sum())   # records the source lists without a location
    return res


def fetch_layers(out_dir, layer_ids=None, opener=None) -> pd.DataFrame:
    """Download every configured layer (or ``layer_ids``) to ``out_dir``. Returns one row per
    layer with its feature count or the error, and rewrites ``INDEX.json``."""
    import pathlib
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for feed in _feeds():
        lid = feed["layer_id"]
        if layer_ids and lid not in layer_ids:
            continue
        if feed.get("disabled"):
            rows.append({"layer_id": lid, "features": None, "error": f"disabled: {feed['disabled']}"})
            continue
        if feed.get("refresh") == "manual" and not layer_ids and (out / f"{lid}.geojson.gz").exists():
            rows.append({"layer_id": lid, "features": None,
                         "error": "kept previous file: refreshed only on request (name it with --layer)"})
            continue
        try:
            g = standardize_layer(_download_layer(feed, opener), feed)
            nogeo = g.attrs.get("without_geometry", 0)
            # Areas are kept exactly as the source publishes them: simplifying each feature on its
            # own would open gaps and overlaps between adjoining licences. Lines (pipelines) are
            # only thinned of redundant vertices, deviating at most LINE_TOLERANCE_DEG (about 1 m):
            # some sources store a vertex every metre or two, which no browser can draw.
            lines = g.geom_type.isin(["LineString", "MultiLineString"])
            if lines.any():
                g.loc[lines, "geometry"] = g.loc[lines, "geometry"].simplify(LINE_TOLERANCE_DEG, preserve_topology=True)
            changed = write_layer(g, out / f"{lid}.geojson.gz")
            rows.append({"layer_id": lid, "features": len(g), "without_geometry": nogeo, "changed": changed,
                         "error": ""})
            meta = out / f"{lid}.meta.json"
            if nogeo:
                meta.write_text(json.dumps({"without_geometry": nogeo}))
            elif meta.exists():
                meta.unlink()
        except SourceUnavailable as e:
            rows.append({"layer_id": lid, "features": None, "error": f"kept previous file: {e}"})
        except Exception as e:                        # keep going; report per layer
            rows.append({"layer_id": lid, "features": None, "error": str(e)[:300]})
    write_index(out)
    return pd.DataFrame(rows)


def _round_coords(obj, nd=6):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, (list, tuple)):
        return [_round_coords(v, nd) for v in obj]
    return obj


def write_layer(g, path) -> bool:
    """Write a layer as gzip-compressed GeoJSON (coordinates to 6 decimals, about 0.1 m).
    The gzip header carries no timestamp, so an unchanged layer gives identical bytes and
    the file is only rewritten when the data changed. Returns True if the file changed."""
    import gzip
    import pathlib
    fc = json.loads(g.to_json(na="null", drop_id=True))
    for ft in fc["features"]:
        if ft.get("geometry"):
            ft["geometry"]["coordinates"] = _round_coords(ft["geometry"]["coordinates"])
        ft["properties"] = {k: v for k, v in ft["properties"].items() if v not in (None, "")}
    fc["features"].sort(key=lambda ft: json.dumps(ft["properties"], sort_keys=True, default=str))
    data = gzip.compress(json.dumps(fc, separators=(",", ":"), ensure_ascii=False,
                                    sort_keys=True, default=str).encode(), mtime=0)
    path = pathlib.Path(path)
    if path.exists():
        old = json.loads(gzip.decompress(path.read_bytes()))
        strip = lambda c: [{**ft, "properties": {k: v for k, v in ft["properties"].items() if k != "retrieved"}}
                           for ft in c["features"]]
        if strip(old) == strip(fc):
            return False
    path.write_bytes(data)
    return True


def read_layer(path):
    import gzip
    gpd = __import__("geopandas")
    fc = json.loads(gzip.decompress(open(path, "rb").read()))
    return gpd.GeoDataFrame.from_features(fc["features"], crs="EPSG:4326")


def write_index(out_dir) -> dict:
    """INDEX.json: for each layer file present, its country, kind, count, extent, source and
    retrieval date. The web map reads it to load layers on demand."""
    import pathlib
    feeds = {f["layer_id"]: f for f in _feeds()}
    index = {}
    for p in sorted(pathlib.Path(out_dir).glob("*.geojson.gz")):
        lid = p.name[:-len(".geojson.gz")]
        if lid not in feeds:
            continue
        g = read_layer(p)
        fd = feeds[lid]
        index[lid] = {"country": fd["country"], "kind": fd["kind"],
                      "countries": g["country"].value_counts().to_dict() if len(g) and "country" in g else {}, "title": fd.get("title", lid),
                      "n": len(g), "file": p.name,
                      "status_groups": g["status_group"].value_counts().to_dict() if len(g) else {},
                      "bbox": [round(v, 4) for v in g.total_bounds] if len(g) else None,
                      "source": fd.get("source", ""), "source_layer": fd["url"],
                      "licence": fd.get("data_licence", ""),
                      "official": not fd.get("compiled"),
                      "summary": bool(fd.get("grid_deg")),
                      "without_geometry": json.loads((p.parent / f"{lid}.meta.json").read_text())["without_geometry"]
                      if (p.parent / f"{lid}.meta.json").exists() else 0,
                      "retrieved": str(g["retrieved"].iloc[0]) if len(g) and "retrieved" in g else ""}
    (pathlib.Path(out_dir) / "INDEX.json").write_text(json.dumps(index, indent=1))
    write_extent_index(out_dir)
    write_operator_index(out_dir)
    return index


_NOT_A_NAME = {"N/A", "NA", "UNKNOWN", "NONE", "NULL", "OTHER", "VARIOUS", "NOT AVAILABLE"}


def write_operator_index(out_dir) -> dict:
    """OPERATORS.json: every operator or licence holder named in the layers, with, for each
    layer, how many features name it and their extent: {name: [[layer_id, n, [x0, y0, x1, y1]], ...]}.
    The map's operator search reads it, so it can find a company without loading every layer."""
    import pathlib
    import re
    out = {}
    feeds = {f["layer_id"] for f in _feeds()}
    for p in sorted(pathlib.Path(out_dir).glob("*.geojson.gz")):
        lid = p.name[:-len(".geojson.gz")]
        if lid not in feeds:
            continue
        g = read_layer(p)
        if "operator" not in g or not len(g):
            continue
        g = g[g["operator"].notna()]
        g = g[g["operator"].astype(str).str.strip().map(
            lambda v: len(v) >= 3 and v.upper() not in _NOT_A_NAME and bool(re.search(r"[A-Za-z]", v)))]
        for name, grp in g.groupby(g["operator"].astype(str).str.strip()):
            b = grp.total_bounds
            if any(v != v for v in b):          # features without geometry only
                continue
            out.setdefault(name, []).append([lid, len(grp), [round(float(v), 3) for v in b]])
    (pathlib.Path(out_dir) / "OPERATORS.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    return out


EXTENT_CELL_DEG = 1


def extent_cells(g, d: float = EXTENT_CELL_DEG, max_cells: int = 64) -> list:
    """Features per d-degree cell, as [[ix, iy, n], ...]: a point counts in its cell; a line or
    area counts in every cell its extent touches (up to max_cells, else in the cell of a point on
    it). The map uses this to tell what is in the current view without loading the layer."""
    import math
    from collections import Counter
    c = Counter()
    for geom in g.geometry:
        if geom is None or geom.is_empty:
            continue
        x0, y0, x1, y1 = geom.bounds
        ix0, iy0, ix1, iy1 = (math.floor(v / d) for v in (x0, y0, x1, y1))
        if (ix1 - ix0 + 1) * (iy1 - iy0 + 1) <= max_cells:
            for ix in range(ix0, ix1 + 1):
                for iy in range(iy0, iy1 + 1):
                    c[(ix, iy)] += 1
        else:
            pt = geom.representative_point()
            c[(math.floor(pt.x / d), math.floor(pt.y / d))] += 1
    return [[ix, iy, n] for (ix, iy), n in sorted(c.items())]


def write_extent_index(out_dir) -> dict:
    """EXTENT_INDEX.json: {"cell_deg": d, "layers": {layer_id: [[ix, iy, n], ...]}}."""
    import pathlib
    out = {"cell_deg": EXTENT_CELL_DEG, "layers": {}}
    feeds = {f["layer_id"] for f in _feeds()}
    for p in sorted(pathlib.Path(out_dir).glob("*.geojson.gz")):
        lid = p.name[:-len(".geojson.gz")]
        if lid in feeds:
            out["layers"][lid] = extent_cells(read_layer(p))
    (pathlib.Path(out_dir) / "EXTENT_INDEX.json").write_text(json.dumps(out, separators=(",", ":")))
    return out


def coverage(index: dict | None = None, out_dir=None, official: bool | None = None) -> pd.DataFrame:
    """Which kinds of layer are available for which country (from INDEX.json). ``official``
    True or False keeps only official or only compiled (OGIM) layers; None counts both."""
    import pathlib
    if index is None:
        index = json.loads((pathlib.Path(out_dir) / "INDEX.json").read_text())
    rows = {}
    for lid, e in index.items():
        if (official is not None and e.get("official", True) != official) or e.get("summary"):
            continue                          # summary cells are counts, not features
        for cc, n in (e.get("countries") or {e["country"]: e["n"]}).items():
            for c in str(cc).split(";"):              # a cross-border feature counts for each country
                rows.setdefault(c, {k: 0 for k in KINDS})[e["kind"]] += n
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("country").sort_index()


def boundary_conflicts(layers_dir="layers", min_km2: float = 0.05):
    """Licence areas of different countries, published by different authorities, that overlap by
    more than ``min_km2`` (fields are left out: a field that straddles a boundary is legitimately
    drawn whole by each country). Such overlaps come from the sources (for example two
    countries locating a maritime boundary from different charts or datums); the tracker shows
    both outlines as published and lists the overlaps so users know where to check the treaty
    or the regulators. Returns a DataFrame sorted by overlap."""
    import geopandas as gpd
    layers_dir = pathlib.Path(layers_dir)
    idx = json.loads((layers_dir / "INDEX.json").read_text()) if (layers_dir / "INDEX.json").exists() else {}
    parts = []
    for lid, e in idx.items():
        if e["kind"] != "licences":
            continue
        g = read_layer(layers_dir / e.get("file", f"{lid}.geojson.gz"))
        g = g[g.geometry.notna() & g.geom_type.isin(["Polygon", "MultiPolygon"])]
        if len(g):
            parts.append(g[["feature_name", "country", "kind", "layer_id", "source", "geometry"]])
    cols = ["country_a", "feature_a", "layer_a", "country_b", "feature_b", "layer_b", "overlap_km2"]
    if not parts:
        return pd.DataFrame(columns=cols)
    g = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), geometry="geometry", crs="EPSG:4326")
    g["geometry"] = g.geometry.make_valid()
    j = gpd.sjoin(g, g, predicate="intersects", how="inner", lsuffix="a", rsuffix="b")
    j = j[(j.index < j["index_b"]) & (j["country_a"] != j["country_b"]) & (j["source_a"] != j["source_b"])]
    rows = []
    for ia, r in j.iterrows():
        inter = g.geometry.iloc[ia].intersection(g.geometry.iloc[r["index_b"]])
        km2 = float(gpd.GeoSeries([inter], crs="EPSG:4326").to_crs("EPSG:6933").area.iloc[0]) / 1e6
        if km2 >= min_km2:
            rows.append({"country_a": r["country_a"], "feature_a": r["feature_name_a"], "layer_a": r["layer_id_a"],
                         "country_b": r["country_b"], "feature_b": r["feature_name_b"], "layer_b": r["layer_id_b"],
                         "overlap_km2": round(km2, 2)})
    return pd.DataFrame(rows, columns=cols).sort_values("overlap_km2", ascending=False).reset_index(drop=True)
