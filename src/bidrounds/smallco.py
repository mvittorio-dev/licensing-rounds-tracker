"""A first pass for small exploration companies: which live rounds are realistic to enter?

Small companies are usually limited by preparation time, upfront cost (data package,
application fee, signature bonus), operator pre-qualification and the ability to work
onshore or in shallow water without a deepwater partner. ``shortlist`` ranks the rounds
that are open or announced on those practical grounds, using only what is in the dataset,
and says why each round scored as it did. It is a starting list for a conversation, not a
recommendation: prospectivity and fiscal terms are for your own team to judge.

Entry terms (data package cost, fees, pre-qualification, whether non-operators can bid)
are kept in ``data/entry_terms.csv`` and filled only from the round documents; a blank
means "not checked yet", never "free" or "not required".
"""
from __future__ import annotations

from importlib import resources

import pandas as pd

from .status import with_status

ROLLING = r"open[- ]door|open acreage|permanent|rolling|dispositions|public offering|land sale|aggregate"


def load_entry_terms() -> pd.DataFrame:
    with resources.files("bidrounds").joinpath("data/entry_terms.csv").open(encoding="utf-8") as f:
        return pd.read_csv(f, dtype=str).fillna("")


def shortlist(rounds: pd.DataFrame, as_of=None, min_prep_days: int = 45, outlines: pd.DataFrame | None = None,
              prefer_onshore: bool = True) -> pd.DataFrame:
    """Live rounds ranked by practical accessibility for a small company, with reasons.

    Points (0-100): time to prepare (30), onshore or mixed acreage (20, if ``prefer_onshore``),
    open-door / rolling format with no single deadline (15), official source (15), block
    outlines available (10), entry terms checked and recorded (10).
    ``outlines`` is the table from ``availability.outline_status``; pass it to use outlines.
    """
    s = with_status(rounds, as_of)
    live = s[s["status"].isin(["open", "announced"])].copy()
    terms = load_entry_terms().set_index("round_id")
    shown = set()
    if outlines is not None:
        shown = set(outlines.loc[outlines["outline_status"].isin(["official_gis", "pdf_coordinates", "map_digitised", "mixed"]),
                                 "round_id"])
    rows = []
    for _, r in live.iterrows():
        pts, why = 0, []
        rolling = bool(pd.Series([r["round_name"]]).str.contains(ROLLING, case=False, regex=True).iloc[0])
        d = r["days_to_deadline"]
        if pd.isna(d):
            if rolling:
                pts += 30; why.append("rolling offer, apply when ready")
            else:
                pts += 10; why.append("deadline not announced yet")
        elif d >= 2 * min_prep_days:
            pts += 30; why.append(f"{int(d)} days to the deadline")
        elif d >= min_prep_days:
            pts += 20; why.append(f"{int(d)} days to the deadline (tight)")
        else:
            why.append(f"only {int(d)} days to the deadline")
        if prefer_onshore:
            if r["terrain"] == "onshore":
                pts += 20; why.append("onshore")
            elif r["terrain"] == "mixed":
                pts += 10; why.append("onshore and offshore")
            else:
                why.append("offshore only")
        if rolling:
            pts += 15
        if r["source_type"] == "official":
            pts += 15
        else:
            why.append("trade-press source only")
        if r["round_id"] in shown:
            pts += 10; why.append("block outlines on the map")
        if r["round_id"] in terms.index and (terms.loc[[r["round_id"]]] != "").any(axis=None):
            pts += 10; why.append("entry terms recorded")
        if r.get("needs_review"):
            why.append("record needs re-checking")
        rows.append({"round_id": r["round_id"], "country": r["country"], "round_name": r["round_name"],
                     "status": r["status"], "terrain": r["terrain"], "regime": r["regime"],
                     "bid_deadline": r["bid_deadline"], "access_score": pts, "why": "; ".join(why),
                     "source_url": r["source_url"]})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values(["access_score", "bid_deadline"], ascending=[False, True]).reset_index(drop=True)
