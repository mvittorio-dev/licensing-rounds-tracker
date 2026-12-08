# -*- coding: utf-8 -*-
"""ArcGIS Pro Python toolbox for Licensing Rounds.

Add it in ArcGIS Pro: Catalog pane > Toolboxes > Add Toolbox > select this .pyt file.

Tools
-----
* Load GIS Kit: copies every table of the GIS kit (``bidrounds gis-kit``, or the kit download)
  into a file geodatabase and adds a styled map "Licensing tracker" (rounds, blocks, countries,
  licences, wells, pipelines, facilities, fields). Same as running the kit's arcgis_pro_setup.py.
* Add Layers From Service: downloads one or more collections from a running
  Licensing Rounds OGC API - Features service (``bidrounds serve``) into feature classes.
* Build Layers Locally: runs the bidrounds package inside ArcGIS Pro's Python environment
  (clone the environment, then ``pip install`` this repository) and writes feature classes.

Note: ArcGIS Pro can also connect to the service directly, without this toolbox:
Insert > Connections > Server > New OGC API Server. The toolbox is useful when you want
editable feature classes in a geodatabase rather than a read-only service layer.
This file is not exercised by the repository's CI, which has no ArcGIS licence.
"""
import json
import os
import tempfile
import urllib.request

import arcpy

LAYERS = [
    {
        "id": "licensing_rounds",
        "title": "Oil and gas licensing rounds",
        "geometry": "POINT"
    },
    {
        "id": "licensing_blocks",
        "title": "Blocks offered or bid in licensing rounds",
        "geometry": "POLYGON",
        "min_scale": 5000000
    }
]
DEFAULT_URL = "http://127.0.0.1:8080"


def _fetch_all(url, collection, username=None, password=None):
    """Follow 'next' links of an OGC API - Features items endpoint (optional HTTP Basic auth)."""
    import base64
    headers = {}
    if username:
        token = base64.b64encode(f"{username}:{password or ''}".encode()).decode()
        headers["Authorization"] = "Basic " + token
    feats, nxt = [], f"{url.rstrip('/')}/collections/{collection}/items?limit=1000"
    while nxt:
        with urllib.request.urlopen(urllib.request.Request(nxt, headers=headers)) as resp:
            page = json.loads(resp.read().decode("utf-8"))
        feats.extend(page.get("features", []))
        nxt = next((l["href"] for l in page.get("links", []) if l.get("rel") == "next"), None)
    return {"type": "FeatureCollection", "features": feats}


def _to_feature_class(fc, out_fc, geometry):
    tmp = os.path.join(tempfile.mkdtemp(), "layer.geojson")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(fc, f)
    arcpy.conversion.JSONToFeatures(tmp, out_fc, geometry)
    return out_fc


def _add_to_map(path, min_scale=None):
    """Add to the open map; ``min_scale`` hides the layer when zoomed out beyond 1:min_scale."""
    try:
        aprx = arcpy.mp.ArcGISProject("CURRENT")
        if aprx.activeMap:
            lyr = aprx.activeMap.addDataFromPath(path)
            if min_scale and lyr is not None:
                lyr.minThreshold = min_scale
    except Exception:  # running outside an open project
        pass


class Toolbox:
    def __init__(self):
        self.label = "LicensingRounds"
        self.alias = "bidrounds"
        self.tools = [LoadGisKit, AddLayersFromService, BuildLayersLocally]


def _layer_param():
    p = arcpy.Parameter(displayName="Layers", name="layers", datatype="GPString",
                        parameterType="Required", direction="Input", multiValue=True)
    p.filter.type = "ValueList"
    p.filter.list = [l["id"] for l in LAYERS]
    p.value = [LAYERS[0]["id"]]
    return p


def _workspace_param():
    p = arcpy.Parameter(displayName="Output geodatabase", name="workspace", datatype="DEWorkspace",
                        parameterType="Required", direction="Input")
    p.value = arcpy.env.workspace
    return p


