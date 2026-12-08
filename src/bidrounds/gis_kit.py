"""GIS kit: all the data in one GeoPackage, plus ready-made setups for desktop and server GIS.

``build_kit(out_dir)`` writes::

    licensing_tracker.gpkg     every layer, styled for QGIS (styles stored in the GeoPackage)
    parquet/<table>.parquet    the same tables as GeoParquet (GeoLibre and other cloud-native tools)
    licensing_tracker.map      MapServer mapfile (WMS and WFS) reading the GeoPackage
    arcgis_pro_setup.py        ArcGIS Pro: copy into a file geodatabase and add styled layers
    arcgis_publish.py          ArcGIS Enterprise / ArcGIS Server: publish the styled map
    qgis_open.py               QGIS: open every table in grouped, styled layers (Python console)
    kit.json                   what is inside: tables, counts, geometry, sources, dates
    README.md                  how to use the kit in each product

Tables in the GeoPackage (all WGS 84, EPSG:4326):

* ``rounds`` (points), ``blocks`` (polygons), ``countries`` (polygons: how each country awards
  acreage and how to apply);
* one table per kind of context layer (``licences``, ``wells``, ``pipelines``, ``facilities``,
  ``fields``; split by geometry when a kind mixes points, lines and polygons), with the standard
  columns of ``bidrounds.layers``: name, status as published, status group, operator, country,
  source, ``feature_url`` (the official record) and ``source_table``;
* one table per source layer (``src_<layer_id>``) with every column of the official source table,
  as published (``per_source=False`` leaves these out).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import shutil
import sqlite3
from importlib import resources
from xml.sax.saxutils import escape, quoteattr

import pandas as pd

KIT_NAME = "licensing_tracker"
STANDARD = ["feature_name", "feature_status", "status_group", "operator", "country", "kind", "layer_id",
            "source", "source_layer", "feature_url", "feature_url_kind", "retrieved"]
FAMILY = {"Point": "points", "MultiPoint": "points", "LineString": "lines", "MultiLineString": "lines",
          "Polygon": "polygons", "MultiPolygon": "polygons"}
KIND_TITLES = {"licences": "Awarded licences and leases", "wells": "Wells", "pipelines": "Pipelines",
               "facilities": "Facilities and platforms", "fields": "Oil and gas fields"}
SCRIPTS = ["arcgis_pro_setup.py", "arcgis_publish.py", "qgis_open.py"]


# ---------------------------------------------------------------- tables
def _gpd():
    try:
        return __import__("geopandas")
    except ImportError as exc:  # pragma: no cover
        raise ImportError('The GIS kit needs geopandas: pip install ".[gis]"') from exc


def _safe_columns(g):
    """Column names a GeoPackage and a file geodatabase accept: unique without regard to case,
    and no column called ``fid`` (the GeoPackage feature id)."""
    seen, names = set(), {}
    for c in g.columns:
        if c == "geometry":
            continue
        n = "source_fid" if c.lower() == "fid" else c
        base, i = n, 2
        while n.lower() in seen:
            n, i = f"{base}_{i}", i + 1
        seen.add(n.lower())
        names[c] = n
    return g.rename(columns=names)


def _to_multi(gdf):
    """One geometry type per table, as GIS servers expect: lines and polygons become Multi*;
    points stay points unless the table has multipoints."""
    from shapely.geometry import MultiLineString, MultiPoint, MultiPolygon
    types = set(gdf.geom_type)
    if types <= {"Point"}:
        return gdf
    wrap = {"Point": MultiPoint, "LineString": MultiLineString, "Polygon": MultiPolygon}
    gdf = gdf.copy()
    gdf["geometry"] = [wrap[g.geom_type]([g]) if g.geom_type in wrap else g for g in gdf.geometry]
    return gdf


def _fc_to_gdf(fc):
    gpd = _gpd()
    if not fc["features"]:
        return gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs="EPSG:4326")
    g = gpd.GeoDataFrame.from_features(fc["features"], crs="EPSG:4326")
    ids = [f.get("id") for f in fc["features"]]
    if any(i is not None for i in ids) and "id" not in g.columns:
        g.insert(0, "id", [None if i is None else str(i) for i in ids])
    return g


def _src_name(layer_id: str) -> str:
    return "src_" + re.sub(r"[^0-9a-z]+", "_", layer_id.lower()).strip("_")


def context_tables(layers_dir, per_source: bool = True) -> dict:
    """Merge the context layers in ``layers_dir`` (INDEX.json + *.geojson.gz) into one table per
    kind and geometry family. Returns {table_name: GeoDataFrame}."""
    from .layers import read_layer
    layers_dir = pathlib.Path(layers_dir)
    idx_path = layers_dir / "INDEX.json"
    if not idx_path.exists():
        return {}
    index = json.loads(idx_path.read_text())
    parts, per = {}, {}
    for lid, e in sorted(index.items()):
        path = layers_dir / e.get("file", f"{lid}.geojson.gz")
        if not path.exists():
            continue
        g = read_layer(path)
        g = g[g.geometry.notna() & ~g.geometry.is_empty]
        if not len(g):
            continue
        extra = [c for c in g.columns if c not in STANDARD and c != "geometry"]
        std = g.reindex(columns=STANDARD + ["geometry"])
        std.insert(len(STANDARD), "source_table", _src_name(lid))
        for fam, sub in std.groupby(std.geom_type.map(FAMILY).fillna("other")):
            if fam == "other":
                continue
            parts.setdefault((e["kind"], fam), []).append(sub)
        if per_source:
            per[_src_name(lid)] = _safe_columns(g)
    gpd = _gpd()
    out = {}
    for kind in KIND_TITLES:
        fams = sorted(f for k, f in parts if k == kind)
        for fam in fams:
            g = gpd.GeoDataFrame(pd.concat(parts[(kind, fam)], ignore_index=True), geometry="geometry", crs="EPSG:4326")
            out[kind if len(fams) == 1 else f"{kind}_{fam}"] = _to_multi(g)
    for name, g in per.items():   # per-source tables: one geometry family each, or split
        fams = g.geom_type.map(FAMILY)
        for fam in sorted(fams.dropna().unique()):
            out[name if fams.nunique() == 1 else f"{name}_{fam}"] = _to_multi(g[fams == fam])
    return out


def kit_tables(layers_dir="layers", data=None, as_of=None, per_source=True) -> dict:
    from . import gis_layers
    t = {"rounds": _fc_to_gdf(gis_layers.build_layer("licensing_rounds", data, as_of)),
         "blocks": _to_multi(_fc_to_gdf(gis_layers.build_layer("licensing_blocks", data, as_of))),
         "countries": _to_multi(_fc_to_gdf(gis_layers.build_layer("licensing_countries", data, as_of)))}
    t.update(context_tables(layers_dir, per_source))
    return t


# ---------------------------------------------------------------- styles
def _rgb(hexcolor: str):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def table_style(name: str, gdf) -> dict:
    """Classification used by every product: field, {value: colour}, geometry family."""
    from .countries import SYSTEM_COLORS
    from .layers import GROUP_COLORS
    from .plots import COLORS
    fam = FAMILY.get(gdf.geom_type.iloc[0], "points") if len(gdf) else "points"
    if name == "rounds":
        field, colors = "status", COLORS
    elif name == "blocks":
        field, colors = "status", COLORS
    elif name == "countries":
        field, colors = "acreage_system", SYSTEM_COLORS
    else:
        field = "status_group"
        present = list(gdf["status_group"].dropna().unique()) if "status_group" in gdf else []
        colors = {g: GROUP_COLORS.get(g, "#6baed6") for g in sorted(present, key=lambda g: (g not in GROUP_COLORS, g))}
    if field in gdf:
        counts = gdf[field].value_counts().to_dict()
        colors = {v: c for v, c in colors.items() if v in counts} or colors
    else:
        counts = {}
    return {"field": field, "colors": colors, "family": fam, "counts": counts}


def _qml_symbol(i, fam, hexcolor, outline="#ffffff"):
    r, g, b = _rgb(hexcolor)
    if fam == "points":
        props = {"name": "circle", "color": f"{r},{g},{b},255", "outline_color": "255,255,255,255",
                 "outline_width": "0.2", "size": "2.4", "size_unit": "MM"}
        cls, typ = "SimpleMarker", "marker"
    elif fam == "lines":
        props = {"line_color": f"{r},{g},{b},255", "line_width": "0.5", "line_width_unit": "MM",
                 "line_style": "solid", "capstyle": "round", "joinstyle": "round"}
        cls, typ = "SimpleLine", "line"
    else:
        props = {"color": f"{r},{g},{b},90", "outline_color": f"{r},{g},{b},255", "outline_width": "0.3",
                 "outline_width_unit": "MM", "style": "solid", "outline_style": "solid"}
        cls, typ = "SimpleFill", "fill"
    p = "".join(f'<prop k={quoteattr(k)} v={quoteattr(v)}/>' for k, v in props.items())
    return (f'<symbol type="{typ}" name="{i}" alpha="1" clip_to_extent="1" force_rhr="0">'
            f'<layer class="{cls}" enabled="1" locked="0" pass="0">{p}</layer></symbol>')


def qml(style: dict) -> str:
    """QGIS style (.qml): categorised renderer on the style field, with a map tip that links to
    the official record."""
    cats, syms = [], []
    for i, (v, c) in enumerate(style["colors"].items()):
        n = style["counts"].get(v)
        label = f"{v} ({n:,})" if n else v
        cats.append(f'<category symbol="{i}" value={quoteattr(v)} label={quoteattr(label)} render="true"/>')
        syms.append(_qml_symbol(i, style["family"], c))
    i = len(cats)
    cats.append(f'<category symbol="{i}" value="" label="other" render="true"/>')
    syms.append(_qml_symbol(i, style["family"], "#6baed6"))
    link = "feature_url" if style["field"] == "status_group" else "source_url"
    tip = (f'<b>[% coalesce("feature_name", "round_name", "block_id", "country") %]</b><br>'
           f'[% "{style["field"]}" %]<br><a href="[% "{link}" %]">official record / source</a>')
    return ("<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n"
            '<qgis version="3.28.0" styleCategories="Symbology|MapTips">\n'
            f'<renderer-v2 type="categorizedSymbol" attr={quoteattr(style["field"])} forceraster="0" '
            'symbollevels="0" enableorderby="0">'
            f'<categories>{"".join(cats)}</categories><symbols>{"".join(syms)}</symbols></renderer-v2>\n'
            f'<mapTip>{escape(tip)}</mapTip>\n</qgis>\n')


def _write_qgis_styles(gpkg: pathlib.Path, styles: dict):
    """Store default styles in the GeoPackage's ``layer_styles`` table, which QGIS reads when a
    layer is added (no plug-in needed). Other software ignores the table."""
    con = sqlite3.connect(gpkg)
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS layer_styles (
            id INTEGER PRIMARY KEY AUTOINCREMENT, f_table_catalog TEXT(256), f_table_schema TEXT(256),
            f_table_name TEXT(256), f_geometry_column TEXT(256), styleName TEXT(30), styleQML TEXT,
            styleSLD TEXT, useAsDefault BOOLEAN, description TEXT, owner TEXT(30), ui TEXT(30),
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("DELETE FROM layer_styles")
        for name, st in styles.items():
            con.execute("INSERT INTO layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, "
                        "styleName, styleQML, styleSLD, useAsDefault, description, owner, ui) "
                        "VALUES ('', '', ?, 'geom', ?, ?, '', 1, ?, '', '')",
                        (name, f"{name} by {st['field']}", qml(st), f"Coloured by {st['field']}"))
        con.commit()
    finally:
        con.close()


def mapfile(styles: dict, titles: dict, gpkg_name: str) -> str:
    """MapServer 8 mapfile: one LAYER per table, classes by the style field, WMS and WFS on."""
    def q(s):
        return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'
    out = ["MAP", f"  NAME {q(KIT_NAME)}", "  EXTENT -180 -90 180 90", "  SIZE 1200 600", "  UNITS DD",
           "  SHAPEPATH \".\"", "  IMAGETYPE png", "  IMAGECOLOR 255 255 255",
           '  PROJECTION "init=epsg:4326" END',
           "  SYMBOL NAME \"circle\" TYPE ELLIPSE POINTS 1 1 END FILLED TRUE END",
           "  WEB", "    METADATA",
           '      "ows_title" "Oil and gas licensing tracker"',
           '      "ows_abstract" "Licensing rounds, blocks, country acreage systems, and awarded licences, wells, '
           'pipelines, facilities and fields from official open data. Every feature links to its source."',
           '      "ows_srs" "EPSG:4326 EPSG:3857 EPSG:3395"',
           '      "ows_enable_request" "*"',
           '      "wms_feature_info_mime_type" "text/html"',
           "    END", "  END"]
    sizes = {"points": 5, "lines": 1.2, "polygons": 0.6}
    for name, st in styles.items():
        fam = st["family"]
        typ = {"points": "POINT", "lines": "LINE", "polygons": "POLYGON"}[fam]
        out += ["  LAYER", f"    NAME {q(name)}", f"    TYPE {typ}", "    STATUS ON",
                "    CONNECTIONTYPE OGR", f"    CONNECTION {q(gpkg_name)}", f"    DATA {q(name)}",
                '    PROJECTION "init=epsg:4326" END', '    TEMPLATE "void"',
                "    METADATA", f'      "ows_title" {q(titles.get(name, name))}',
                '      "gml_include_items" "all"', '      "wms_include_items" "all"',
                '      "gml_types" "auto"', '      "wfs_getfeature_formatlist" "geojson"',
                "    END", f"    CLASSITEM {q(st['field'])}"]
        if name == "wells":
            out.append("    MAXSCALEDENOM 10000000")
        for v, c in list(st["colors"].items()) + [(None, "#6baed6")]:
            r, g, b = _rgb(c)
            out += ["    CLASS", f"      NAME {q(v if v is not None else 'other')}"]
            if v is not None:
                out.append(f"      EXPRESSION {q(v)}")
            if fam == "points":
                out += ["      STYLE", '        SYMBOL "circle"', f"        SIZE {sizes[fam]}",
                        f"        COLOR {r} {g} {b}", "        OUTLINECOLOR 255 255 255", "      END"]
            elif fam == "lines":
                out += ["      STYLE", f"        WIDTH {sizes[fam]}", f"        COLOR {r} {g} {b}", "      END"]
            else:
                out += ["      STYLE", f"        COLOR {r} {g} {b}", "        OPACITY 35", "      END",
                        "      STYLE", f"        OUTLINECOLOR {r} {g} {b}", f"        WIDTH {sizes[fam]}", "      END"]
            out.append("    END")
        out.append("  END")
    out += ["  OUTPUTFORMAT", '    NAME "geojson"', '    DRIVER "OGR/GEOJSON"', '    MIMETYPE "application/json"',
            '    FORMATOPTION "FORM=SIMPLE"', '    FORMATOPTION "STORAGE=memory"', "  END", "END", ""]
    return "\n".join(out)


# ---------------------------------------------------------------- build
def _titles(tables, layers_dir) -> dict:
    t = {"rounds": "Licensing rounds", "blocks": "Blocks offered or bid in licensing rounds",
         "countries": "How each country awards acreage, and how to apply (generalised 1:110m outlines, for colouring only)"}
    for name in tables:
        base = name.split("_")[0]
        if base in KIND_TITLES and name not in t:
            t[name] = KIND_TITLES[base] + (f" ({name.split('_', 1)[1]})" if "_" in name else "")
    idx = pathlib.Path(layers_dir) / "INDEX.json"
    if idx.exists():
        for lid, e in json.loads(idx.read_text()).items():
            key = _src_name(lid)
            for name in tables:
                if name == key or name.startswith(key + "_"):
                    t[name] = e.get("title", lid)
    return t


def _readme(manifest: dict) -> str:
    rows = "\n".join(f"| `{n}` | {m['title']} | {m['geometry']} | {m['features']:,} |"
                     for n, m in manifest["tables"].items())
    return f"""# Oil and gas licensing tracker: GIS kit

