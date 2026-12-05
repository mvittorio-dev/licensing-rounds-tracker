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
    "USA-BBG": (27.0, -90.5, "area"),        # US Gulf of America OCS
    "NOR-APA": (64.0, 6.0, "area"),          # Norwegian continental shelf
    "BGD-OBR": (20.5, 90.5, "area"),         # Bay of Bengal
    "LKA-SL": (8.6, 79.3, "area"),           # Mannar basin
    "AUS-OTWAY": (-38.9, 142.0, "area"),     # offshore Otway basin
    "AUS-NT": (-16.7, 133.5, "area"),        # Beetaloo Sub-basin
    "AUS-WA": (-25.0, 121.0, "area"),        # Western Australia
}
COUNTRY_POINTS = {  # approximate country centres
    "BRA": (-10.8, -52.9), "NGA": (9.1, 8.7), "LBY": (26.3, 17.2), "DZA": (28.0, 2.6),
    "IND": (22.0, 79.0), "IDN": (-2.5, 118.0), "MYS": (4.2, 108.0), "CMR": (5.7, 12.4),
    "NOR": (64.5, 12.0), "USA": (39.8, -98.6), "BGD": (23.7, 90.4), "LKA": (7.9, 80.8),
    "AUS": (-25.3, 133.8),
}

LAYERS = [{"id": "licensing_rounds", "title": "Oil and gas licensing rounds", "geometry": "POINT"}]


def round_points(df: pd.DataFrame) -> pd.DataFrame:
    lat, lon, kind = [], [], []
    for rid, iso in zip(df["round_id"], df["iso3"]):
        hit = next((v for k, v in AREA_POINTS.items() if rid.startswith(k)), None)
        if hit is None:
            c = COUNTRY_POINTS.get(iso)
            hit = (c[0], c[1], "country") if c else (None, None, None)
        lat.append(hit[0]); lon.append(hit[1]); kind.append(hit[2])
    out = df.copy()
    out["lat"], out["lon"], out["point_type"] = lat, lon, kind
    return out


def build_layer(layer_id: str = "licensing_rounds", path=None, as_of=None) -> dict:
    if layer_id != "licensing_rounds":
        raise KeyError(layer_id)
    df = round_points(with_status(load_rounds(path), as_of))
    keep = ["round_id", "country", "round_name", "authority", "terrain", "regime", "status",
            "status_reported", "launch_date", "bid_deadline", "award_date", "blocks_offered",
            "blocks_awarded", "companies_bidding", "high_bids_usd", "source_url", "source_type",
            "point_type", "lat", "lon"]
    return point_features(df[keep].to_dict("records"), id_field="round_id")
