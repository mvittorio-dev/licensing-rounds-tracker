"""Timeline chart: one bar per round from launch to bid deadline, plus result markers."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from .status import with_status

COLORS = {"open": "#1b9e4b", "announced": "#7b4fc0", "closed": "#d98a1c", "awarded": "#4a5a80",
          "cancelled": "#999999"}


def timeline(df: pd.DataFrame, as_of=None, path=None, live_only: bool = False, title=None):
    """Gantt-style bars from launch to deadline (or results). ``live_only`` keeps rounds that
    are open or announced, or whose deadline is within the last 120 days."""
    s = with_status(df, as_of).sort_values("bid_deadline", na_position="last")
    if live_only:
        ref = pd.Timestamp(as_of or pd.Timestamp.today())
        recent = s["bid_deadline"] >= ref - pd.Timedelta(days=120)
        s = s[s["status"].isin(["open", "announced"]) | recent]
    s = s[~s["bid_deadline"].isna() | ~s["launch_date"].isna()]
    fig, ax = plt.subplots(figsize=(11, 0.34 * len(s) + 1.6))
    for i, (_, r) in enumerate(s.iterrows()):
        start = r["launch_date"] if not pd.isna(r["launch_date"]) else r["bid_deadline"]
        end = next((d for d in (r["bid_deadline"], r["award_date"]) if not pd.isna(d)),
                   pd.Timestamp(as_of or pd.Timestamp.today()))
        ax.barh(i, (end - start).days or 3, left=start, height=0.55, color=COLORS[r["status"]])
        if not pd.isna(r["award_date"]):
            ax.plot(r["award_date"], i, marker="D", color="#222", ms=5)
    ax.axvline(pd.Timestamp(as_of or pd.Timestamp.today()), color="#c0392b", ls="--", lw=1)
    ax.set_yticks(range(len(s)))
    ax.set_yticklabels([f"{c}: {n[:62]}" for c, n in zip(s["country"], s["round_name"])], fontsize=8)
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLORS.values()][:4]
    ax.legend(handles + [plt.Line2D([], [], marker="D", ls="", color="#222")],
              list(COLORS)[:4] + ["results"], loc="lower left", fontsize=8, ncol=5)
    ax.set_title(title or "Licensing rounds: launch to bid deadline (red line = status date)")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=130)
    return fig
