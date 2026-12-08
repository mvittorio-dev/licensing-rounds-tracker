"""Block outlines: load them from regulators, attach them to rounds, measure distances.

Regulators publish the blocks on offer as shapefiles, geodatabases or ArcGIS REST layers
(configured per round in ``data/block_feeds.json``). This module reads any of those into one schema:

    block_id, round_id, country, name, area_km2, lon, lat, geometry (EPSG:4326)

Area is computed on an equal-area projection (EPSG:6933), so it is comparable between
countries. Needs the ``gis`` extra (geopandas).
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

EQUAL_AREA = "EPSG:6933"


def _gpd():
    try:
        import geopandas as gpd
    except ImportError as e:  # pragma: no cover
        raise ImportError('block tools need geopandas: pip install ".[gis]"') from e
    return gpd


def standardize(gdf, id_field: str, round_id: str | None = None, country: str | None = None,
                name_field: str | None = None):
    """Map a regulator's block layer onto the common schema."""
    gdf = gdf.to_crs("EPSG:4326") if gdf.crs is not None else gdf.set_crs("EPSG:4326")
    out = gdf[[id_field, "geometry"]].rename(columns={id_field: "block_id"}).copy()
    out["block_id"] = out["block_id"].astype(str)
    out["name"] = gdf[name_field].astype(str) if name_field else out["block_id"]
    out["round_id"] = round_id
    out["country"] = country
    out["area_km2"] = out.to_crs(EQUAL_AREA).area / 1e6
    pts = out.to_crs(EQUAL_AREA).representative_point().to_crs("EPSG:4326")
    out["lon"], out["lat"] = pts.x, pts.y
    return out[["block_id", "round_id", "country", "name", "area_km2", "lon", "lat", "geometry"]]


def load_blocks(path, id_field: str, round_id=None, country=None, name_field=None, layer=None):
    """Read a shapefile, GeoPackage, file geodatabase or GeoJSON of blocks."""
    gpd = _gpd()
    gdf = gpd.read_file(path, layer=layer) if layer else gpd.read_file(path)
    return standardize(gdf, id_field, round_id, country, name_field)


def _arcgis_keyset(layer_url, where, out_fields, page_size, oid, fetch):
    """Page by object id (oid > last seen, ordered), for servers that cap every query, the
    count included, at a fixed number of records (the BC Geographic Warehouse stops at 10,000)."""
    gpd = _gpd()
    frames, last = [], None
    while True:
        w = f"({where}) AND {oid} > {last}" if last is not None else where
        q = urllib.parse.urlencode({"where": w, "outFields": out_fields, "outSR": 4326, "f": "geojson",
                                    "orderByFields": f"{oid} ASC", "resultRecordCount": page_size})
        feats = json.loads(fetch(f"{layer_url.rstrip('/')}/query?{q}")).get("features", [])
        if not feats:
            break
        g = gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326")
        ids = g[oid] if oid in g else pd.Series([f.get("id") for f in feats])
        nxt = int(ids.max())
        if last is not None and nxt <= last:
            raise RuntimeError(f"keyset paging made no progress at {oid}={last}")
        frames.append(g)
        last = nxt
    return pd.concat(frames, ignore_index=True) if frames else gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")