Built {manifest['built']} from https://github.com/mvittorio-dev/licensing-rounds-tracker.
All tables are in WGS 84 (EPSG:4326). Not official and not legal advice: every feature links to its
official record or source (`feature_url`, `source_url`); confirm with the authority before applying.

| Table | Content | Geometry | Features |
|---|---|---|---|
{rows}

## QGIS
Drag `{KIT_NAME}.gpkg` into QGIS (or Layer > Add Layer > Add Vector Layer). Each table loads with its
colours and a map tip linking to the official record, because the styles are stored in the GeoPackage.
To add everything at once, grouped: Plugins > Python Console > Show Editor, open `qgis_open.py`, Run
(or the QGIS plug-in in `integrations/qgis`: Plugins > Licensing Rounds > Open GIS kit). Tables
`src_*` hold every column of each official source table; the kind tables (`wells`, `licences`...)
have common columns across countries and `source_table` to find the full record.

## ArcGIS Pro
Add `{KIT_NAME}.gpkg` from the Catalog pane, or run `arcgis_pro_setup.py` in the Python window
(Analysis > Python) to copy every table into a file geodatabase and add styled layers to a new map:

    KIT_DIR = r"C:\\path\\to\\this\\folder"
    exec(open(KIT_DIR + r"\\arcgis_pro_setup.py").read())

