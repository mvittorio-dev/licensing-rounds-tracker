"""Generic connectors for external software (data platforms, document systems, GIS portals).

Commercial E&P data platforms (for example Kadme LUMIN) document their APIs for customers
only, so this module does not target any product's endpoints. It offers two routes that
work with most systems:

1. ``export_package``: writes a self-describing folder (GeoPackage or GeoJSON layers,
   CSV tables and a ``metadata.json``) for a location that the target system already
   crawls or ingests, such as a file share or object-storage bucket.
2. ``RestPusher``: posts records as JSON batches to an HTTP endpoint you configure from
   the target system's API documentation: URL, auth header, field names.
   It defaults to a dry run that only shows what it would send.

Neither route has been tested against a specific commercial product. Check the field
mapping with the administrator of the target system before using it in production.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import urllib.request
from dataclasses import dataclass, field

import pandas as pd


def _records(df: pd.DataFrame) -> list[dict]:
    d = pd.DataFrame(df.drop(columns="geometry")) if "geometry" in df else df
    out = json.loads(d.to_json(orient="records", date_format="iso"))
    return out


def export_package(out_dir, tables: dict, layers: dict | None = None, title="Licensing rounds",
                   description="", source="licensing-rounds-tracker", licence="See source_url per record",
                   keywords=("oil and gas", "licensing round", "exploration")) -> pathlib.Path:
    """Write tables (DataFrames) and layers (GeoDataFrames or GeoJSON dicts) plus metadata."""
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for name, df in tables.items():
        p = out / f"{name}.csv"
        (pd.DataFrame(df.drop(columns="geometry")) if "geometry" in df else df).to_csv(p, index=False)
        files.append({"name": name, "file": p.name, "type": "table", "rows": len(df)})
    for name, layer in (layers or {}).items():
        if isinstance(layer, dict):
            p = out / f"{name}.geojson"
            p.write_text(json.dumps(layer))
            n = len(layer.get("features", []))
        else:
            try:
                p = out / f"{name}.gpkg"
                layer.to_file(p, layer=name, driver="GPKG")
            except Exception:  # pragma: no cover - no GDAL GPKG driver
                p = out / f"{name}.geojson"
                layer.to_file(p, driver="GeoJSON")
            n = len(layer)
        files.append({"name": name, "file": p.name, "type": "layer", "crs": "EPSG:4326", "features": n})
    meta = {"title": title, "description": description, "source": source, "licence": licence,
            "keywords": list(keywords), "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "files": files}
    (out / "metadata.json").write_text(json.dumps(meta, indent=2))
    return out


@dataclass
class RestPusher:
    """POST records in batches to a configured HTTP endpoint.

    ``field_map`` renames columns to the target's field names; columns not in the map are
    dropped when ``only_mapped`` is true. The token is read from the environment variable
    named in ``token_env`` and sent as ``Authorization: <auth_scheme> <token>``.
    """
    url: str
    field_map: dict = field(default_factory=dict)
    token_env: str = "CONNECTOR_TOKEN"
    auth_scheme: str = "Bearer"
    batch_size: int = 200
    only_mapped: bool = True
    dry_run: bool = True
    extra_headers: dict = field(default_factory=dict)

    @classmethod
    def from_config(cls, path) -> "RestPusher":
        return cls(**json.loads(pathlib.Path(path).read_text()))

    def payloads(self, df: pd.DataFrame) -> list[list[dict]]:
        recs = []
        for r in _records(df):
            m = {self.field_map.get(k, k): v for k, v in r.items()
                 if (k in self.field_map or not self.only_mapped)}
            recs.append(m)
        return [recs[i:i + self.batch_size] for i in range(0, len(recs), self.batch_size)]

    def push(self, df: pd.DataFrame, sender=None) -> list[int]:
        """Send the batches; returns HTTP status codes (empty list on a dry run)."""
        batches = self.payloads(df)
        if self.dry_run:
            print(f"dry run: {len(batches)} batch(es) to {self.url}; first record:")
            print(json.dumps(batches[0][0] if batches and batches[0] else {}, indent=2)[:2000])
            return []
        token = os.environ.get(self.token_env)
        if not token:
            raise RuntimeError(f"set the {self.token_env} environment variable")
        headers = {"Content-Type": "application/json",
                   "Authorization": f"{self.auth_scheme} {token}"} | self.extra_headers
        send = sender or (lambda req: urllib.request.urlopen(req, timeout=60).status)
        codes = []
        for b in batches:
            req = urllib.request.Request(self.url, data=json.dumps(b).encode(), headers=headers, method="POST")
            codes.append(send(req))
        return codes