def arcgis_rest_query(layer_url: str, where: str = "1=1", out_fields: str = "*",
                      page_size: int = 1000, opener=None, page_by_oid: str | None = None):
    """Download features from an ArcGIS REST layer (e.g. Sodir FactMaps, BOEM) as a GeoDataFrame.

    ``layer_url`` ends with the layer number, e.g. ``.../MapServer/802``. Pages through the
    results with ``resultOffset``. ``opener`` (a function url -> bytes) is for testing.
    """
    gpd = _gpd()
    fetch = opener or (lambda url: urllib.request.urlopen(url, timeout=60).read())
    if page_by_oid:
        return _arcgis_keyset(layer_url, where, out_fields, page_size, page_by_oid, fetch)
    frames, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"where": where, "outFields": out_fields, "outSR": 4326,
                                    "f": "geojson", "resultOffset": offset,
                                    "resultRecordCount": page_size})
        fc = json.loads(fetch(f"{layer_url.rstrip('/')}/query?{q}"))
        feats = fc.get("features", [])
        if feats:
            frames.append(gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326"))
        more = fc.get("exceededTransferLimit")
        if not feats or more is False or (more is None and len(feats) < page_size):
            break
        offset += len(feats)
    got = sum(len(f) for f in frames)
    if opener is None:
        # Some servers stop paging at a fixed offset (often 10,000) without saying so. Compare
        # with the server's own count and, if short, fetch by object id in chunks instead.
        base = layer_url.rstrip("/")
        meta = json.loads(fetch(f"{base}/query?" + urllib.parse.urlencode(
            {"where": where, "returnCountOnly": "true", "f": "json"})))
        expected = meta.get("count")
        if expected is not None and got < expected:
            ids = json.loads(fetch(f"{base}/query?" + urllib.parse.urlencode(
                {"where": where, "returnIdsOnly": "true", "f": "json"})))
            oids, frames = sorted(ids.get("objectIds") or []), []
            for i in range(0, len(oids), 500):
                q = urllib.parse.urlencode({"objectIds": ",".join(map(str, oids[i:i + 500])),
                                            "outFields": out_fields, "outSR": 4326, "f": "geojson"})
                feats = json.loads(fetch(f"{base}/query?{q}")).get("features", [])
                if feats:
                    frames.append(gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326"))
            got = sum(len(f) for f in frames)
            if got < expected:
                raise RuntimeError(f"incomplete download: {got} of {expected} features")
    if not frames:
        return gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
    return pd.concat(frames, ignore_index=True)


def distance_km(blocks, features, label: str = "dist_km"):
    """Distance (km) from each block to the nearest feature (fields, pipelines, wells, ports)."""
    gpd = _gpd()
    b = blocks.to_crs(EQUAL_AREA)
    f = features.to_crs(EQUAL_AREA)
    union = f.geometry.union_all() if hasattr(f.geometry, "union_all") else f.unary_union
    out = blocks.copy()
    out[label] = b.geometry.distance(union).to_numpy() / 1000.0
    return out


def block_summary(blocks) -> pd.DataFrame:
    """Blocks and acreage per round."""
    return (blocks.groupby("round_id", dropna=False)
            .agg(blocks=("block_id", "count"), area_km2=("area_km2", "sum"),
                 median_block_km2=("area_km2", "median")).round(1))


def demo_blocks(n_side: int = 4, lon0: float = 3.0, lat0: float = 58.0, size_deg: float = 0.5,
                round_id: str = "DEMO-ROUND", seed: int = 0):
    """A small grid of made-up blocks for examples and tests (flagged ``synthetic``)."""
    gpd = _gpd()
    from shapely.geometry import box
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_side):
        for j in range(n_side):
            x, y = lon0 + i * size_deg, lat0 + j * size_deg * 0.5
            rows.append({"block_id": f"D{i}{j}", "geometry": box(x, y, x + size_deg, y + size_deg * 0.5),
                         "water_depth_m": float(rng.uniform(80, 1500)),
                         "prospectivity": float(rng.uniform(0, 1))})
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    out = standardize(gdf, "block_id", round_id, "Synthetic")
    out = out.merge(gdf[["block_id", "water_depth_m", "prospectivity"]], on="block_id")
    out["synthetic"] = True
    return out


# --- Official block layers for the rounds in the dataset -----------------------------------

def _feeds():
    from importlib import resources
    return json.loads(resources.files("bidrounds").joinpath("data/block_feeds.json").read_text())


def _epoch_to_date(v):
    if isinstance(v, (int, float)) and not pd.isna(v) and v > 1e11:
        return pd.Timestamp(int(v), unit="ms").strftime("%Y-%m-%d")
    return v


_EURLEX_OJ = re.compile(r"eur-lex\.europa\.eu/(?:eli/(?P<s1>[CL])/(?P<y1>\d{4})/(?P<n1>\d+)/oj"
                        r"|legal-content/[A-Z]{2}/TXT/(?:PDF|HTML)/\?uri=OJ(?::|%3A)(?P<s2>[CL])_(?P<y2>\d{4})(?P<n2>\d{5}))",
                        re.I)
# Cellar (Publications Office) serves the same authentic PDFs to programs; EUR-Lex's website answers
# automated requests with an empty "202 Accepted" bot check since Dec 2026.
CELLAR_ACCEPT = ("application/pdf;type=pdfa2a", "application/pdf", "application/pdf;type=pdfa1a",
                 "application/pdf;type=pdfa1b", "application/pdf;type=pdfa2b", "application/pdf;type=pdfx")


def cellar_oj_uri(url: str):
    """Cellar URI of an Official Journal act (act-by-act OJ, from Oct 2023) given its EUR-Lex link,
    e.g. .../eli/C/2025/3335/oj/eng/pdf -> http://publications.europa.eu/resource/oj/C_202503335."""
    m = _EURLEX_OJ.search(url or "")
    if not m:
        return None
    series, year, num = (m.group("s1"), m.group("y1"), m.group("n1")) if m.group("s1") else \
        (m.group("s2"), m.group("y2"), m.group("n2"))
    return f"http://publications.europa.eu/resource/oj/{series.upper()}_{year}{int(num):05d}"


def _http_get(url, headers=None) -> bytes:
    h = {"User-Agent": "licensing-rounds-tracker"}
    h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as r:
        body = r.read()
        if r.status == 202 and not body:
            raise OSError(f"{url}: the site answered 202 with no content (a bot check); no document received")
        return body


def _download(url, opener=None) -> bytes:
    if opener:
        return opener(url)
    cellar = cellar_oj_uri(url)
    if cellar:      # Official Journal act: ask the Publications Office's Cellar for the English PDF
        errors = []
        for accept in CELLAR_ACCEPT:
            try:
                body = _http_get(cellar, {"Accept": accept, "Accept-Language": "eng"})
                if body[:5] == b"%PDF-":
                    return body
                errors.append(f"{accept}: not a PDF")
            except Exception as exc:  # 404 when that PDF flavour does not exist
                errors.append(f"{accept}: {exc}")
        try:
            return _http_get(url)
        except Exception as exc:
            raise OSError(f"Official Journal PDF not available from Cellar ({cellar}: {'; '.join(errors)}) "
                          f"or EUR-Lex ({exc})") from exc
    return _http_get(url)


def _from_file(feed, opener=None):
    """Shapefile (zip), GeoJSON, KML or GeoPackage published for download."""
    import os
    import tempfile
    gpd = _gpd()
    data = _download(feed["url"], opener)
    suffix = os.path.splitext(feed["url"].split("?")[0])[1] or ".zip"
    if "json" in feed["url"].lower() and suffix in (".zip", ""):      # WFS GetFeature as GeoJSON
        suffix = ".geojson"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "src" + suffix)
        with open(path, "wb") as f:
            f.write(data)
        g = gpd.read_file(path, layer=feed["layer"]) if feed.get("layer") else gpd.read_file(path)
    for col, values in (feed.get("filter") or {}).items():
        g = g[g[col].astype(str).isin([str(v) for v in values])]
    return g