The same is available as the "Load GIS Kit" tool of the toolbox in `integrations/arcgis_pro`.

## ArcGIS Enterprise / ArcGIS Server
After `arcgis_pro_setup.py`, publish the map from the ArcGIS Pro command prompt:

    propy arcgis_publish.py --aprx <project.aprx> --target federated --server https://<host>/server
    propy arcgis_publish.py --aprx <project.aprx> --target standalone --ags <connection.ags>

`federated` publishes a map image layer to a portal's federated server (sign in to the portal in
ArcGIS Pro first, or add `--portal` and `--user`); `standalone` publishes a map service to a
stand-alone ArcGIS Server (ArcGIS Pro 3.2 or later). Turn on WMS, WFS or OGC Features capabilities
in the server settings if you want them. Without publishing, ArcGIS Enterprise and ArcGIS Online
Map Viewer can also add the live service below as an OGC API - Features layer.

## MapServer
`{KIT_NAME}.map` serves every table as WMS and WFS (MapServer 8). Keep the mapfile next to the
GeoPackage. Command line test: `map2img -m {KIT_NAME}.map -o test.png -l wells`.
With Docker: see `compose.yaml` in the repository (service `mapserver`).

## GeoLibre
Open the `.parquet` files in `parquet/` (GeoParquet, one per table). For live data, use the
GeoLibre plug-in in `integrations/geolibre` with a running `bidrounds app` service.

