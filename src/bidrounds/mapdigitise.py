"""Approximate block outlines traced from an official map image.

Some regulators publish a round only as a map picture (JPEG or a PDF page) with no
coordinates. An outline can still be traced from it, but it is approximate, so it is kept
apart from everything else:

    geometry_source = "map_digitised"   (dotted orange on the web map)
    error_km        = estimated position error
    accuracy_note   = how it was made and how far to trust it

A ``map_digitised`` feed records the tracing in ``data/block_feeds.json``:

    {"round_id": "...", "type": "map_digitised", "url": "<official map image>",
     "image_size": [width_px, height_px],
     "control_points": [[px, py, lon, lat], ...],   # >= 4 graticule crossings or labelled corners
     "areas": {"Block 1": [[px, py], ...], ...},    # traced corners, in order
     "trace_error_px": 3,                            # how precisely corners were clicked
     "expected_area_km2": {"Block 1": 1234.5},      # optional, from the map's own table
     "area_tolerance": 0.10}

Pixels are converted with a least-squares affine fit to the control points (right for maps
in geographic or other plate-carree-like projections over a small area; for a projected map
give control points in that projection's lon/lat and keep areas small). The error estimate
combines the fit's residuals at the control points with the tracing precision. A feed with
fewer than 4 control points, or a fit worse than ``max_error_km`` (default 5 km), is
rejected rather than drawn.
"""
from __future__ import annotations

import math

import numpy as np

KM_PER_DEG = 111.32


def fit_affine(control_points):
    """Least-squares affine transform pixel -> (lon, lat). Returns (matrix 2x3, residuals_km)."""
    cp = np.asarray(control_points, float)
    if len(cp) < 3:
        raise ValueError("need at least 3 control points")
    A = np.column_stack([cp[:, 0], cp[:, 1], np.ones(len(cp))])
    coef, *_ = np.linalg.lstsq(A, cp[:, 2:4], rcond=None)
    pred = A @ coef
    lat0 = math.radians(float(cp[:, 3].mean()))
    d = (pred - cp[:, 2:4]) * [KM_PER_DEG * math.cos(lat0), KM_PER_DEG]
    return coef.T, np.hypot(d[:, 0], d[:, 1])


def to_lonlat(matrix, pts):
    p = np.asarray(pts, float)
    return np.column_stack([p, np.ones(len(p))]) @ matrix.T


def km_per_pixel(matrix, lat) -> float:
    """Ground size of one pixel (mean of the x and y directions)."""
    sx = math.hypot(matrix[0, 0] * math.cos(math.radians(lat)), matrix[1, 0]) * KM_PER_DEG
    sy = math.hypot(matrix[0, 1] * math.cos(math.radians(lat)), matrix[1, 1]) * KM_PER_DEG
    return (sx + sy) / 2


def from_feed(feed: dict):
    """GeoDataFrame of traced outlines with error_km; ``attrs['rejected']`` lists failures."""
    import geopandas as gpd
    from shapely.geometry import Polygon

    from .pdfblocks import quality_gate
    empty = gpd.GeoDataFrame({"block_id": []}, geometry=[], crs="EPSG:4326")
    if len(feed["control_points"]) < 4:          # with 3 the fit is exact and its error cannot be checked
        empty.attrs["rejected"] = ["all: at least 4 control points are needed to estimate the error"]
        return empty
    matrix, resid = fit_affine(feed["control_points"])
    lat = float(np.mean([c[3] for c in feed["control_points"]]))
    rms = float(np.sqrt(np.mean(resid ** 2)))
    trace = feed.get("trace_error_px", 3) * km_per_pixel(matrix, lat)
    error_km = round(math.hypot(rms, trace), 2)
    if error_km > feed.get("max_error_km", 5):
        empty.attrs["rejected"] = [f"all: estimated error {error_km} km exceeds {feed.get('max_error_km', 5)} km"]
        return empty
    rows = []
    for name, px in feed["areas"].items():
        ll = to_lonlat(matrix, px)
        rows.append({"block_id": name, "n_vertices": len(ll), "geometry": Polygon(ll)})
    g = gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326")
    g, rejected = quality_gate(g, {"expected_area_km2": feed.get("expected_area_km2"),
                                   "area_tolerance": feed.get("area_tolerance", 0.10),
                                   "bbox": feed.get("bbox")})
    g["error_km"] = error_km
    g["accuracy_note"] = (f"Approximate: traced by licensing-rounds-tracker from an official map image, "
                          f"not published as coordinates. Estimated position error about {error_km} km "
                          f"({len(feed['control_points'])} control points; control-point RMS {rms:.2f} km; "
                          f"tracing {trace:.2f} km). Do not use for legal or operational boundaries.")
    g.attrs["rejected"] = rejected
    return g
