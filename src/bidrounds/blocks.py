"""Block outlines: load them from regulators, attach them to rounds, measure distances.

Regulators publish the blocks on offer as shapefiles, geodatabases or ArcGIS REST layers
(see ``sources.BLOCK_SOURCES``). This module reads any of those into one schema:

    block_id, round_id, country, name, area_km2, lon, lat, geometry (EPSG:4326)

Area is computed on an equal-area projection (EPSG:6933), so it is comparable between
countries. Needs the ``gis`` extra (geopandas).
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

EQUAL_AREA = "EPSG:6933"


def _gpd():
    try:
        import geopandas as gpd
    except ImportError as e:  # pragma: no cover
        raise ImportError('block tools need geopandas: pip install ".[gis]"') from e
    return gpd


def standardize(gdf, id_field: str, round_id: str | None = None, country: str | None = None,
                name_field: str | None = None):
    """Map a regulator's block layer onto the common schema."""
    gdf = gdf.to_crs("EPSG:4326") if gdf.crs is not None else gdf.set_crs("EPSG:4326")
    out = gdf[[id_field, "geometry"]].rename(columns={id_field: "block_id"}).copy()
    out["block_id"] = out["block_id"].astype(str)
    out["name"] = gdf[name_field].astype(str) if name_field else out["block_id"]
    out["round_id"] = round_id
    out["country"] = country
    out["area_km2"] = out.to_crs(EQUAL_AREA).area / 1e6
    pts = out.to_crs(EQUAL_AREA).representative_point().to_crs("EPSG:4326")
    out["lon"], out["lat"] = pts.x, pts.y
    return out[["block_id", "round_id", "country", "name", "area_km2", "lon", "lat", "geometry"]]


def load_blocks(path, id_field: str, round_id=None, country=None, name_field=None, layer=None):
    """Read a shapefile, GeoPackage, file geodatabase or GeoJSON of blocks."""
    gpd = _gpd()
    gdf = gpd.read_file(path, layer=layer) if layer else gpd.read_file(path)
    return standardize(gdf, id_field, round_id, country, name_field)


def arcgis_rest_query(layer_url: str, where: str = "1=1", out_fields: str = "*",
                      page_size: int = 1000, opener=None):
    """Download features from an ArcGIS REST layer (e.g. Sodir FactMaps, BOEM) as a GeoDataFrame.

    ``layer_url`` ends with the layer number, e.g. ``.../MapServer/802``. Pages through the
    results with ``resultOffset``. ``opener`` (a function url -> bytes) is for testing.
    """
    gpd = _gpd()
    fetch = opener or (lambda url: urllib.request.urlopen(url, timeout=60).read())
    frames, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"where": where, "outFields": out_fields, "outSR": 4326,
                                    "f": "geojson", "resultOffset": offset,
                                    "resultRecordCount": page_size})
        fc = json.loads(fetch(f"{layer_url.rstrip('/')}/query?{q}"))
        feats = fc.get("features", [])
        if feats:
            frames.append(gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326"))
        more = fc.get("exceededTransferLimit")
        if not feats or more is False or (more is None and len(feats) < page_size):
            break
        offset += len(feats)
    if not frames:
        return gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
    return pd.concat(frames, ignore_index=True)


def distance_km(blocks, features, label: str = "dist_km"):
    """Distance (km) from each block to the nearest feature (fields, pipelines, wells, ports)."""
    gpd = _gpd()
    b = blocks.to_crs(EQUAL_AREA)
    f = features.to_crs(EQUAL_AREA)
    union = f.geometry.union_all() if hasattr(f.geometry, "union_all") else f.unary_union
    out = blocks.copy()
    out[label] = b.geometry.distance(union).to_numpy() / 1000.0
    return out


def block_summary(blocks) -> pd.DataFrame:
    """Blocks and acreage per round."""
    return (blocks.groupby("round_id", dropna=False)
            .agg(blocks=("block_id", "count"), area_km2=("area_km2", "sum"),
                 median_block_km2=("area_km2", "median")).round(1))


def demo_blocks(n_side: int = 4, lon0: float = 3.0, lat0: float = 58.0, size_deg: float = 0.5,
                round_id: str = "DEMO-ROUND", seed: int = 0):
    """A small grid of made-up blocks for examples and tests (flagged ``synthetic``)."""
    gpd = _gpd()
    from shapely.geometry import box
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_side):
        for j in range(n_side):
            x, y = lon0 + i * size_deg, lat0 + j * size_deg * 0.5
            rows.append({"block_id": f"D{i}{j}", "geometry": box(x, y, x + size_deg, y + size_deg * 0.5),
                         "water_depth_m": float(rng.uniform(80, 1500)),
                         "prospectivity": float(rng.uniform(0, 1))})
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    out = standardize(gdf, "block_id", round_id, "Synthetic")
    out = out.merge(gdf[["block_id", "water_depth_m", "prospectivity"]], on="block_id")
    out["synthetic"] = True
    return out
