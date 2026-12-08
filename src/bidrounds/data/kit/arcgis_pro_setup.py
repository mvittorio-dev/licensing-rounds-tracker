r"""ArcGIS Pro: load the licensing tracker GIS kit into a file geodatabase and a styled map.

Run in ArcGIS Pro's Python window (Analysis > Python > Python Window):

    KIT_DIR = r"C:\path\to\kit"
    exec(open(KIT_DIR + r"\arcgis_pro_setup.py").read())

or from the ArcGIS Pro command prompt (propy) with a project:

    propy arcgis_pro_setup.py --aprx "C:\Projects\Licensing.aprx"

What it does:
1. copies every table of licensing_tracker.gpkg into licensing_tracker.gdb (next to the kit,
   or --gdb), replacing an older copy, so the data are editable and fast in ArcGIS;
2. adds a map "Licensing tracker" to the project with one layer per table, coloured by the
   same classes as the web map (status / acreage system / status group, from kit.json).

Requires ArcGIS Pro 3.x. Not tested in this project's CI (no ArcGIS licence there); please report
problems at https://github.com/mvittorio-dev/licensing-rounds-tracker/issues.
"""
import argparse
import json
import os
import sys

import arcpy

if globals().get("KIT_DIR"):          # run with exec() in the Python window
    KIT = globals()["KIT_DIR"]
else:
    try:
        KIT = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        KIT = os.getcwd()
MAP_NAME = "Licensing tracker"
ORDER = ["countries", "licences", "fields", "blocks", "pipelines", "facilities", "wells", "rounds"]


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [100]


def copy_to_gdb(kit, gdb):
    manifest = json.load(open(os.path.join(kit, "kit.json"), encoding="utf-8"))
    gpkg = os.path.join(kit, manifest["gpkg"])
    folder, name = os.path.split(gdb)
    if arcpy.Exists(gdb):
        arcpy.management.Delete(gdb)
    arcpy.management.CreateFileGDB(folder, name)
    for table in manifest["tables"]:
        src = os.path.join(gpkg, "main." + table)
        arcpy.conversion.ExportFeatures(src, os.path.join(gdb, table))
        arcpy.AddMessage("copied " + table)
    return manifest


def style_layer(lyr, style):
    sym = lyr.symbology
    if not hasattr(sym, "renderer"):
        return
    sym.updateRenderer("UniqueValueRenderer")
    sym.renderer.fields = [style["field"]]
    for group in sym.renderer.groups:
        for item in group.items:
            value = item.values[0][0] if item.values and item.values[0] else None
            color = style["colors"].get(value)
            if not color:
                continue
            item.symbol.color = {"RGB": _rgb(color)}
            if lyr.isFeatureLayer and arcpy.Describe(lyr.dataSource).shapeType == "Polygon":
                item.symbol.color = {"RGB": _rgb(color)[:3] + [35]}
                item.symbol.outlineColor = {"RGB": _rgb(color)}
            item.label = str(value)
    lyr.symbology = sym


def add_map(aprx, gdb, manifest):
    for m in aprx.listMaps(MAP_NAME):
        aprx.deleteItem(m)
    m = aprx.createMap(MAP_NAME, "MAP")
    names = sorted(manifest["tables"], key=lambda n: next((i for i, o in enumerate(ORDER) if n.startswith(o)), 99))
    for table in names:      # added bottom-up, so polygons end under lines and points
        lyr = m.addDataFromPath(os.path.join(gdb, table))
        lyr.name = manifest["tables"][table]["title"]
        style = manifest.get("styles", {}).get(table)
        if style:
            try:
                style_layer(lyr, style)
            except Exception as exc:  # symbology is a convenience; keep the data
                arcpy.AddWarning(f"{table}: default symbology kept ({exc})")
    return m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", default=KIT, help="kit folder (with kit.json and the .gpkg)")
    ap.add_argument("--gdb", help="output file geodatabase (default: <kit>/licensing_tracker.gdb)")
    ap.add_argument("--aprx", default="CURRENT", help='ArcGIS Pro project, or "CURRENT" in the Python window')
    a = ap.parse_args(argv)
    gdb = a.gdb or os.path.join(a.kit, "licensing_tracker.gdb")
    manifest = copy_to_gdb(a.kit, gdb)
    aprx = arcpy.mp.ArcGISProject(a.aprx)
    add_map(aprx, gdb, manifest)
    if a.aprx != "CURRENT":
        aprx.save()
    print(f"Done: {len(manifest['tables'])} layers in {gdb}, map '{MAP_NAME}'.")


if __name__ == "__main__":
    main([] if globals().get("KIT_DIR") else sys.argv[1:])
