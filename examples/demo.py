"""Demo: validate the dataset, show status and indicators, write dashboard, calendar and map layers.

    python examples/demo.py            # status as of today
    python examples/demo.py --quick    # fixed status date (used in CI)
"""
import pathlib
import sys

import pandas as pd

from bidrounds import country_summary, indicators, load_rounds, series_trend, to_ics, validate, with_status
from bidrounds.dashboard import build_html
from bidrounds.gis_layers import build_layer
from bidrounds.gisio import export
from bidrounds.plots import timeline

as_of = "2026-12-05" if "--quick" in sys.argv else None
out = pathlib.Path("outputs")
out.mkdir(exist_ok=True)

df = load_rounds()
issues = validate(df)
print(f"{len(df)} rounds, {df['country'].nunique()} countries; validation issues: {len(issues)}")

s = with_status(df, as_of)
print("\nStatus counts:\n", s["status"].value_counts().to_string())
print("\nRows to re-verify (dates suggest a newer status than last reported):")
print(s.loc[s["needs_review"], ["round_id", "status_reported", "status"]].to_string(index=False) or "none")

with pd.option_context("display.width", 140, "display.float_format", "{:.2f}".format):
    print("\nIndicators (where both inputs exist):")
    print(indicators(df).dropna(subset=["award_rate"])[["round_id", "award_rate"]].to_string(index=False))
    print("\nUS Gulf lease sales under the One Big Beautiful Bill Act:")
    print(series_trend(df, "USA-BBG").to_string(index=False))
    print("\nBy country:\n", country_summary(df).to_string())

timeline(df, as_of, out / "timeline.png", live_only=True,
         title="Open, announced and recently closed rounds: launch to bid deadline (red line = today)")
(out / "dashboard.html").write_text(build_html(df, as_of), encoding="utf-8")
(out / "rounds.ics").write_text(to_ics(df), newline="")
export(build_layer(as_of=as_of), out / "licensing_rounds.geojson")
print(f"\nWrote {out}/timeline.png, dashboard.html, rounds.ics and licensing_rounds.geojson")
