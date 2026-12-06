"""What changed between two versions of the dataset (moved deadlines, new results, new rounds).

Run it after each update and send the Markdown to the team, or wire it into CI.
"""
from __future__ import annotations

import pandas as pd

WATCH = ["status_reported", "launch_date", "bid_deadline", "award_date", "blocks_offered",
         "blocks_awarded", "companies_bidding", "bids_received", "high_bids_usd", "source_url"]


def _fmt(v):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return ""
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def diff(old: pd.DataFrame, new: pd.DataFrame, fields=WATCH) -> pd.DataFrame:
    o, n = old.set_index("round_id"), new.set_index("round_id")
    rows = [{"round_id": r, "change": "added", "field": "", "old": "", "new": n.loc[r, "round_name"]}
            for r in n.index.difference(o.index)]
    rows += [{"round_id": r, "change": "removed", "field": "", "old": o.loc[r, "round_name"], "new": ""}
             for r in o.index.difference(n.index)]
    for r in n.index.intersection(o.index):
        for f in fields:
            a, b = _fmt(o.loc[r, f]), _fmt(n.loc[r, f])
            if a != b:
                rows.append({"round_id": r, "change": "changed", "field": f, "old": a, "new": b})
    return pd.DataFrame(rows, columns=["round_id", "change", "field", "old", "new"])


def to_markdown(changes: pd.DataFrame) -> str:
    if changes.empty:
        return "No changes.\n"
    lines = ["| Round | Change | Field | Old | New |", "|---|---|---|---|---|"]
    for _, r in changes.iterrows():
        lines.append(f"| {r.round_id} | {r.change} | {r.field} | {r.old} | {r.new} |")
    return "\n".join(lines) + "\n"
