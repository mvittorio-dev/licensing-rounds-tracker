"""QGIS plugin for Licensing Rounds.

Menu Plugins > Licensing Rounds:
* Open GIS kit...: adds every table of a GIS kit folder (bidrounds gis-kit, or the kit download),
  grouped and styled (runs the kit's qgis_open.py).
* Connect to service...: adds layers from a bidrounds OGC API - Features service
  (``bidrounds app``: URL ending in /ogc; ``bidrounds serve``: the root URL). Pick all layers or one kind.
* Build layers locally: rounds and blocks from the bidrounds package installed in QGIS's Python.
"""
import json
import os
import runpy
import tempfile
import urllib.request

from qgis.core import QgsDataSourceUri, QgsProject, QgsVectorLayer
from qgis.PyQt.QtWidgets import QAction, QFileDialog, QInputDialog, QLineEdit, QMessageBox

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
MENU = "&Licensing Rounds"
DEFAULT_URL = "http://127.0.0.1:8080/ogc"
CHOICES = ["Rounds, blocks and countries", "All layers", "licences", "wells", "pipelines", "facilities", "fields"]


class Plugin:
    def __init__(self, iface):
        self.iface, self.actions = iface, []

    def initGui(self):
        for label, slot in (("Open GIS kit...", self.open_kit), ("Connect to service...", self.connect_service),
                            ("Build layers locally", self.build_local)):
            action = QAction(label, self.iface.mainWindow())
            action.triggered.connect(slot)
            self.iface.addPluginToMenu(MENU, action)
            self.actions.append(action)

    def unload(self):
        for action in self.actions:
            self.iface.removePluginMenu(MENU, action)

    def connect_service(self):
        url, ok = QInputDialog.getText(self.iface.mainWindow(), "Licensing Rounds",
                                       "OGC API - Features root URL:", text=DEFAULT_URL)
        if not ok or not url:
            return
        user, _ = QInputDialog.getText(self.iface.mainWindow(), "Licensing Rounds",
                                       "Username (leave empty if the service is open):")
        pwd = ""
        if user:
            pwd, _ = QInputDialog.getText(self.iface.mainWindow(), "Licensing Rounds", "Password:",
                                          QLineEdit.Password)
        choice, ok = QInputDialog.getItem(self.iface.mainWindow(), "Licensing Rounds", "Layers to add:",
                                          CHOICES, 0, False)
        if not ok:
            return
        for layer in self._collections(url, user, pwd, choice):
            uri = QgsDataSourceUri()
            uri.setParam("url", url.rstrip("/"))
            uri.setParam("typename", layer["id"])
            if user:
                uri.setUsername(user)
                uri.setPassword(pwd)
            vl = QgsVectorLayer(uri.uri(False), layer["title"], "OAPIF")
            if vl.isValid():
                _scale(vl, layer)
                QgsProject.instance().addMapLayer(vl)
            else:
                QMessageBox.warning(None, "Licensing Rounds", f"Could not load {layer['id']} from {url}")

    def open_kit(self):
        folder = QFileDialog.getExistingDirectory(self.iface.mainWindow(), "GIS kit folder (with kit.json)")
        if not folder:
            return
        script = os.path.join(folder, "qgis_open.py")
        if not os.path.exists(script):
            QMessageBox.warning(None, "Licensing Rounds", "No qgis_open.py in that folder: is it a GIS kit folder?")
            return
        runpy.run_path(script, init_globals={"KIT_DIR": folder})

    @staticmethod
    def _collections(url, user, pwd, choice):
        """Collections of the service matching the choice; falls back to the two round layers."""
        req = urllib.request.Request(url.rstrip("/") + "/collections", headers={"Accept": "application/json"})
        if user:
            import base64
            req.add_header("Authorization", "Basic " + base64.b64encode(f"{user}:{pwd}".encode()).decode())
        try:
            cols = json.load(urllib.request.urlopen(req, timeout=60))["collections"]
        except Exception:
            return LAYERS
        out = []
        for c in cols:
            kw = c.get("keywords") or []
            if (choice == "All layers" or (choice in kw) or
                    (choice.startswith("Rounds") and c["id"].startswith("licensing_"))):
                out.append({"id": c["id"], "title": c.get("title", c["id"]),
                            "min_scale": 2000000 if "wells" in kw else None})
        return out

    def build_local(self):
        try:
            from bidrounds.gis_layers import build_layer
        except ImportError:
            QMessageBox.warning(None, "Licensing Rounds",
                                "Install the bidrounds package into QGIS's Python first "
                                "(e.g. from the OSGeo4W shell: pip install <repo folder>).")
            return
        folder = tempfile.mkdtemp()
        for layer in LAYERS:
            path = os.path.join(folder, layer["id"] + ".geojson")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(build_layer(layer["id"]), f)
            vl = QgsVectorLayer(path, layer["title"], "ogr")
            _scale(vl, layer)
            QgsProject.instance().addMapLayer(vl)


def _scale(vl, layer):
    """Show detailed layers (e.g. block polygons) only when zoomed in past 1:min_scale."""
    if layer.get("min_scale"):
        vl.setScaleBasedVisibility(True)
        vl.setMinimumScale(layer["min_scale"])
