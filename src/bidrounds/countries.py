"""How each country awards oil and gas acreage, with a source per country.

``data/countries.csv`` has one row per country: the acreage system (licensing rounds, open
door / permanent offer, direct negotiation, moratorium, ...), the regulator, the terrain,
a short status summary as of the ``last_verified`` date, and the ids of its rounds in
``rounds.csv``. Country outlines come from the bundled Natural Earth 1:110m layer, so very
small island states may have no polygon; they still appear in the tables.
"""
from __future__ import annotations

import json
from importlib import resources

import pandas as pd

SYSTEMS = ["licensing rounds", "open door / permanent offer", "direct negotiation", "mixed",
           "moratorium / no new licences", "no upstream licensing", "not yet verified"]
SYSTEM_COLORS = {"licensing rounds": "#2b8cbe", "open door / permanent offer": "#7bccc4",
                 "direct negotiation": "#bae4bc", "mixed": "#8c96c6",
                 "moratorium / no new licences": "#e34a33", "no upstream licensing": "#d9d9d9",
                 "not yet verified": "#ffffff"}
COLUMNS = ["country", "iso3", "acreage_system", "regulator", "terrain", "status_summary",
           "round_ids", "source_url", "source_type", "notes", "last_verified"]
# How to apply: the official procedure page, when applications are possible, and how to check
# the official information before applying. Blank means not found / not checked.
PROCEDURE_COLUMNS = ["procedure_official_url", "procedure_official_title", "procedure_secondary_url",
                     "procedure_secondary_title", "application_timing", "timing_source_url",
                     "how_to_verify", "procedure_notes", "procedure_checked",
                     # Plain answers for applicants: can a licence be obtained now, what else is possible,
                     # and the steps; with the source for the situation.
                     "current_situation", "remaining_routes", "procedure_steps", "situation_source_url"]


def load_countries(path=None) -> pd.DataFrame:
    if path is None:
        path = resources.files("bidrounds").joinpath("data/countries.csv")
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in PROCEDURE_COLUMNS:
        if c not in df:
            df[c] = ""
    return df[COLUMNS + PROCEDURE_COLUMNS]


def validate_countries(df: pd.DataFrame, rounds: pd.DataFrame | None = None) -> list[str]:
    issues = []
    if df["iso3"].duplicated().any():
        issues.append(f"duplicate iso3: {sorted(df.loc[df.iso3.duplicated(), 'iso3'])}")
    for _, r in df.iterrows():
        if r.acreage_system not in SYSTEMS:
            issues.append(f"{r.iso3}: unknown acreage_system '{r.acreage_system}'")
        if r.acreage_system == "not yet verified":
            continue
        if not r.source_url.startswith("https://"):
            issues.append(f"{r.iso3}: source_url must be https")
        if r.get("current_situation") and not r.current_situation.startswith("Not established") \
                and not (r.get("situation_source_url") or r.source_url):
            issues.append(f"{r.iso3}: current_situation needs a source")
        for col in ("procedure_official_url", "procedure_secondary_url", "timing_source_url", "situation_source_url"):
            v = r.get(col, "")
            if v and not v.startswith(("https://", "http://")):
                issues.append(f"{r.iso3}: {col} must be a web address")
        if r.get("application_timing") and not (r.get("timing_source_url") or r.get("procedure_official_url")):
            issues.append(f"{r.iso3}: application_timing needs a source")
        if r.source_type not in ("official", "secondary"):
            issues.append(f"{r.iso3}: source_type must be official or secondary")
        if rounds is not None:
            for rid in [x for x in r.round_ids.split(";") if x]:
                if rid not in set(rounds.round_id):
                    issues.append(f"{r.iso3}: round {rid} not in rounds.csv")
    return issues


def _outlines():
    data = json.loads(resources.files("bidrounds").joinpath("data/countries_110m.geojson").read_text())
    return {f["properties"]["iso_a3"]: f for f in data["features"]}


def _ring_centroid(ring):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        cr = x0 * y1 - x1 * y0
        a += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr
    if abs(a) < 1e-12:
        return ring[0]
    return cx / (3 * a), cy / (3 * a)


def country_centre(iso3: str):
    """(lat, lon) of the centroid of the country's largest Natural Earth polygon, or None."""
    f = _outlines().get(iso3)
    if not f:
        return None
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]

    def area(p):
        r = p[0]
        return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1])))
    lon, lat = _ring_centroid(max(polys, key=area)[0])
    return lat, lon


def country_features(df: pd.DataFrame, all_countries: bool = True) -> dict:
    """Country polygons with the acreage system and status attached (pure JSON).

    With ``all_countries`` every Natural Earth country is returned; countries without a
    verified row are labelled "not yet verified", so a map never suggests that a blank
    country simply has no licensing.
    """
    outl = _outlines()
    feats, seen = [], set()
    for r in df.to_dict("records"):
        f = outl.get(r["iso3"])
        if f is None:
            continue
        seen.add(r["iso3"])
        feats.append({"type": "Feature", "id": r["iso3"], "geometry": f["geometry"],
                      "properties": {k: r.get(k, "") for k in COLUMNS + PROCEDURE_COLUMNS}})
    if all_countries:
        for iso, f in outl.items():
            if iso not in seen:
                props = {k: "" for k in COLUMNS + PROCEDURE_COLUMNS} | {"country": f["properties"]["name"], "iso3": iso,
                                                     "acreage_system": "not yet verified"}
                feats.append({"type": "Feature", "id": iso, "geometry": f["geometry"], "properties": props})
    return {"type": "FeatureCollection", "features": feats}


def coverage(countries: pd.DataFrame, rounds: pd.DataFrame) -> dict:
    """Completeness numbers for the README and reports."""
    on_map = set(_outlines())
    ver = countries[countries.acreage_system != "not yet verified"]
    ver_iso = set(ver.iso3)
    return {
        "countries_on_map": len(on_map),
        "countries_with_row": len(countries),
        "countries_verified": len(ver),
        "countries_verified_on_map": len(on_map & ver_iso),
        # verified, but too small for the 1:110m outlines (listed in the tables, not drawn)
        "countries_verified_not_drawn": len(ver_iso - on_map),
        "countries_official_source": int((ver.source_type == "official").sum()),
        # hatched on the maps: drawn countries without a verified row
        "countries_not_verified": len(on_map - ver_iso),
        "by_system": countries.acreage_system.value_counts().to_dict(),
        "rounds": len(rounds),
        "rounds_official_source": int((rounds.source_type == "official").sum()),
        "rounds_by_status": rounds.get("status", rounds["status_reported"]).value_counts().to_dict(),
        "countries_with_rounds": int(rounds.iso3.nunique()),
        "last_verified": max(list(countries.last_verified) + list(rounds.last_verified.astype(str))),
    }
