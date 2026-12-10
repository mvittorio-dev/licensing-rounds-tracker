"""Web app: map, dashboard, OGC API - Features service, GIS kit downloads and set-up help.

    pip install ".[server,gis]"
    bidrounds app --layers-dir layers --kit-dir kit      # http://127.0.0.1:8080

Pages and endpoints:

* ``/``          home: what is in the data, with links
* ``/map``       interactive map (rounds, blocks, countries, licences, wells, pipelines...)
* ``/dashboard`` sortable rounds table, most urgent first, and what layers each country has
* ``/setup``     how to connect ArcGIS Pro, ArcGIS Enterprise / Server, QGIS, MapServer, GeoLibre
* ``/ogc``       OGC API - Features (read-only): every layer as a collection
* ``/kit/...``   the GIS kit files (GeoPackage, GeoParquet, mapfile, scripts), when built
* ``/layers/...`` the layer files the map loads

The service has no access control: run it behind your organisation's reverse proxy and sign-in
if it must not be public. CORS is open for GET so that browser GIS (GeoLibre, ArcGIS Map
Viewer) can read the OGC API.
"""

import gzip
import html
import json
import pathlib
import threading

import pandas as pd

from . import gis_layers
from .gis_kit import KIT_NAME

TITLE = "Oil and gas licensing tracker"
KIT_RELEASE = "https://github.com/mvittorio-dev/licensing-rounds-tracker/releases/tag/gis-kit"


class _LayerCache:
    """Context layers as GeoJSON, read once per file version (files are replaced by updates)."""

    def __init__(self, layers_dir):
        self.dir = pathlib.Path(layers_dir)
        self._cache, self._lock = {}, threading.Lock()

    def index(self) -> dict:
        p = self.dir / "INDEX.json"
        return json.loads(p.read_text()) if p.exists() else {}

    def get(self, lid: str) -> dict:
        e = self.index().get(lid, {})
        path = self.dir / e.get("file", f"{lid}.geojson.gz")
        mtime = path.stat().st_mtime
        with self._lock:
            hit = self._cache.get(lid)
            if hit and hit[0] == mtime:
                return hit[1]
            fc = json.loads(gzip.decompress(path.read_bytes()))
            for i, f in enumerate(fc["features"]):
                f.setdefault("id", f"{lid}.{i}")
            self._cache[lid] = (mtime, fc)
            return fc


def ogc_collections(layers: _LayerCache, data=None, as_of=None) -> dict:
    cols = {}
    for l in gis_layers.LAYERS:
        cols[l["id"]] = {"title": l["title"], "keywords": ["licensing rounds"],
                         "description": "Licensing rounds and lease sales, blocks and country acreage systems, "
                                        "with source links (bidrounds).",
                         "loader": (lambda lid=l["id"]: gis_layers.build_layer(lid, data, as_of))}
    for lid, e in sorted(layers.index().items()):
        cols[lid] = {"title": e.get("title", lid), "bbox": e.get("bbox"), "keywords": [e["kind"], e["country"]],
                     "description": f"{e['kind'].capitalize()} for {e['country']} from {e.get('source', '')} "
                                    f"(retrieved {e.get('retrieved', '')}). Source service: {e.get('source_layer', '')}. "
                                    "Every feature keeps the source's attributes; feature_url links to the official record.",
                     "loader": (lambda lid=lid: layers.get(lid))}
    return cols


