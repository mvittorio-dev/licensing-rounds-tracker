"""Subscribable feeds: an RSS feed of the rounds and a calendar of open deadlines.

Both are written into docs/ so GitHub Pages serves them at fixed addresses:
  .../feed.xml        RSS 2.0, one item per round, newest check first
  .../deadlines.ics   iCalendar of bid deadlines and result dates (subscribe, not import,
                      so the calendar follows the weekly updates)
"""
from __future__ import annotations

import html
import pandas as pd

from .status import to_ics

SITE = "https://mvittorio-dev.github.io/licensing-rounds-tracker/"
REPO = "https://github.com/mvittorio-dev/licensing-rounds-tracker"


def _date(v, fmt="%d %b %Y"):
    return "" if pd.isna(v) else pd.Timestamp(v).strftime(fmt)


def _num(v):
    return "" if pd.isna(v) else f"{int(v):,}" if float(v).is_integer() else f"{v:,}"


def rss(df: pd.DataFrame, as_of: str, limit: int = 100) -> str:
    """RSS 2.0. pubDate is the day the round's record was last checked against its source,
    so a reader sees a round again when its record was updated."""
    d = df.copy()
    d["_lv"] = pd.to_datetime(d["last_verified"], errors="coerce")
    d = d.sort_values(["_lv", "round_id"], ascending=[False, True]).head(limit)
    items = []
    for _, r in d.iterrows():
        bits = [f"Status: {r['status']}"]
        if not pd.isna(r.get("bid_deadline")):
            bits.append(f"bid deadline {_date(r['bid_deadline'])}")
        if not pd.isna(r.get("blocks_offered")):
            bits.append(f"{_num(r['blocks_offered'])} blocks offered")
        if not pd.isna(r.get("blocks_awarded")):
            bits.append(f"{_num(r['blocks_awarded'])} awarded")
        desc = "; ".join(bits) + f". {r['authority']}, {r['terrain']}. Source ({r['source_type']}): {r['source_url']}"
        pub = r["_lv"] if not pd.isna(r["_lv"]) else pd.Timestamp(as_of)
        items.append(
            "<item>"
            f"<title>{html.escape(r['round_name'] + ' (' + r['country'] + '): ' + str(r['status']))}</title>"
            f"<link>{html.escape(str(r['source_url']))}</link>"
            f"<guid isPermaLink=\"false\">{html.escape(r['round_id'])}-{pub:%Y%m%d}</guid>"
            f"<pubDate>{pub:%a, %d %b %Y} 00:00:00 +0000</pubDate>"
            f"<category>{html.escape(r['country'])}</category>"
            f"<description>{html.escape(desc)}</description>"
            "</item>")
    now = pd.Timestamp(as_of)
    return ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<rss version=\"2.0\" "
            "xmlns:atom=\"http://www.w3.org/2005/Atom\"><channel>"
            "<title>Oil and gas licensing rounds and lease sales</title>"
            f"<link>{SITE}</link>"
            f"<atom:link href=\"{SITE}feed.xml\" rel=\"self\" type=\"application/rss+xml\"/>"
            "<description>Open, source-linked tracker of oil and gas licensing rounds and lease sales "
            f"worldwide: deadlines, awards and the official source of each record. Data: {REPO}</description>"
            "<language>en</language>"
            f"<lastBuildDate>{now:%a, %d %b %Y} 00:00:00 +0000</lastBuildDate>"
            + "".join(items) + "</channel></rss>\n")


def deadlines_ics(df: pd.DataFrame, as_of: str) -> str:
    """Bid deadlines and result dates of rounds not yet closed, plus anything dated in the last 90 days."""
    cut = pd.Timestamp(as_of) - pd.Timedelta(days=90)
    keep = (df["status"].isin(["open", "announced"])
            | (pd.to_datetime(df["bid_deadline"], errors="coerce") >= cut)
            | (pd.to_datetime(df["award_date"], errors="coerce") >= cut))
    ics = to_ics(df[keep], stamp=pd.Timestamp(as_of).strftime("%Y%m%dT000000Z"))
    return ics.replace("PRODID:-//licensing-rounds-tracker//EN",
                       "PRODID:-//licensing-rounds-tracker//EN\r\nX-WR-CALNAME:Oil and gas licensing round deadlines"
                       "\r\nREFRESH-INTERVAL;VALUE=DURATION:P1D\r\nX-PUBLISHED-TTL:P1D", 1)


def write_feeds(df: pd.DataFrame, as_of: str, out_dir="docs") -> None:
    import pathlib
    out = pathlib.Path(out_dir)
    (out / "feed.xml").write_text(rss(df, as_of), encoding="utf-8")
    (out / "deadlines.ics").write_text(deadlines_ics(df, as_of), encoding="utf-8", newline="")
