"""Command line: ``bidrounds validate | status | ics | dashboard | export | serve``."""
from __future__ import annotations

import argparse
import pathlib
import sys

import pandas as pd

from . import gis_layers
from .dashboard import build_html
from .data_io import load_rounds, validate
from .gisio import export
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
    sv = sub.add_parser("serve", help="run the OGC API - Features service")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8080)
    a = p.parse_args(argv)

    df = load_rounds(a.data)
    if a.cmd == "validate":
        issues = validate(df)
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
