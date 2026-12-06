"""Round status as of any date, upcoming deadlines and an iCalendar export."""
from __future__ import annotations

import pandas as pd


def deadline_end(value, precision):
    """Last day a deadline can fall on: the date itself, or the month's last day for 'YYYY-MM'."""
    if pd.isna(value):
        return value
    return value + pd.offsets.MonthEnd(0) if precision == "month" else value


def status_as_of(row, as_of) -> str:
    """Status implied by the dates, independent of what was last reported.

    announced -> open (launched, deadline ahead) -> closed (deadline passed, no results)
    -> awarded (results public). A month-precision launch counts from the 1st of the month;
    a month-precision deadline counts to the last day of the month, so a round due "in
    December" is not shown as closed on 2 December. A round that ended with zero blocks
    awarded (no bids, or all bids rejected) is closed, never awarded. A cancelled round
    stays cancelled.
    """
    as_of = pd.Timestamp(as_of)
    if row.get("status_reported") == "cancelled":
        return "cancelled"
    no_awards = row.get("blocks_awarded") == 0
    if not pd.isna(row["award_date"]) and row["award_date"] <= as_of and not no_awards:
        return "awarded"
    # Results reported without a date: keep "awarded" even though the deadline has passed.
    if row.get("status_reported") == "awarded" and pd.isna(row["award_date"]) and not no_awards:
        return "awarded"
    deadline = deadline_end(row["bid_deadline"], row.get("bid_deadline_precision"))
    if not pd.isna(deadline) and deadline < as_of:
        return "closed"
    if no_awards and not pd.isna(row["award_date"]) and row["award_date"] <= as_of:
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
    prec = out["bid_deadline_precision"] if "bid_deadline_precision" in out else pd.Series(None, index=out.index)
    ends = pd.to_datetime([deadline_end(v, p) for v, p in zip(out["bid_deadline"], prec)])
    # Days to the latest possible deadline; for month-only deadlines the exact day is unknown.
    out["days_to_deadline"] = (pd.Series(ends, index=out.index) - as_of).dt.days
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


def urgency(df: pd.DataFrame, as_of=None) -> pd.DataFrame:
    """Rounds ordered from most to least urgent, with an ``urgency_rank`` (1 = most urgent).

    Order: open rounds with a deadline ahead (soonest first), open rounds with no deadline on
    file, announced rounds (by launch date), then closed, awarded and cancelled rounds (most
    recent deadline first). Month-only deadlines count to the end of the month.
    """
    s = with_status(df, as_of)
    group = s["status"].map({"open": 1, "announced": 2, "closed": 3, "awarded": 4, "cancelled": 5}).fillna(6)
    open_dated = (s["status"] == "open") & s["days_to_deadline"].notna()
    group = group.where(~open_dated, 0)
    key2 = s["days_to_deadline"].where(group == 0, -s["days_to_deadline"].fillna(-10**6))
    key2 = key2.where(group != 2, (s["launch_date"] - pd.Timestamp("2000-01-01")).dt.days.fillna(10**6))
    out = s.assign(_g=group, _k=key2).sort_values(["_g", "_k", "round_id"]).drop(columns=["_g", "_k"])
    out["urgency_rank"] = range(1, len(out) + 1)
    return out


def upcoming_deadlines(df: pd.DataFrame, as_of=None, within_days: int = 90) -> pd.DataFrame:
    s = with_status(df, as_of)
    m = s["days_to_deadline"].between(0, within_days)
    return s.loc[m, ["round_id", "country", "round_name", "bid_deadline", "days_to_deadline",
                     "source_url"]].sort_values("bid_deadline")


def _ics_escape(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics_fold(line: str) -> str:
    """Fold a content line at 75 octets (RFC 5545 section 3.1), never splitting a UTF-8 character."""
    out, cur, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > (75 if not out else 74):
            out.append(cur)
            cur, size = "", 0
        cur += ch
        size += n
    out.append(cur)
    return "\r\n ".join(out)


def ics_join(lines) -> str:
    return "\r\n".join(ics_fold(x) for x in lines) + "\r\n"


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
    return ics_join(lines)
