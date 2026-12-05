"""Comparable indicators across rounds: uptake, competition and timelines.

Every indicator is computed only where both inputs exist, so missing values stay missing
instead of becoming zeros. Read cross-country comparisons with care: fiscal terms, block
sizes and data packages differ widely, and a low award rate can reflect terms, timing or
geology rather than demand alone.
"""
from __future__ import annotations

import pandas as pd


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df[["round_id", "country", "round_name", "terrain", "regime"]].copy()
    # Area-wide lease sales (e.g. US Gulf) offer the whole open area, so a block award rate
    # would be meaningless there; it is reported only for discrete-block rounds.
    out["award_rate"] = (df["blocks_awarded"] / df["blocks_offered"]).where(df["regime"] != "lease")
    out["bids_per_awarded_block"] = df["bids_received"] / df["blocks_awarded"]
    out["usd_high_bids_per_block"] = df["high_bids_usd"] / df["blocks_awarded"]
    out["days_open"] = (df["bid_deadline"] - df["launch_date"]).dt.days
    out["days_to_results"] = (df["award_date"] - df["bid_deadline"]).dt.days
    exact = (df["launch_date_precision"] == "day") & (df["bid_deadline_precision"] == "day")
    out.loc[~exact, "days_open"] = pd.NA
    exact = (df["award_date_precision"] == "day") & (df["bid_deadline_precision"] == "day")
    out.loc[~exact, "days_to_results"] = pd.NA
    return out


def country_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per country: rounds, rounds with awards public, median award rate, official-source share."""
    ind = indicators(df)
    g = df.assign(award_rate=ind["award_rate"]).groupby("country")
    return pd.DataFrame({
        "rounds": g.size(),
        "rounds_with_results": g["award_date"].count(),
        "median_award_rate": g["award_rate"].median(),
        "official_source_share": g["source_type"].apply(lambda s: (s == "official").mean()),
    }).sort_values(["rounds", "rounds_with_results"], ascending=False)


def series_trend(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
    """Chronological view of a recurring series, e.g. ``prefix='USA-BBG'`` for US Gulf sales."""
    s = df[df["round_id"].str.startswith(prefix)].sort_values("bid_deadline")
    cols = ["round_id", "bid_deadline", "blocks_awarded", "companies_bidding", "bids_received",
            "high_bids_usd"]
    out = s[cols].copy()
    out["high_bids_change_pct"] = out["high_bids_usd"].pct_change() * 100
    return out