class LoadGisKit:
    def __init__(self):
        self.label = "Load GIS Kit"
        self.description = ("Copy the GIS kit's GeoPackage into a file geodatabase and add a styled map "
                            "'Licensing tracker' to the current project.")

    def getParameterInfo(self):
        kit = arcpy.Parameter(displayName="GIS kit folder (with kit.json)", name="kit", datatype="DEFolder",
                              parameterType="Required", direction="Input")
        gdb = arcpy.Parameter(displayName="Output file geodatabase (default: in the kit folder)", name="gdb",
                              datatype="DEWorkspace", parameterType="Optional", direction="Output")
        return [kit, gdb]

    def execute(self, parameters, messages):
        import runpy
        kit = parameters[0].valueAsText
        script = os.path.join(kit, "arcgis_pro_setup.py")
        if not os.path.exists(script):
            messages.addErrorMessage("No arcgis_pro_setup.py in that folder: is it a GIS kit folder?")
            raise arcpy.ExecuteError
        setup = runpy.run_path(script, init_globals={"KIT_DIR": kit}, run_name="kit_setup")
        gdb = parameters[1].valueAsText or os.path.join(kit, "licensing_tracker.gdb")
        manifest = setup["copy_to_gdb"](kit, gdb)
        setup["add_map"](arcpy.mp.ArcGISProject("CURRENT"), gdb, manifest)
        messages.addMessage(f"{len(manifest['tables'])} layers in {gdb}; map 'Licensing tracker' added.")


class AddLayersFromService:
    def __init__(self):
        self.label = "Add Layers From Service"
        self.description = "Copy OGC API - Features collections served by bidrounds into feature classes."

    def getParameterInfo(self):
        url = arcpy.Parameter(displayName="Service URL", name="url", datatype="GPString",
                              parameterType="Required", direction="Input")
        url.value = DEFAULT_URL
        user = arcpy.Parameter(displayName="Username (if the service requires login)", name="username",
                               datatype="GPString", parameterType="Optional", direction="Input")
        pwd = arcpy.Parameter(displayName="Password", name="password", datatype="GPStringHidden",
                              parameterType="Optional", direction="Input")
        return [url, _layer_param(), _workspace_param(), user, pwd]

    def execute(self, parameters, messages):
        url, ids, ws = parameters[0].valueAsText, parameters[1].values, parameters[2].valueAsText
        user, pwd = parameters[3].valueAsText, parameters[4].valueAsText
        for layer in [l for l in LAYERS if l["id"] in ids]:
            fc = _fetch_all(url, layer["id"], user, pwd)
            out = os.path.join(ws, arcpy.ValidateTableName(layer["id"], ws))
            _add_to_map(_to_feature_class(fc, out, layer["geometry"]), layer.get("min_scale"))
            messages.addMessage(f"{layer['title']}: {len(fc['features'])} features -> {out}")


class BuildLayersLocally:
    def __init__(self):
        self.label = "Build Layers Locally"
        self.description = "Run bidrounds in ArcGIS Pro's Python environment and write feature classes."

    def getParameterInfo(self):
        return [_layer_param(), _workspace_param()]

    def execute(self, parameters, messages):
        try:
            from bidrounds.gis_layers import build_layer
        except ImportError:
            messages.addErrorMessage("Install this repository into a clone of the ArcGIS Pro "
                                     "Python environment first (pip install <repo folder>).")
            raise
        ids, ws = parameters[0].values, parameters[1].valueAsText
        for layer in [l for l in LAYERS if l["id"] in ids]:
            fc = build_layer(layer["id"])
            out = os.path.join(ws, arcpy.ValidateTableName(layer["id"], ws))
            _add_to_map(_to_feature_class(fc, out, layer["geometry"]), layer.get("min_scale"))
            messages.addMessage(f"{layer['title']}: {len(fc['features'])} features -> {out}")