def _first_page(fetch, url):
    """Opener wrapper that ends paging after the first page (for sampling large layers)."""
    fc = json.loads(fetch(url))
    fc["exceededTransferLimit"] = False
    return json.dumps(fc)


def describe_portal(url: str, opener=None) -> str:
    """List the public feature services of an ArcGIS Online organisation (e.g. a regulator
    that moved its open data to ArcGIS Online): title | service URL | item id | last modified."""
    fetch = opener or (lambda u: _download(u))
    host = url.rstrip("/")
    org = json.loads(fetch(host + "/sharing/rest/portals/self?f=json"))
    oid = org.get("id")
    lines, start = [f"url: {url}", f"organisation: {org.get('name')} ({oid})"], 1
    while start and start > 0:
        q = urllib.parse.urlencode({"q": f'orgid:{oid} type:"Feature Service"', "num": 100,
                                    "start": start, "f": "json", "sortField": "title"})
        res = json.loads(fetch(f"https://www.arcgis.com/sharing/rest/search?{q}"))
        for it in res.get("results", []):
            mod = pd.Timestamp(it.get("modified", 0), unit="ms").strftime("%Y-%m-%d")
            lines.append(f"{it.get('title')} | {it.get('url')} | {it.get('id')} | {mod}")
        start = res.get("nextStart", -1)
    return "\n".join(lines)


