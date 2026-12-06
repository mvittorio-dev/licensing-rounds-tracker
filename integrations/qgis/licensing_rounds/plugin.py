"""QGIS plugin for Licensing Rounds. Not exercised by CI (needs a QGIS install)."""
import json
import os
import tempfile

from qgis.core import QgsDataSourceUri, QgsProject, QgsVectorLayer
from qgis.PyQt.QtWidgets import QAction, QInputDialog, QLineEdit, QMessageBox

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
DEFAULT_URL = "http://127.0.0.1:8080"


class Plugin:
    def __init__(self, iface):
        self.iface, self.actions = iface, []

    def initGui(self):
        for label, slot in (("Connect to service...", self.connect_service),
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
        for layer in LAYERS:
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
