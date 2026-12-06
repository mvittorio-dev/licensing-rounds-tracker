"""Round status as of any date, upcoming deadlines and an iCalendar export."""
from __future__ import annotations

import pandas as pd


def status_as_of(row, as_of) -> str:
    """Status implied by the dates, independent of what was last reported.

    announced -> open (launched, deadline ahead) -> closed (deadline passed, no results)
    -> awarded (results public). Month-precision dates count from the 1st of the month.
    A cancelled round stays cancelled.
    """
    as_of = pd.Timestamp(as_of)
    if row.get("status_reported") == "cancelled":
        return "cancelled"
    if not pd.isna(row["award_date"]) and row["award_date"] <= as_of:
        return "awarded"
    # Results reported without a date: keep "awarded" even though the deadline has passed.
    if row.get("status_reported") == "awarded" and pd.isna(row["award_date"]):
        return "awarded"
    if not pd.isna(row["bid_deadline"]) and row["bid_deadline"] < as_of:
        return "closed"
    if not pd.isna(row["launch_date"]) and row["launch_date"] > as_of:
        return "announced"
    reported = row.get("status_reported")
    # Dates cannot move a round past what was reported when the deciding date is missing:
    # results reported without a date, a closing reported without a deadline, or a round
    # announced without a launch date.
    if reported == "closed" and pd.isna(row["bid_deadline"]):
        return "closed"
    if pd.isna(row["launch_date"]) and pd.isna(row["bid_deadline"]) and reported == "announced":
        return "announced"
    return "open"


def with_status(df: pd.DataFrame, as_of=None) -> pd.DataFrame:
    """Add ``status`` (date-derived), ``days_to_deadline`` and a ``needs_review`` flag.

    ``needs_review`` marks rows whose reported status lags the dates, e.g. a round still
    reported as *closed* although results should have been announced. These rows are the
    ones to re-verify against the source first.
    """
    as_of = pd.Timestamp(as_of or pd.Timestamp.today().normalize())
    out = df.copy()
    out["status"] = [status_as_of(r, as_of) for _, r in out.iterrows()]
    out["days_to_deadline"] = (out["bid_deadline"] - as_of).dt.days
    order = {"announced": 0, "open": 1, "closed": 2, "awarded": 3, "cancelled": 4}
    lagging = [order.get(s, 0) > order.get(rep, 0) for s, rep in zip(out["status"], out["status_reported"])]
    # "Open" for more than a year with no deadline on file usually means the record is stale
    # (the round closed or was shelved and nobody reported it); open-door rounds excepted.
    rolling = out["round_name"].str.contains(r"open[- ]door|open acreage|permanent|rolling|dispositions|public offering|"
                                             r"land sale|aggregate", case=False, regex=True)
    stale = ((out["status"] == "open") & out["bid_deadline"].isna() & ~rolling
             & (out["launch_date"] < as_of - pd.Timedelta(days=365)))
    out["needs_review"] = pd.Series(lagging, index=out.index) | stale
    out["review_reason"] = ["status lags the dates" if l else ("open over a year with no deadline" if st else "")
                            for l, st in zip(lagging, stale)]
    return out


def upcoming_deadlines(df: pd.DataFrame, as_of=None, within_days: int = 90) -> pd.DataFrame:
    s = with_status(df, as_of)
    m = s["days_to_deadline"].between(0, within_days)
    return s.loc[m, ["round_id", "country", "round_name", "bid_deadline", "days_to_deadline",
                     "source_url"]].sort_values("bid_deadline")


def _ics_escape(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def to_ics(df: pd.DataFrame, stamp: str = "20261205T000000Z") -> str:
    """iCalendar (RFC 5545) with an all-day event per bid deadline and per result date.

    Import into Outlook, Google Calendar or Apple Calendar to get deadline reminders.
    Month-precision dates are skipped because they would show a wrong day.
    """
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//licensing-rounds-tracker//EN",
             "CALSCALE:GREGORIAN"]
    for _, r in df.iterrows():
        for col, label in (("bid_deadline", "Bid deadline"), ("award_date", "Results")):
            d = r[col]
            if pd.isna(d) or r.get(col + "_precision") == "month":
                continue
            day = d.strftime("%Y%m%d")
            nxt = (d + pd.Timedelta(days=1)).strftime("%Y%m%d")
            lines += ["BEGIN:VEVENT", f"UID:{r['round_id']}-{col}@licensing-rounds-tracker",
                      f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{day}", f"DTEND;VALUE=DATE:{nxt}",
                      f"SUMMARY:{_ics_escape(label + ': ' + r['round_name'] + ' (' + r['country'] + ')')}",
                      f"DESCRIPTION:{_ics_escape(r['source_url'])}", f"URL:{r['source_url']}",
                      "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