def describe_service(url: str, opener=None) -> str:
    """List what an ArcGIS REST endpoint offers: folders and services for a services
    directory, or every layer of a MapServer/FeatureServer with its geometry type, feature
    count and fields. Used to find licence, well and pipeline layers before adding a feed."""
    fetch = opener or (lambda u: _download(u))
    base = url.rstrip("/")
    meta = json.loads(fetch(base + "?f=json"))
    lines = [f"url: {url}"]
    if "folders" in meta or "services" in meta:
        lines += [f"folder: {f}" for f in meta.get("folders", [])]
        lines += [f"service: {s.get('name')} ({s.get('type')})" for s in meta.get("services", [])]
        return "\n".join(lines)
    for lyr in meta.get("layers", []) + meta.get("tables", []):
        lid = lyr.get("id")
        line = f"layer {lid}: {lyr.get('name')} | {lyr.get('geometryType', 'table')}"
        if lyr.get("subLayerIds"):
            lines.append(line + " | group")
            continue
        try:
            n = json.loads(fetch(f"{base}/{lid}/query?where=1%3D1&returnCountOnly=true&f=json")).get("count")
            lm = json.loads(fetch(f"{base}/{lid}?f=json"))
            flds = ", ".join(f["name"] for f in lm.get("fields", [])[:40])
            lines.append(f"{line} | count {n} | fields: {flds}")
        except Exception as e:                        # keep listing the other layers
            lines.append(f"{line} | error: {str(e)[:120]}")
    return "\n".join(lines)


def probe(url: str, fields=(), opener=None) -> str:
    """Describe a candidate source before adding it as a feed: feature count, CRS, bounds,
    columns, a few rows and the distinct values of ``fields``. Accepts a downloadable GIS
    file (zip, GeoJSON, KML, GeoPackage, WFS output) or an ArcGIS REST layer URL."""
    import re as _re
    if _re.search(r"/(MapServer|FeatureServer)/?$", url) or _re.search(r"/rest/services(/[^/]+)?/?$", url):
        return describe_service(url, opener)
    if _re.search(r"^https://[^/]+\.maps\.arcgis\.com/?$", url):   # ArcGIS Online organisation
        return describe_portal(url, opener)
    if "getcapabilities" in url.lower():                 # WFS: list the feature types it serves
        xml = (opener or _download)(url).decode("utf-8", "replace")
        names = _re.findall(r"<(?:wfs:)?Name>([^<]+)</(?:wfs:)?Name>\s*<(?:wfs:)?Title>([^<]*)</", xml)
        return "\n".join([f"url: {url}", f"feature types: {len(names)}"] + [f"{n} | {t}" for n, t in names])
    if _re.search(r"/(MapServer|FeatureServer)/\d+/?$", url):
        fetch = opener or (lambda u: _download(u))
        base = url.rstrip("/")
        meta = json.loads(fetch(base + "?f=json"))
        n = json.loads(fetch(base + "/query?where=1%3D1&returnCountOnly=true&f=json")).get("count")
        if n is not None and n > 5000:              # large layer: describe from a sample, not a full download
            g = arcgis_rest_query(url, "1=1", page_size=200, opener=lambda u: _first_page(fetch, u))
            head = [f"url: {url}", f"layer name: {meta.get('name')}", f"features: {n} (sample of {len(g)} shown)",
                    f"geometry type: {meta.get('geometryType')}",
                    "fields: " + ", ".join(f"{f['name']} ({f.get('alias', '')})" for f in meta.get("fields", [])),
                    g.drop(columns="geometry").head(5).to_string() if len(g) else ""]
            for f in fields:
                if f in g:
                    vc = g[f].astype(str).value_counts().head(60)
                    head.append(f"distinct {f} (in sample): " + "; ".join(f"{k} ({v})" for k, v in vc.items()))
            return "\n".join(x for x in head if x)
        g = arcgis_rest_query(url, "1=1", opener=opener)
    else:
        g = _from_file({"url": url}, opener)
    lines = [f"url: {url}", f"features: {len(g)}", f"crs: {g.crs}",
             f"bounds (lon/lat): {[round(v, 3) for v in g.to_crs('EPSG:4326').total_bounds]}" if len(g) else "",
             f"geometry types: {sorted(g.geom_type.dropna().unique())}",
             "columns: " + ", ".join(c for c in g.columns if c != "geometry"),
             g.drop(columns="geometry").head(5).to_string()]
    for f in fields:
        if f in g:
            vc = g[f].astype(str).value_counts().head(60)
            lines.append(f"distinct {f}: " + "; ".join(f"{k} ({v})" for k, v in vc.items()))
    return "\n".join(x for x in lines if x)