# ---------------------------------------------------------------- HTML
_CSS = """body{font-family:system-ui,sans-serif;margin:0;color:#1d2433}
header{background:#1d2433;color:#fff;padding:12px 24px;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
header b{font-size:18px;margin-right:12px} header a{color:#cfe0ff;text-decoration:none}
main{padding:20px 24px;max-width:1100px} h1{font-size:22px} h2{font-size:18px;margin-top:28px}
.kpis{display:flex;gap:12px;flex-wrap:wrap}.kpi{border:1px solid #dde2ea;border-radius:8px;padding:10px 14px;min-width:140px}
.kpi b{display:block;font-size:22px} code,pre{background:#f3f5f9;border-radius:4px;padding:2px 5px}
pre{padding:10px;overflow:auto} table{border-collapse:collapse;font-size:13px} td,th{border-bottom:1px solid #e6e9ef;
padding:5px 8px;text-align:left} .note{color:#5b6478;font-size:13px} .card{border:1px solid #dde2ea;border-radius:8px;
padding:12px 16px;margin:12px 0}"""


def _page(title, body):
    nav = "".join(f'<a href="{h}">{t}</a>' for h, t in [("/", "Home"), ("/map", "Map"), ("/dashboard", "Dashboard"),
                                                          ("/setup", "Connect your GIS"), ("/ogc", "OGC API")])
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><style>{_CSS}</style></head>'
            f'<body><header><b>{TITLE}</b>{nav}</header><main>{body}</main></body></html>')


def _kit_manifest(kit_dir):
    p = pathlib.Path(kit_dir) / "kit.json" if kit_dir else None
    return json.loads(p.read_text()) if p and p.exists() else None


def home_html(rounds: pd.DataFrame, index: dict, kit: dict | None) -> str:
    from .layers import KINDS
    st = rounds["status"].value_counts()
    kinds = {k: sum(e["n"] for e in index.values() if e["kind"] == k) for k in KINDS}
    countries = len({c for e in index.values() for c in (e.get("countries") or {e["country"]: 1})})
    kpi = [("Rounds on file", len(rounds)), ("Open now", int(st.get("open", 0))), ("Announced", int(st.get("announced", 0)))]
    kpi += [(k.capitalize(), f"{n:,}") for k, n in kinds.items() if n]
    kpi.append(("Countries with layers", countries))
    up = rounds[rounds.status.isin(["open", "announced"]) & rounds.bid_deadline.notna()].sort_values("bid_deadline").head(8)
    rows = "".join(f"<tr><td>{r.bid_deadline:%Y-%m-%d}</td><td>{html.escape(str(r.country))}</td>"
                   f"<td>{html.escape(str(r.round_name))}</td><td>{r.status}</td>"
                   f'<td><a href="{html.escape(str(r.source_url))}" target="_blank" rel="noopener">source</a></td></tr>'
                   for r in up.itertuples())
    kit_line = (f'<p>GIS kit built {html.escape(kit["built"])}: <a href="/kit/{KIT_NAME}.gpkg">{KIT_NAME}.gpkg</a> '
                f'and more on the <a href="/setup">set-up page</a>.</p>' if kit else
                '<p class="note">No GIS kit on this server yet: run <code>bidrounds gis-kit kit</code> and restart with '
                '<code>--kit-dir kit</code>.</p>')
    body = (f"<h1>Licensing rounds, licences, wells and pipelines</h1>"
            f"<div class='kpis'>{''.join(f'<div class=kpi><b>{v}</b>{k}</div>' for k, v in kpi)}</div>"
            f"<h2>Next deadlines</h2><table><tr><th>Deadline</th><th>Country</th><th>Round</th><th>Status</th><th></th></tr>"
            f"{rows}</table><p><a href='/dashboard'>All rounds</a> &middot; <a href='/map'>Map</a></p>"
            f"<h2>Use the data in your GIS</h2>{kit_line}"
            "<p>Live service: <a href='/ogc'>OGC API - Features</a> (ArcGIS Pro, ArcGIS Enterprise and Online, QGIS, "
            "GeoLibre). Step-by-step: <a href='/setup'>Connect your GIS</a>.</p>"
            "<p class='note'>Not official and not legal advice. Every record links to its source; confirm with the "
            "licensing authority before applying.</p>")
    return _page(TITLE, body)


