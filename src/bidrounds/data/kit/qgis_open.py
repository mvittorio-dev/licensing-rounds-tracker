"""QGIS: add every table of the licensing tracker GIS kit, grouped and styled.

In QGIS: Plugins > Python Console > Show Editor > Open Script... > this file > Run Script.
If QGIS does not tell the script where it is, it asks for the kit folder.

Headless (no QGIS window), to write a QGIS project file:

    python3 qgis_open.py --kit /path/to/kit --save /path/to/licensing_tracker.qgz

Each layer gets the style stored in the GeoPackage (layer_styles table): colours by status /
acreage system / status group, and a map tip with a link to the official record.
"""
import json
import os
import sys

from qgis.core import QgsLayerTreeGroup, QgsProject, QgsVectorLayer  # noqa: F401
from qgis.PyQt.QtXml import QDomDocument

GROUPS = [("Licensing rounds", ["rounds", "blocks"]),
          ("Licences, wells and pipelines (official open data)",
           ["wells", "facilities", "pipelines", "fields", "licences"]),
          ("Source layers", ["src_"]),
          ("Countries: how to apply", ["countries"])]


def _apply_db_style(layer):
    """Apply the default style stored in the GeoPackage, if any. Returns True when applied."""
    try:
        n, ids, names, descs, err = layer.listStylesInDatabase()
    except Exception:
        return False
    if not n:
        return False
    qml, err = layer.getStyleFromDatabase(ids[0])
    doc = QDomDocument()
    if not qml or not doc.setContent(qml):
        return False
    ok = layer.importNamedStyle(doc)
    ok = ok[0] if isinstance(ok, tuple) else ok
    layer.triggerRepaint()
    return bool(ok)


def load_kit(kit_dir, project=None):
    project = project or QgsProject.instance()
    manifest = json.load(open(os.path.join(kit_dir, "kit.json"), encoding="utf-8"))
    gpkg = os.path.join(kit_dir, manifest["gpkg"])
    root = project.layerTreeRoot()
    loaded = []
    for title, prefixes in GROUPS:
        names = [n for p in prefixes for n in manifest["tables"] if n == p or n.startswith(p if p.endswith("_") else p + "_")]
        if not names:
            continue
        old = root.findGroup(title)
        if old:
            root.removeChildNode(old)
        group = root.addGroup(title)
        for name in names:
            layer = QgsVectorLayer(f"{gpkg}|layername={name}", manifest["tables"][name]["title"], "ogr")
            if not layer.isValid():
                print(f"could not open {name}")
                continue
            styled = _apply_db_style(layer)
            project.addMapLayer(layer, False)
            group.addLayer(layer)
            loaded.append((name, layer, styled))
    return loaded


def _ask_folder():
    from qgis.PyQt.QtWidgets import QFileDialog
    return QFileDialog.getExistingDirectory(None, "Licensing tracker GIS kit folder (with kit.json)")


def _in_qgis():
    try:
        from qgis.utils import iface
        return iface is not None
    except Exception:
        return False


if _in_qgis():
    _kit = globals().get("KIT_DIR")
    if not _kit:
        try:
            _kit = os.path.dirname(os.path.abspath(__file__))
        except NameError:
            _kit = ""
    if not _kit or not os.path.exists(os.path.join(_kit, "kit.json")):
        _kit = _ask_folder()
    if _kit:
        _n = load_kit(_kit)
        print(f"Licensing tracker: {len(_n)} layers added from {_kit}")
elif __name__ == "__main__":
    import argparse

    from qgis.core import QgsApplication
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", required=True)
    ap.add_argument("--save", required=True, help="output .qgz or .qgs")
    a = ap.parse_args()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    qgs = QgsApplication([], False)
    qgs.initQgis()
    loaded = load_kit(a.kit)
    for name, layer, styled in loaded:
        print(f"{name}: {layer.featureCount()} features, renderer {layer.renderer().type()}, styled={styled}")
    QgsProject.instance().write(a.save)
    print("saved", a.save)
    qgs.exitQgis()
    sys.exit(0 if loaded and all(s for _, _, s in loaded) else 1)