def fetch_feed(feed: dict, opener=None):
    """Download one round's blocks from its official source (see data/block_feeds.json).

    ``type`` is "arcgis_rest" (default), "file", "pdf_coordinates", "graticular" (Australian
    block numbers transcribed from a gazette, see ``graticular.py``) or "map_digitised"
    (approximate outlines traced from an official map image, see ``mapdigitise.py``). The result records
    where the geometry came from in ``geometry_source``: "official_gis" for a regulator's
    GIS layer or file, "pdf_coordinates" for outlines this app rebuilt from coordinates
    printed in an official PDF.
    """
    kind = feed.get("type", "arcgis_rest")
    if kind == "graticular":
        from .graticular import from_feed
        g = from_feed(feed)
        out = standardize(g, "block_id", feed["round_id"], None)
        for c in ("graticular_blocks", "n_vertices", "accuracy_note"):
            out[c] = g[c].to_numpy()
        out["geometry_source"] = "pdf_coordinates"      # generated by the app from an official document
        out["source_pdf"] = feed["url"]
        out["crs_published"] = feed.get("crs_published", "GDA graticular blocks")
        out["block_status"] = feed.get("block_status", "")
        out["source"] = feed.get("source", "")
        out["source_layer"] = feed["url"]
        out["retrieved"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
        return out
    if kind == "map_digitised":
        from .mapdigitise import from_feed as traced
        g = traced(feed)
        if g.empty:
            raise RuntimeError(f"{feed['round_id']}: {'; '.join(g.attrs.get('rejected', [])) or 'nothing traced'}")
        out = standardize(g, "block_id", feed["round_id"], None)
        for c in ("n_vertices", "error_km", "accuracy_note", "area_check"):
            if c in g:
                out[c] = g[c].to_numpy()
        out["geometry_source"] = "map_digitised"
        out["source_map"] = feed["url"]
        out["block_status"] = feed.get("block_status", "")
        out["source"] = feed.get("source", "")
        out["source_layer"] = feed["url"]
        out.attrs["rejected"] = g.attrs.get("rejected", [])
        out["retrieved"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
        return out
    if kind == "pdf_coordinates":
        from .pdfblocks import from_pdf
        g = from_pdf(feed, _download(feed["url"], opener))
        if g.empty:
            why = "; ".join(g.attrs.get("rejected", [])) or "no blocks parsed"
            raise RuntimeError(f"{feed['round_id']}: {why} ({feed['url']})")
        out = standardize(g, "block_id", feed["round_id"], None)
        for c in ("geometry_source", "source_pdf", "source_pages", "crs_published", "accuracy_note", "n_vertices",
                  "area_check"):
            if c in g:
                out[c] = g[c].to_numpy()
        out["block_status"] = feed.get("block_status", "")
        out["source"] = feed.get("source", "")
        out["source_layer"] = feed["url"]
        out.attrs["rejected"] = g.attrs.get("rejected", [])
        out["retrieved"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
        return out
    raw = _from_file(feed, opener) if kind == "file" else \
        arcgis_rest_query(feed["url"], where=feed.get("where", "1=1"), opener=opener)
    if raw.empty:
        raise RuntimeError(f"{feed['round_id']}: no features returned from {feed['url']}")
    keep = feed.get("keep", {})
    cols = [feed["id_field"]] + [k for k in keep if k in raw.columns]
    g = raw[cols + ["geometry"]].copy()
    g[feed["id_field"]] = g[feed["id_field"]].astype(str).str.strip()
    # A block can come as several polygons (e.g. stratigraphic splits): one row per block.
    g = g.dissolve(by=feed["id_field"], aggfunc="first", as_index=False)
    out = standardize(g, feed["id_field"], feed["round_id"], None)
    for k, v in keep.items():
        if k in g.columns:
            out[v] = g[k].map(_epoch_to_date).to_numpy()
    out["block_status"] = feed.get("block_status", "")
    out["source"] = feed.get("source", "")
    out["source_layer"] = feed["url"]
    out["geometry_source"] = "official_gis"
    out["retrieved"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
    return out


def _dates_as_text(g):
    """ISO text for every date/time column, so GeoJSON writing and the web map never see Timestamps."""
    import datetime as _dt
    for c in g.columns:
        if c == "geometry":
            continue
        if pd.api.types.is_datetime64_any_dtype(g[c]):
            g[c] = g[c].dt.strftime("%Y-%m-%d").where(g[c].notna(), None)
        elif g[c].dtype == object and g[c].map(lambda v: isinstance(v, (_dt.date, pd.Timestamp))).any():
            g[c] = g[c].map(lambda v: v.strftime("%Y-%m-%d") if isinstance(v, (_dt.date, pd.Timestamp)) else v)
    return g


def fetch_blocks(out_dir, round_ids=None, opener=None, simplify_m: float = 0.0) -> pd.DataFrame:
    """Fetch every configured feed (or only ``round_ids``) to ``<out_dir>/<round_id>.geojson``.

    Several feeds may serve one round (e.g. one decree per block); their blocks are combined.
    Official GIS geometries are kept exactly as published (coordinates to 6 decimals, about
    0.1 m), so adjoining blocks share their edges; ``simplify_m`` > 0 simplifies them, which can
    open gaps between neighbours, and is not used by the scheduled updates. Outlines built from
    published coordinates are always kept exactly. A round whose feeds all fail keeps its
    previous file. Returns a report with one row per feed.
    """
    import pathlib
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, per_round = [], {}
    for f in _feeds():
        if round_ids and f["round_id"] not in round_ids:
            continue
        if f.get("disabled"):         # kept for the record, not fetched until the problem is fixed
            rows.append({"round_id": f["round_id"], "type": f.get("type", "arcgis_rest"), "blocks": 0,
                         "error": f"disabled: {f['disabled']}"[:200], "check": ""})
            continue
        try:
            g = fetch_feed(f, opener)
            if f.get("type", "arcgis_rest") not in ("pdf_coordinates", "graticular", "map_digitised"):
                if simplify_m:
                    g["geometry"] = g.to_crs(EQUAL_AREA).simplify(simplify_m).to_crs("EPSG:4326")
                # Official layers (and simplification) can leave self-touching rings; repair them so
                # every client can read the file. App-generated outlines are never repaired: the
                # quality gate rejects invalid ones instead.
                g["geometry"] = _valid_polygons(g.geometry)
            per_round.setdefault(f["round_id"], []).append(g)
            note = "; ".join([x for x in g.get("area_check", pd.Series(dtype=str)).fillna("") if x]
                             + [f"rejected {x}" for x in g.attrs.get("rejected", [])])
            rows.append({"round_id": f["round_id"], "type": f.get("type", "arcgis_rest"), "blocks": len(g),
                         "error": "", "check": note[:300]})
        except Exception as e:  # keep going; report per feed
            rows.append({"round_id": f["round_id"], "type": f.get("type", "arcgis_rest"), "blocks": 0,
                         "error": str(e)[:200], "check": ""})
    for rid, parts in per_round.items():
        g = _dates_as_text(pd.concat(parts, ignore_index=True))
        _write_if_changed(g, out_dir / f"{rid}.geojson")
    return pd.DataFrame(rows)


def _valid_polygons(geoms):
    """make_valid, keeping only the polygon parts (a repair can add stray lines or points)."""
    from shapely.validation import make_valid
    from shapely.geometry import MultiPolygon, Polygon

    def fix(geom):
        if geom is None or geom.is_empty or geom.is_valid:
            return geom
        fixed = make_valid(geom)
        if isinstance(fixed, (Polygon, MultiPolygon)):
            return fixed
        polys = [p for p in getattr(fixed, "geoms", []) if isinstance(p, (Polygon, MultiPolygon))]
        parts = [q for p in polys for q in (p.geoms if isinstance(p, MultiPolygon) else [p])]
        return MultiPolygon(parts) if len(parts) > 1 else (parts[0] if parts else geom)
    return geoms.map(fix)


def _rounded(v):
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, list):
        return [_rounded(x) for x in v]
    if isinstance(v, dict):
        return {k: _rounded(x) for k, x in v.items()}
    return v


def _comparable(fc: dict) -> list:
    """Features without the retrieval date and with floats rounded to 6 decimals, to tell a
    real change from a re-download (computed areas differ in the last digits between machines)."""
    return [_rounded({**f, "properties": {k: v for k, v in f["properties"].items() if k != "retrieved"}})
            for f in fc.get("features", [])]


def _write_if_changed(g, path) -> bool:
    """Write the round's GeoJSON only if outlines or attributes changed (the retrieval date
    alone does not count), so the weekly update does not open a pull request for nothing.
    ``retrieved`` therefore records when the current version was first downloaded."""
    import pathlib
    import tempfile
    path = pathlib.Path(path)
    with tempfile.TemporaryDirectory() as d:
        tmp = pathlib.Path(d) / path.name
        g.to_file(tmp, driver="GeoJSON", COORDINATE_PRECISION=6)
        if path.exists():
            try:
                same = _comparable(json.loads(tmp.read_text())) == _comparable(json.loads(path.read_text()))
            except (ValueError, KeyError):
                same = False
            if same:
                return False
        path.write_bytes(tmp.read_bytes())
    return True


def load_round_blocks(folder=None, rounds: pd.DataFrame | None = None):
    """All shipped (or fetched) round blocks in one GeoDataFrame, joined to round metadata."""
    import pathlib
    from importlib import resources
    gpd = _gpd()
    folder = pathlib.Path(folder) if folder else pathlib.Path(str(resources.files("bidrounds").joinpath("data/blocks")))
    files = sorted(folder.glob("*.geojson"))
    if not files:
        return gpd.GeoDataFrame({"block_id": [], "round_id": []}, geometry=[], crs="EPSG:4326")
    g = pd.concat([gpd.read_file(p) for p in files], ignore_index=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs="EPSG:4326")
    g = _dates_as_text(g)        # GeoJSON readers turn ISO dates into datetimes; keep them as text
    if rounds is not None:
        meta = ["round_id", "country", "round_name", "authority", "terrain", "regime", "status",
                "bid_deadline", "award_date", "source_url"]
        r = rounds[[c for c in meta if c in rounds]].copy()
        for c in ("bid_deadline", "award_date"):
            if c in r:
                r[c] = r[c].dt.strftime("%Y-%m-%d")
        g = g.drop(columns=[c for c in ("country",) if c in g]).merge(r, on="round_id", how="left")
    return g
