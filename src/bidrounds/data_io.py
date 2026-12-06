"""Load and validate the licensing-round dataset.

Every row is one licensing round or lease sale, traced to a source URL. Dates may be full
(``2026-03-11``) or month-precision (``2025-03``) when the source gives only the month; the
precision is kept in ``<column>_precision`` so month-only dates are never presented as exact.
"""
from __future__ import annotations

import re
from importlib import resources
from typing import List

import pandas as pd

COLUMNS = [
    "round_id", "country", "iso3", "round_name", "authority", "terrain", "regime",
    "launch_date", "bid_deadline", "award_date", "status_reported", "blocks_offered",
    "blocks_awarded", "area_offered_km2", "companies_bidding", "bids_received",
    "high_bids_usd", "signature_bonus_local", "currency", "notes", "source_url",
    "source_type", "secondary_url", "last_verified",
]
DATE_COLUMNS = ["launch_date", "bid_deadline", "award_date", "last_verified"]
NUMERIC_COLUMNS = ["blocks_offered", "blocks_awarded", "area_offered_km2", "companies_bidding",
                   "bids_received", "high_bids_usd", "signature_bonus_local"]
TERRAINS = {"onshore", "offshore", "mixed"}
STATUSES = {"announced", "open", "closed", "awarded", "cancelled"}
SOURCE_TYPES = {"official", "secondary"}
_DATE = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")


def parse_partial_date(value):
    """Return (Timestamp, precision) for 'YYYY-MM-DD' or 'YYYY-MM'; (NaT, None) if empty."""
    if value is None or (pd.api.types.is_scalar(value) and pd.isna(value)) or str(value).strip() == "":
        return pd.NaT, None
    s = str(value).strip()
    if not _DATE.match(s):
        raise ValueError(f"Bad date '{s}': use YYYY-MM-DD or YYYY-MM")
    if len(s) == 7:
        return pd.Timestamp(s + "-01"), "month"
    return pd.Timestamp(s), "day"


def load_rounds(path=None) -> pd.DataFrame:
    """Load the shipped dataset (or your own CSV with the same columns)."""
    if path is None:
        path = resources.files("bidrounds") / "data" / "rounds.csv"
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = df.replace({"": pd.NA})
    for c in DATE_COLUMNS:
        parsed = [parse_partial_date(v) for v in df[c]]
        df[c] = pd.to_datetime([p[0] for p in parsed])
        df[c + "_precision"] = [p[1] for p in parsed]
    for c in NUMERIC_COLUMNS:
        df[c] = pd.to_numeric(df[c])
    return df


def validate(df: pd.DataFrame) -> List[str]:
    """Return a list of human-readable problems (empty list = dataset passes)."""
    issues = []
    dup = df["round_id"][df["round_id"].duplicated()].tolist()
    if dup:
        issues.append(f"duplicate round_id: {dup}")
    for _, r in df.iterrows():
        rid = r["round_id"]
        for col in ("round_id", "country", "iso3", "round_name", "authority", "source_url"):
            if pd.isna(r[col]):
                issues.append(f"{rid}: missing {col}")
        if not pd.isna(r["iso3"]) and not re.fullmatch(r"[A-Z]{3}", str(r["iso3"])):
            issues.append(f"{rid}: iso3 must be three capital letters")
        if r["terrain"] not in TERRAINS:
            issues.append(f"{rid}: terrain '{r['terrain']}' not in {sorted(TERRAINS)}")
        if r["status_reported"] not in STATUSES:
            issues.append(f"{rid}: status_reported '{r['status_reported']}' not in {sorted(STATUSES)}")
        if r["source_type"] not in SOURCE_TYPES:
            issues.append(f"{rid}: source_type must be official or secondary")
        for col in ("source_url", "secondary_url"):
            if not pd.isna(r[col]) and not str(r[col]).startswith("https://"):
                issues.append(f"{rid}: {col} must be an https URL")
        if pd.isna(r["last_verified"]):
            issues.append(f"{rid}: last_verified is required")
        l, d, a = r["launch_date"], r["bid_deadline"], r["award_date"]
        if not pd.isna(l) and not pd.isna(d) and d < l:
            issues.append(f"{rid}: bid_deadline before launch_date")
        if not pd.isna(d) and not pd.isna(a) and a < d and r["award_date_precision"] == "day":
            issues.append(f"{rid}: award_date before bid_deadline")
        # aggregate rows (e.g. a year of land sales) may be 'awarded' without one award date,
        # but the notes must then say how the awards are dated
        if r["status_reported"] == "awarded" and pd.isna(r["award_date"]) \
                and "award" not in str(r["notes"]).lower():
            issues.append(f"{rid}: status 'awarded' needs award_date (or notes explaining the awards)")
        if not pd.isna(r["blocks_offered"]) and not pd.isna(r["blocks_awarded"]) \
                and r["blocks_awarded"] > r["blocks_offered"]:
            issues.append(f"{rid}: more blocks awarded than offered")
        for c in NUMERIC_COLUMNS:
            if not pd.isna(r[c]) and r[c] < 0:
                issues.append(f"{rid}: {c} is negative")
        if not pd.isna(r["signature_bonus_local"]) and pd.isna(r["currency"]):
            issues.append(f"{rid}: signature_bonus_local needs a currency")
    return issues
