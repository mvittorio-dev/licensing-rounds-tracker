"""Static maps for reports and the README.

The world basemap is Natural Earth 1:110m admin-0 countries (public domain), bundled
with the package so the maps work offline.
"""
from __future__ import annotations

import json
from importlib import resources

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon

from .gis_layers import round_points
from .plots import COLORS


def _country_patches():
    data = json.loads(resources.files("bidrounds").joinpath("data/countries_110m.geojson").read_text())
    patches = []
    for f in data["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            patches.append(Polygon(poly[0], closed=True))
    return patches


def _basemap(ax):
    ax.add_collection(PatchCollection(_country_patches(), facecolor="#eceae4", edgecolor="#b9b5aa", lw=0.3))
    ax.set_facecolor("#dfe9f2")
    ax.set_xlim(-180, 180); ax.set_ylim(-60, 85); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])


def _country_systems(ax, countries):
    from .countries import SYSTEM_COLORS, country_features
    from matplotlib.patches import Patch
    fc = country_features(countries)
    for f in fc["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        system = f["properties"]["acreage_system"]
        c = SYSTEM_COLORS.get(system, "#fff")
        ax.add_collection(PatchCollection([Polygon(p[0], closed=True) for p in polys], facecolor=c,
                                          edgecolor="#8a8a8a", lw=0.3, alpha=0.8,
                                          hatch="////" if system == "not yet verified" else None))
    present = {f["properties"]["acreage_system"] for f in fc["features"]}
    return [Patch(facecolor=SYSTEM_COLORS[k], edgecolor="#8a8a8a", alpha=0.8, label=k,
                  hatch="////" if k == "not yet verified" else None) for k in SYSTEM_COLORS if k in present]


def world_map(df, path=None, title="Licensing rounds and lease sales", countries=None,
              extent=(-180, 180, -60, 85), figsize=(12, 6.2), note=None):
    """Rounds as points coloured by status; marker size grows with blocks offered or awarded.

    With ``countries`` (see ``countries.load_countries``), countries are shaded by how they
    award acreage.
    """
    pts = round_points(df)
    fig, ax = plt.subplots(figsize=figsize)
    _basemap(ax)
    ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3])
    sys_handles = _country_systems(ax, countries) if countries is not None else []
    size = pts[["blocks_offered", "blocks_awarded"]].max(axis=1).fillna(10).clip(5, 200)
    for status, color in COLORS.items():
        sel = pts["status"] == status
        if sel.any():
            ax.scatter(pts.loc[sel, "lon"], pts.loc[sel, "lat"], s=20 + size[sel] * 1.5, c=color,
                       alpha=0.8, edgecolor="white", lw=0.8, label=status, zorder=3)
    leg = ax.legend(title="Round status", loc="lower left", fontsize=8, title_fontsize=9, frameon=True)
    if sys_handles:
        ax.add_artist(leg)
        ax.legend(handles=sys_handles, title="Country: how acreage is awarded", loc="upper center",
                  bbox_to_anchor=(0.5, -0.02), fontsize=7.5, title_fontsize=8, ncol=4, frameon=False)
    ax.set_title(title, fontsize=12)
    ax.text(0.995, 0.005, note or "Basemap: Natural Earth. Points mark the approximate area of each round, not block outlines.",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7, color="#555")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=130, bbox_inches="tight")
    return fig


def block_map(blocks, column="score", path=None, title="Blocks", cmap="viridis", label_col="block_id",
              overlay=None, overlay_label="infrastructure"):
    """Choropleth of block polygons (needs geopandas); e.g. coloured by screening score."""
    fig, ax = plt.subplots(figsize=(7, 6))
    blocks.plot(column=column, ax=ax, cmap=cmap, edgecolor="#333", lw=0.5, legend=True,
                legend_kwds={"label": column, "shrink": 0.7})
    for _, r in blocks.iterrows():
        ax.annotate(str(r[label_col]), (r["lon"], r["lat"]), ha="center", va="center", fontsize=7,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))
    if overlay is not None:
        overlay.plot(ax=ax, color="#d62728", marker="*", markersize=180, edgecolor="black", lw=0.5,
                     label=overlay_label, zorder=5)
        ax.legend(loc="upper left", fontsize=8)
    ax.set_title(title); ax.set_xlabel("longitude"); ax.set_ylabel("latitude")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=130)
    return fig