def setup_html(base: str, kit: dict | None) -> str:
    ogc = f"{base}/ogc"
    e = html.escape
    if kit:
        files = "".join(f'<li><a href="/kit/{f}">{f}</a> {d}</li>' for f, d in [
            (f"{KIT_NAME}.gpkg", "GeoPackage with every table, styled for QGIS"),
            (f"{KIT_NAME}.map", "MapServer mapfile (WMS, WFS)"),
            ("arcgis_pro_setup.py", "ArcGIS Pro: file geodatabase and styled map"),
            ("arcgis_publish.py", "ArcGIS Enterprise / Server publishing"),
            ("qgis_open.py", "QGIS: add all layers, grouped"),
            ("kit.json", "contents, counts, sources"), ("README.md", "instructions")])
        files += "".join(f'<li><a href="/kit/parquet/{n}.parquet">parquet/{n}.parquet</a></li>' for n in kit["tables"]
                         if not n.startswith("src_"))
        kit_block = (f"<p>Built {e(kit['built'])}. Download the files into one folder (keep the mapfile and scripts "
                     f"next to the GeoPackage):</p><ul>{files}</ul>")
    else:
        kit_block = ("<p class='note'>The GIS kit has not been built on this server. Build it yourself with "
                     "<code>pip install \"bidrounds[gis]\"</code> and <code>bidrounds gis-kit kit</code>, or ask the "
                     "administrator to start the app with <code>--kit-dir</code>.</p>")
    body = f"""<h1>Connect your GIS</h1>
<p>Two ways: a <b>live service</b> (always current, read-only) or the <b>GIS kit</b> (files you copy, edit and
publish). All data are WGS 84 (EPSG:4326).</p>
<div class="card"><b>Live service URL (OGC API - Features)</b><pre>{e(ogc)}</pre></div>
<h2>GIS kit</h2>{kit_block}
<p>The latest kit with all layers, including a ready-made QGIS project, is also published as a zip on
<a href="{KIT_RELEASE}" target="_blank" rel="noopener">GitHub (release gis-kit)</a>.</p>
<h2>ArcGIS Pro</h2><ul>
<li>Live: Insert &gt; Connections &gt; Server &gt; <b>New OGC API Server</b>, URL <code>{e(ogc)}</code>; the
collections appear under Servers in the Catalog pane. Read-only.</li>
<li>Files: add <code>{KIT_NAME}.gpkg</code> in the Catalog pane, or in the Python window run
<pre>KIT_DIR = r"C:\\path\\to\\kit"
exec(open(KIT_DIR + r"\\arcgis_pro_setup.py").read())</pre>
to copy everything to a file geodatabase and add a styled map "Licensing tracker".</li></ul>
<h2>ArcGIS Enterprise and ArcGIS Server</h2><ul>
<li>Live, no publishing: in Map Viewer, Add layer from URL, type OGC API - Features, URL <code>{e(ogc)}</code>
(the portal must reach this server over HTTPS; CORS is open).</li>
<li>Published copy: after <code>arcgis_pro_setup.py</code>, run <code>arcgis_publish.py</code> from the ArcGIS Pro
command prompt: <code>--target federated --server https://your-server/server</code> for a portal's federated
server, or <code>--target standalone --ags your_server.ags</code> for a stand-alone ArcGIS Server.</li></ul>
<h2>QGIS</h2><ul>
<li>Live: Layer &gt; Add Layer &gt; <b>Add WFS / OGC API - Features Layer</b> &gt; New, URL <code>{e(ogc)}</code>.</li>
<li>Files: drag <code>{KIT_NAME}.gpkg</code> into QGIS; styles and map tips load with each table. To add all
layers, grouped: Python Console &gt; Show Editor &gt; open <code>qgis_open.py</code> &gt; Run.</li></ul>
<h2>MapServer</h2><ul>
<li>Put <code>{KIT_NAME}.map</code> next to <code>{KIT_NAME}.gpkg</code>; it publishes every table as WMS and WFS.
Test: <code>map2img -m {KIT_NAME}.map -o wells.png -l wells</code>.</li>
<li>Docker: <code>docker compose up</code> in the repository starts this app and MapServer together
(see <code>compose.yaml</code>).</li></ul>
<h2>GeoLibre</h2><ul>
<li>Files: open the GeoParquet files listed above.</li>
<li>Live: install the GeoLibre plug-in from <code>integrations/geolibre/licensing-rounds</code> (Manage Plugins),
choose Licensing Rounds &gt; Load from OGC API service, URL <code>{e(ogc)}</code>.</li></ul>
<p class="note">Large layers (wells) are paged by the service; clients fetch them in pages of up to 10,000.</p>"""
    return _page("Connect your GIS", body)


