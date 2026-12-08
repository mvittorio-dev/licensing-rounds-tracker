"""Map layers for ArcGIS Pro, QGIS and GeoLibre.

Each round is drawn as one point. Where a round targets a well-defined area the point sits
in that area (``point_type = "area"``, e.g. the US Gulf for BOEM sales, the Mannar basin for
Sri Lanka); otherwise it sits at an approximate country centre (``point_type = "country"``).
These points are for navigation and dashboards only: they are **not** block boundaries.
Official block polygons are published by most regulators (shapefiles or GIS services) and
can be joined on ``round_id``.
"""
from __future__ import annotations

import pandas as pd

from .data_io import load_rounds
from .gisio import point_features
from .status import with_status

# (lat, lon, point_type) by round_id prefix; first match wins.
AREA_POINTS = {
    "ITA-D368CR": (37.5, 12.2, "area"),      # OJ C/2026/4934 vertices (Strait of Sicily)
    "MLT-": (35.3, 14.3, "area"),            # offshore Malta (not in the 1:110m layer)
    "USA-BBG": (27.0, -90.5, "area"),        # US Gulf of America OCS
    "NOR-APA": (64.0, 6.0, "area"),          # Norwegian continental shelf
    "BGD-OBR": (20.5, 90.5, "area"),         # Bay of Bengal
    "LKA-SL": (8.6, 79.3, "area"),           # Mannar basin
    "AUS-OTWAY": (-38.9, 142.0, "area"),     # offshore Otway basin
    "AUS-NT": (-16.7, 133.5, "area"),        # Beetaloo Sub-basin
    "STP-": (0.6, 6.0, "area"),              # Sao Tome and Principe EEZ (not in the 1:110m layer)
    "BRB-": (13.2, -58.5, "area"),           # offshore Barbados (not in the 1:110m layer)
    "AUS-WA": (-25.0, 121.0, "area"),        # Western Australia
}
COUNTRY_POINTS = {  # approximate country centres
    "BRA": (-10.8, -52.9), "NGA": (9.1, 8.7), "LBY": (26.3, 17.2), "DZA": (28.0, 2.6),
    "IND": (22.0, 79.0), "IDN": (-2.5, 118.0), "MYS": (4.2, 108.0), "CMR": (5.7, 12.4),
    "NOR": (64.5, 12.0), "USA": (39.8, -98.6), "BGD": (23.7, 90.4), "LKA": (7.9, 80.8),
    "AUS": (-25.3, 133.8),
}

LAYERS = [{"id": "licensing_rounds", "title": "Oil and gas licensing rounds", "geometry": "POINT"},
          {"id": "licensing_blocks", "title": "Blocks offered or bid in licensing rounds", "geometry": "POLYGON"},
          {"id": "licensing_countries", "title": "How each country awards oil and gas acreage", "geometry": "POLYGON"}]
BLOCK_ROUND_FIELDS = ["country", "round_name", "authority", "terrain", "regime", "status",
                      "bid_deadline", "award_date", "source_url"]


def round_points(df: pd.DataFrame) -> pd.DataFrame:
    lat, lon, kind = [], [], []
    for rid, iso in zip(df["round_id"], df["iso3"]):
        hit = next((v for k, v in AREA_POINTS.items() if rid.startswith(k)), None)
        if hit is None:
            c = COUNTRY_POINTS.get(iso)
            if c is None:
                from .countries import country_centre
                c = country_centre(iso)
            hit = (c[0], c[1], "country") if c else (None, None, None)
        lat.append(hit[0]); lon.append(hit[1]); kind.append(hit[2])
    out = df.copy()
    out["lat"], out["lon"], out["point_type"] = lat, lon, kind
    return out


def block_features(rounds: pd.DataFrame, folder=None) -> dict:
    """Block polygons from the shipped (or fetched) GeoJSON files, with round metadata attached.

    Pure JSON, so the feature service does not need geopandas.
    """
    import json
    import pathlib
    from importlib import resources
    folder = pathlib.Path(folder) if folder else pathlib.Path(str(resources.files("bidrounds").joinpath("data/blocks")))
    meta = {}
    for r in rounds.to_dict("records"):
        m = {k: r.get(k) for k in BLOCK_ROUND_FIELDS}
        for k in ("bid_deadline", "award_date"):
            v = m.get(k)
            m[k] = None if v is None or pd.isna(v) else (v.strftime("%Y-%m") if r.get(k + "_precision") == "month"
                                                          else v.strftime("%Y-%m-%d"))
        meta[r["round_id"]] = m
    feats = []
    for f in sorted(folder.glob("*.geojson")):
        for feat in json.loads(f.read_text()).get("features", []):
            props = {k: v for k, v in feat["properties"].items() if k not in ("lon", "lat", "name", "country")}
            props |= meta.get(props.get("round_id"), {})
            feats.append({"type": "Feature", "id": f"{props.get('round_id')}:{props.get('block_id')}",
                          "properties": props, "geometry": feat["geometry"]})
    return {"type": "FeatureCollection", "features": feats}


def build_layer(layer_id: str = "licensing_rounds", path=None, as_of=None) -> dict:
    if layer_id == "licensing_countries":
        from .countries import country_features, load_countries
        return country_features(load_countries())
    if layer_id == "licensing_blocks":
        return block_features(with_status(load_rounds(path), as_of))
    if layer_id != "licensing_rounds":
        raise KeyError(layer_id)
    df = round_points(with_status(load_rounds(path), as_of))
    keep = ["round_id", "country", "round_name", "authority", "terrain", "regime", "status",
            "status_reported", "launch_date", "bid_deadline", "award_date", "blocks_offered",
            "blocks_awarded", "companies_bidding", "high_bids_usd", "source_url", "source_type",
            "point_type", "lat", "lon"]
    return point_features(df[keep].to_dict("records"), id_field="round_id")
