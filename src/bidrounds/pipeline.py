"""Your company's bid pipeline: which rounds you are working on, at what stage, and the
internal milestones counted back from each bid deadline.

The tracker is a plain CSV (one row per round you follow), so it can live in a shared
drive, in git or in a database. Milestones go to an iCalendar file for the team.
"""
from __future__ import annotations

import pathlib
import re

import pandas as pd

from .status import _ics_escape, ics_join

STAGES = ["watching", "screening", "data review", "bid decision", "bid submitted",
          "awarded", "not awarded", "withdrawn"]
COLUMNS = ["round_id", "stage", "owner", "partners", "budget_usd", "decision_date", "notes"]

# Days before the bid deadline. Adjust to your own approval process.
DEFAULT_PLAN = [
    ("Buy data package / open data room", 90),
    ("Technical evaluation complete", 45),
    ("Partner alignment / JV terms", 30),
    ("Management approval", 21),
    ("Bid committee sign-off", 14),
    ("Guarantees and bid documents ready", 7),
    ("Submit bid", 0),
]


def load(path) -> pd.DataFrame:
    p = pathlib.Path(path)
    if not p.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    bad = set(df["stage"]) - set(STAGES)
    if bad:
        raise ValueError(f"unknown stages {sorted(bad)}; use one of {STAGES}")
    return df


def upsert(df: pd.DataFrame, round_id: str, **fields) -> pd.DataFrame:
    if "stage" in fields and fields["stage"] not in STAGES:
        raise ValueError(f"stage must be one of {STAGES}")
    df = df.copy()
    if (df["round_id"] == round_id).any():
        for k, v in fields.items():
            df.loc[df["round_id"] == round_id, k] = "" if v is None else str(v)
    else:
        row = {c: "" for c in COLUMNS} | {"round_id": round_id, "stage": "watching"} | \
              {k: "" if v is None else str(v) for k, v in fields.items()}
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    return df


def milestones(rounds: pd.DataFrame, tracker: pd.DataFrame, plan=DEFAULT_PLAN) -> pd.DataFrame:
    """Internal milestones for every tracked round that has a day-precision deadline."""
    active = tracker[~tracker["stage"].isin(["awarded", "not awarded", "withdrawn", "bid submitted"])]
    m = active.merge(rounds, on="round_id", how="left")
    rows = []
    for _, r in m.iterrows():
        d = r.get("bid_deadline")
        if pd.isna(d) or r.get("bid_deadline_precision") != "day":
            continue
        for label, days in plan:
            rows.append({"round_id": r["round_id"], "round_name": r["round_name"], "country": r["country"],
                         "owner": r["owner"], "milestone": label, "date": d - pd.Timedelta(days=days)})
    return pd.DataFrame(rows).sort_values("date") if rows else pd.DataFrame(
        columns=["round_id", "round_name", "country", "owner", "milestone", "date"])


def agenda(ms: pd.DataFrame, as_of, within_days: int = 30) -> pd.DataFrame:
    as_of = pd.Timestamp(as_of)
    late = ms["date"] < as_of
    soon = (ms["date"] >= as_of) & (ms["date"] <= as_of + pd.Timedelta(days=within_days))
    out = ms[late | soon].copy()
    out["when"] = (out["date"] - as_of).dt.days
    return out


def milestones_ics(ms: pd.DataFrame, stamp: str = "20261205T000000Z") -> str:
    """iCalendar of milestones. Each UID is built from the round and the milestone name, so
    re-importing an updated file moves events instead of duplicating them."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//licensing-rounds-tracker//bid-plan//EN"]
    for _, r in ms.iterrows():
        day = r["date"].strftime("%Y%m%d")
        nxt = (r["date"] + pd.Timedelta(days=1)).strftime("%Y%m%d")
        slug = re.sub(r"[^a-z0-9]+", "-", str(r["milestone"]).lower()).strip("-")
        lines += ["BEGIN:VEVENT", f"UID:{r['round_id']}-{slug}@licensing-rounds-tracker", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{day}", f"DTEND;VALUE=DATE:{nxt}",
                  f"SUMMARY:{_ics_escape(r['milestone'] + ': ' + str(r['round_name']))}",
                  f"DESCRIPTION:{_ics_escape('Owner: ' + str(r['owner']))}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return ics_join(lines)