def create_app(layers_dir="layers", kit_dir=None, data=None, as_of=None):
    try:
        from fastapi import FastAPI, HTTPException, Request
        from fastapi.middleware.cors import CORSMiddleware
        from fastapi.responses import FileResponse, HTMLResponse
        from fastapi.staticfiles import StaticFiles
    except ImportError as exc:  # pragma: no cover
        raise ImportError('The app needs FastAPI: pip install ".[server]"') from exc
    from .blocks import load_round_blocks
    from .dashboard import build_html
    from .data_io import load_rounds
    from .ogcapi import create_app as ogc_app
    from .status import with_status
    from .webmap import build_webmap

    layers = _LayerCache(layers_dir)
    app = FastAPI(title=TITLE, description=__doc__.split("\n\n")[0])
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
    app.mount("/ogc", ogc_app(ogc_collections(layers, data, as_of), TITLE,
                              "Licensing rounds, blocks, country acreage systems, and awarded licences, wells, "
                              "pipelines, facilities and fields from official open data (OGC API - Features)."))
    if kit_dir and pathlib.Path(kit_dir).is_dir():
        app.mount("/kit", StaticFiles(directory=kit_dir), name="kit")
    cache = {}

    def rounds():
        return with_status(load_rounds(data), as_of)

    def cached(key, make):
        stamp = (layers.dir / "INDEX.json").stat().st_mtime if (layers.dir / "INDEX.json").exists() else 0
        if key not in cache or cache[key][0] != stamp:
            cache[key] = (stamp, make())
        return cache[key][1]

    @app.get("/", response_class=HTMLResponse)
    def home():
        return home_html(rounds(), layers.index(), _kit_manifest(kit_dir))

    @app.get("/map", response_class=HTMLResponse)
    def webmap():
        def make():
            s = rounds()
            return build_webmap(s, load_round_blocks(rounds=s), layers_index=layers.index() or None,
                                layers_base="/layers/")
        return cached("map", make)

    @app.get("/dashboard", response_class=HTMLResponse)
    def dashboard():
        return cached("dashboard", lambda: build_html(load_rounds(data), as_of, layers_index=layers.index() or None))

    @app.get("/setup", response_class=HTMLResponse)
    def setup(request: Request):
        return setup_html(str(request.base_url).rstrip("/"), _kit_manifest(kit_dir))

    @app.get("/layers/{name}")
    def layer_file(name: str):
        index = layers.index()
        allowed = {e.get("file", f"{k}.geojson.gz") for k, e in index.items()} | {"INDEX.json", "EXTENT_INDEX.json", "OPERATORS.json"}
        path = layers.dir / name
        if name not in allowed or not path.exists():
            raise HTTPException(404, "no such layer file")
        return FileResponse(path, media_type="application/json" if name.endswith(".json") else "application/gzip")

    @app.get("/health")
    def health():
        return {"ok": True, "layers": len(layers.index()), "kit": bool(_kit_manifest(kit_dir))}

    return app


def serve(app, host="127.0.0.1", port=8080):  # pragma: no cover
    import uvicorn
    uvicorn.run(app, host=host, port=port)
