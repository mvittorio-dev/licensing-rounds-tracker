"""Command line: ``bidrounds validate | status | ics | dashboard | export | serve | app | gis-kit`` and more."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import pandas as pd

from . import gis_layers
from .dashboard import build_html
from .data_io import load_rounds, validate
from .gisio import export
from .analytics import country_summary
from .status import to_ics, upcoming_deadlines, with_status


def main(argv=None):
    p = argparse.ArgumentParser(prog="bidrounds", description=__doc__)
    p.add_argument("--data", help="CSV with the dataset columns (default: shipped dataset)")
    p.add_argument("--as-of", help="status date YYYY-MM-DD (default: today)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate", help="check the dataset; exit 1 on problems")
    st = sub.add_parser("status", help="status table and upcoming deadlines")
    st.add_argument("--within", type=int, default=90)
    ic = sub.add_parser("ics", help="write an iCalendar file of deadlines and results")
    ic.add_argument("out")
    db = sub.add_parser("dashboard", help="write the offline HTML dashboard")
    db.add_argument("out")
    ex = sub.add_parser("export", help="write map layers for ArcGIS Pro / QGIS / GeoLibre")
    ex.add_argument("folder")
    ex.add_argument("--format", default="geojson", choices=["geojson", "gpkg", "parquet", "fgb"])
    sub.add_parser("countries", help="how each country awards acreage (table)")
    mp = sub.add_parser("map", help="world map of rounds (PNG)")
    mp.add_argument("out")
    pl = sub.add_parser("plan", help="bid-pipeline milestones from your tracker CSV")
    pl.add_argument("tracker", help="CSV with round_id, stage, owner, ... (see pipeline.COLUMNS)")
    pl.add_argument("--ics", help="also write the milestones to this iCalendar file")
    pl.add_argument("--within", type=int, default=30)
    df_ = sub.add_parser("diff", help="what changed between two dataset versions")
    df_.add_argument("old"); df_.add_argument("new")
    xl = sub.add_parser("excel", help="Excel workbook: rounds, country summary, upcoming deadlines")
    xl.add_argument("out")
    xl.add_argument("--tracker", help="include your bid tracker and its milestones")
    lu = sub.add_parser("connect", help="hand the data to external software: export a package or push via REST")
    lu.add_argument("--package", help="folder to write a self-describing data package to")
    lu.add_argument("--config", help="JSON config for RestPusher (see examples/config/connector.example.json)")
    lu.add_argument("--blocks", action="store_true", help="include the block polygons")
    wm = sub.add_parser("webmap", help="interactive HTML map: rounds, and block polygons when zoomed in")
    wm.add_argument("out")
    wm.add_argument("--blocks-dir", help="folder of <round_id>.geojson block files (default: shipped)")
    wm.add_argument("--block-zoom", type=int, default=5)
    wm.add_argument("--split-blocks", action="store_true",
                    help="for a hosted site: write blocks/<round_id>.json next to the page and load them on demand")
    wm.add_argument("--layers-dir", default="layers", help="folder with the context layers' INDEX.json (default: layers)")
    wm.add_argument("--layers-base", help="URL the page loads layer files from (default: the repository on GitHub)")
    bk = sub.add_parser("blocks", help="official block outlines: fetch from regulators or export")
    bk.add_argument("action", choices=["fetch", "export", "list", "probe", "inspect"])
    bk.add_argument("target", nargs="?", help="fetch: output folder; export: .gpkg/.parquet/.geojson/.fgb file; "
                                              "probe: URL of a GIS file or ArcGIS REST layer to describe; "
                                              "inspect: round id of a pdf_coordinates feed (shows the parse)")
    bk.add_argument("--field", action="append", help="probe: list the distinct values of this field (repeatable)")
    bk.add_argument("--round", action="append", help="only these round ids (repeatable)")
    ly = sub.add_parser("layers", help="awarded licences, wells, pipelines from official open data")
    ly.add_argument("action", choices=["fetch", "list", "coverage"])
    ly.add_argument("target", nargs="?", default="layers", help="folder for the layer files (default: layers)")
    ly.add_argument("--layer", action="append", help="fetch: only these layer ids (repeatable)")
    lu.add_argument("--send", action="store_true", help="actually POST (default is a dry run)")
    sc = sub.add_parser("shortlist", help="live rounds ranked by practical accessibility for a small company")
    sc.add_argument("--min-prep-days", type=int, default=45)
    sc.add_argument("--any-terrain", action="store_true", help="do not favour onshore acreage")
    sc.add_argument("--top", type=int, default=20)
    ol = sub.add_parser("outlines", help="per round: are block outlines available, and if not, why")
    ol.add_argument("--csv", help="write the table to this CSV file")
    sv = sub.add_parser("serve", help="run the OGC API - Features service")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8080)
    ap_ = sub.add_parser("app", help="web app: map, dashboard, OGC API for every layer, GIS set-up page")
    ap_.add_argument("--layers-dir", default="layers", help="folder with INDEX.json and the layer files")
    ap_.add_argument("--kit-dir", help="GIS kit folder to offer for download (see gis-kit)")
    ap_.add_argument("--host", default="127.0.0.1")
    ap_.add_argument("--port", type=int, default=8080)
    gk = sub.add_parser("gis-kit", help="GeoPackage, GeoParquet, MapServer mapfile, ArcGIS and QGIS scripts")
    gk.add_argument("out", help="output folder")
    gk.add_argument("--layers-dir", default="layers", help="folder with INDEX.json and the layer files")
    gk.add_argument("--no-source-tables", action="store_true",
                    help="leave out the per-source tables (src_*) with every original column")
    gk.add_argument("--no-parquet", action="store_true", help="do not write GeoParquet copies")
    gk.add_argument("--zip", help="also write the kit as this .zip file")
    a = p.parse_args(argv)

    df = load_rounds(a.data)
    if a.cmd == "validate":
        issues = validate(df)
        try:
            from .countries import load_countries, validate_countries
            c = load_countries()
            issues += validate_countries(c, df)
            print(f"{len(c)} countries checked")
        except FileNotFoundError:
            pass
        print("\n".join(issues) if issues else f"OK: {len(df)} rounds pass validation")
        return 1 if issues else 0
    if a.cmd == "status":
        s = with_status(df, a.as_of)
        cols = ["round_id", "status", "status_reported", "bid_deadline", "days_to_deadline", "needs_review"]
        with pd.option_context("display.width", 140, "display.max_rows", 500):
            print(s[cols].to_string(index=False))
            print(f"\nDeadlines in the next {a.within} days:")
            print(upcoming_deadlines(df, a.as_of, a.within).to_string(index=False))
        return 0
    if a.cmd == "ics":
        pathlib.Path(a.out).write_text(to_ics(df), newline="")
    elif a.cmd == "dashboard":
        pathlib.Path(a.out).write_text(build_html(df, a.as_of), encoding="utf-8")
    elif a.cmd == "export":
        for layer in gis_layers.LAYERS:
            out = export(gis_layers.build_layer(layer["id"], a.data, a.as_of),
                         pathlib.Path(a.folder) / f"{layer['id']}.{a.format}")
            print(out)
    elif a.cmd == "countries":
        from .countries import load_countries
        c = load_countries()
        with pd.option_context("display.width", 200, "display.max_colwidth", 70, "display.max_rows", 500):
            print(c[["country", "acreage_system", "regulator", "round_ids"]].to_string(index=False))
        print("\n" + c.acreage_system.value_counts().to_string())
    elif a.cmd == "map":
        from .maps import world_map
        from .countries import load_countries
        try:
            c = load_countries()
        except FileNotFoundError:
            c = None
        world_map(with_status(df, a.as_of), a.out, countries=c); print(a.out)
    elif a.cmd == "plan":
        from . import pipeline
        tr = pipeline.load(a.tracker)
        ms = pipeline.milestones(with_status(df, a.as_of), tr)
        today = a.as_of or pd.Timestamp.today().normalize()
        with pd.option_context("display.width", 160):
            print(pipeline.agenda(ms, today, a.within).to_string(index=False))
        if a.ics:
            pathlib.Path(a.ics).write_text(pipeline.milestones_ics(ms), newline=""); print(a.ics)
    elif a.cmd == "diff":
        from .changes import diff, to_markdown
        print(to_markdown(diff(load_rounds(a.old), load_rounds(a.new))))
    elif a.cmd == "excel":
        from .excel import to_excel
        s = with_status(df, a.as_of)
        extra = {"countries": country_summary(s).reset_index(),
                 "upcoming": upcoming_deadlines(df, a.as_of, 180)}
        if a.tracker:
            from . import pipeline
            tr = pipeline.load(a.tracker)
            extra |= {"bid_tracker": tr, "milestones": pipeline.milestones(s, tr)}
        print(to_excel(a.out, s, **extra))
    elif a.cmd == "connect":
        from .connectors.generic import RestPusher, export_package
        s = with_status(df, a.as_of)
        if a.package:
            layers = {"licensing_rounds": gis_layers.build_layer("licensing_rounds", a.data, a.as_of)}
            if a.blocks:
                from .blocks import load_round_blocks
                layers["licensing_blocks"] = load_round_blocks(rounds=s)
            print(export_package(a.package, {"licensing_rounds": s}, layers,
                                 description="Oil and gas licensing rounds and lease sales with source links"))
        if a.config:
            pusher = RestPusher.from_config(a.config)
            pusher.dry_run = not a.send
            print(pusher.push(s))
        if not (a.package or a.config):
            p.error("connect needs --package and/or --config")
    elif a.cmd == "webmap":
        from .blocks import load_round_blocks
        from .webmap import build_webmap
        s = with_status(df, a.as_of)
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        split = pathlib.Path(a.out).parent / "blocks" if a.split_blocks else None
        idx_path = pathlib.Path(a.layers_dir) / "INDEX.json"
        layers_index = json.loads(idx_path.read_text()) if idx_path.exists() else None
        kw = {"layers_base": a.layers_base} if a.layers_base else {}
        pathlib.Path(a.out).write_text(build_webmap(s, load_round_blocks(a.blocks_dir, s), block_zoom=a.block_zoom,
                                                    split_dir=split, layers_index=layers_index, **kw), encoding="utf-8")
        print(a.out)
    elif a.cmd == "blocks":
        from . import blocks as B
        if a.action == "fetch":
            man = B.fetch_blocks(a.target or "blocks", a.round)
            print(man.to_string(index=False))
            return 1 if (man["blocks"] == 0).all() else 0
        if a.action == "probe":
            print(B.probe(a.target, a.field or []))
            return 0
        if a.action == "inspect":
            from .pdfblocks import inspect
            for feed in [f for f in B._feeds() if f["round_id"] == a.target and f.get("type") == "pdf_coordinates"]:
                print(inspect(feed, B._download(feed["url"])))
            return 0
        g = B.load_round_blocks(rounds=with_status(df, a.as_of))
        if a.action == "list":
            print(B.block_summary(g).to_string())
        else:
            if not a.target:
                p.error("blocks export needs an output file")
            export(json.loads(g.to_json(na="drop")), a.target, "licensing_blocks"); print(a.target)
    elif a.cmd == "layers":
        from . import layers as LY
        if a.action == "fetch":
            man = LY.fetch_layers(a.target, a.layer)
            print(man.to_string(index=False))
            return 1 if man["features"].isna().all() else 0
        if a.action == "list":
            for fd in LY._feeds():
                print(f"{fd['layer_id']:24} {fd['kind']:10} {fd['title']}")
        else:
            print(LY.coverage(out_dir=a.target).to_string())
    elif a.cmd == "shortlist":
        from .availability import outline_status
        from .blocks import load_round_blocks
        from .smallco import shortlist
        s = with_status(df, a.as_of)
        t = shortlist(df, a.as_of, a.min_prep_days, outline_status(s, load_round_blocks(rounds=s)),
                      prefer_onshore=not a.any_terrain)
        print(t.head(a.top)[["access_score", "round_id", "country", "bid_deadline", "why"]].to_string(index=False))
    elif a.cmd == "outlines":
        from .availability import outline_status
        from .blocks import load_round_blocks
        s = with_status(df, a.as_of)
        t = outline_status(s, load_round_blocks(rounds=s))
        if a.csv:
            t.to_csv(a.csv, index=False); print(a.csv)
        else:
            print(t[["round_id", "outline_label", "n_blocks"]].to_string(index=False))
    elif a.cmd == "gis-kit":
        from .gis_kit import build_kit, zip_kit
        m = build_kit(a.out, a.layers_dir, a.data, a.as_of, per_source=not a.no_source_tables,
                      parquet=not a.no_parquet)
        for name, t in m["tables"].items():
            print(f"{name:32s} {t['geometry']:16s} {t['features']:>9,}")
        print(f"kit written to {a.out}")
        if a.zip:
            print(zip_kit(a.out, a.zip))
    elif a.cmd == "app":  # pragma: no cover
        from .app import create_app, serve as serve_app
        print(f"http://{a.host}:{a.port}/  (map /map, dashboard /dashboard, set-up /setup, OGC API /ogc)")
        serve_app(create_app(a.layers_dir, a.kit_dir, a.data, a.as_of), a.host, a.port)
    elif a.cmd == "serve":  # pragma: no cover
        from .ogcapi import serve
        serve(create_service(a.data), a.host, a.port)
    return 0


def create_service(data=None):
    from .ogcapi import create_app
    cols = {l["id"]: {"title": l["title"], "description": "Licensing rounds and lease sales",
                      "loader": (lambda lid=l["id"]: gis_layers.build_layer(lid, data))}
            for l in gis_layers.LAYERS}
    return create_app(cols, "Oil and gas licensing rounds",
                      "Source-linked licensing rounds and lease sales (OGC API - Features)")


if __name__ == "__main__":
    sys.exit(main())