## Live service instead of files
`bidrounds app` serves the same data as OGC API - Features at `/ogc` (ArcGIS Pro: Insert >
Connections > Server > New OGC API Server; QGIS: Add WFS / OGC API - Features Layer; ArcGIS
Enterprise / Online Map Viewer: Add layer from URL, OGC API - Features).
"""


def build_kit(out_dir, layers_dir="layers", data=None, as_of=None, per_source=True, parquet=True) -> dict:
    """Write the GIS kit to ``out_dir``; returns the manifest (also written as kit.json)."""
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tables = kit_tables(layers_dir, data, as_of, per_source)
    gpkg = out / f"{KIT_NAME}.gpkg"
    if gpkg.exists():
        gpkg.unlink()
    titles = _titles(tables, layers_dir)
    styles, manifest = {}, {"built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                            "gpkg": gpkg.name, "crs": "EPSG:4326", "tables": {}}
    if parquet:
        (out / "parquet").mkdir(exist_ok=True)
    for name, g in tables.items():
        if not len(g):
            continue
        g = g.copy()
        for c in g.columns:      # GeoPackage and ArcGIS want plain types
            if c != "geometry" and g[c].dtype == object:
                g[c] = g[c].map(lambda v: v if v is None or isinstance(v, str) or (isinstance(v, float) and pd.isna(v))
                                else json.dumps(v, default=str) if isinstance(v, (list, dict)) else str(v))
        g.to_file(gpkg, layer=name, driver="GPKG")
        if parquet:
            g.to_parquet(out / "parquet" / f"{name}.parquet")
        styles[name] = table_style(name, g)
        manifest["tables"][name] = {"title": titles.get(name, name), "features": int(len(g)),
                                    "geometry": str(g.geom_type.iloc[0]), "style_field": styles[name]["field"],
                                    "bbox": [round(float(v), 4) for v in g.total_bounds],
                                    "sources": sorted(g["source"].dropna().unique().tolist()) if "source" in g else []}
    _write_qgis_styles(gpkg, styles)
    (out / f"{KIT_NAME}.map").write_text(mapfile(styles, titles, gpkg.name), encoding="utf-8")
    kit_files = resources.files("bidrounds").joinpath("data/kit")
    for s in SCRIPTS:
        (out / s).write_text(kit_files.joinpath(s).read_text(encoding="utf-8"), encoding="utf-8")
    manifest["styles"] = {n: {"field": s["field"], "colors": s["colors"]} for n, s in styles.items()}
    (out / "kit.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "README.md").write_text(_readme(manifest), encoding="utf-8")
    return manifest


def zip_kit(kit_dir, zip_path) -> pathlib.Path:
    base = str(pathlib.Path(zip_path)).removesuffix(".zip")
    return pathlib.Path(shutil.make_archive(base, "zip", kit_dir))
