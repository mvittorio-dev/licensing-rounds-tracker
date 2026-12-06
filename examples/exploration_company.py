"""How an exploration team might use the tracker: map, screen, plan, report, hand off.

python examples/exploration_company.py [--quick]

The rounds are the real shipped dataset. The block screening step uses a synthetic grid
with made-up geoscience scores, so its ranking cannot be mistaken for advice on real
acreage. Real outlines ship for the rounds listed in docs/BLOCK_OUTLINES.md
(bidrounds.blocks.load_round_blocks) and can be screened the same way with your own scores.
"""
import pathlib
import sys
import tempfile

import pandas as pd

from bidrounds import load_rounds, with_status
from bidrounds import pipeline
from bidrounds.changes import diff, to_markdown
from bidrounds.maps import block_map, world_map

AS_OF = "2026-12-05"
quick = "--quick" in sys.argv
root = pathlib.Path(__file__).resolve().parents[1]
fig = root / "docs" / "figures"
out = pathlib.Path(tempfile.mkdtemp(prefix="bidrounds_"))

rounds = with_status(load_rounds(), AS_OF)
if not quick:
    world_map(rounds, fig / "world_map.png")

# 0. Which live rounds are realistic for a small company to enter?
from bidrounds.smallco import shortlist
print("Small-company shortlist (practical access only, not prospectivity):")
print(shortlist(load_rounds(), AS_OF).head(8)[["access_score", "round_id", "why"]].to_string(index=False))

# 1. Bid pipeline: internal milestones counted back from each deadline
tracker = pipeline.load(root / "examples" / "config" / "bid_tracker.example.csv")
ms = pipeline.milestones(rounds, tracker)
print("Milestones due in the next 120 days (or overdue):")
print(pipeline.agenda(ms, AS_OF, 120)[["round_id", "milestone", "date", "when", "owner"]].to_string(index=False))
(out / "bid_plan.ics").write_text(pipeline.milestones_ics(ms), newline="")

# 2. What changed since the last update (simulated: one deadline moved, one result added)
old = load_rounds().copy()
old.loc[old.round_id == "BGD-OBR2026", "bid_deadline"] = pd.Timestamp("2026-12-31")
print("\nChanges since the previous version:")
print(to_markdown(diff(old, load_rounds())))

# 3. Block screening (needs geopandas)
try:
    import geopandas  # noqa: F401
except ImportError:
    print("geopandas not installed: skipping block screening, maps and the connector package")
    sys.exit(0)

from bidrounds import blocks as B
from bidrounds.connectors.generic import export_package
from bidrounds.excel import to_excel
from bidrounds.screening import score, weight_sensitivity

blk = B.demo_blocks()
from shapely.geometry import Point
infra = geopandas.GeoDataFrame({"name": ["Field A (made up)"]}, geometry=[Point(3.3, 58.15)], crs="EPSG:4326")
blk = B.distance_km(blk, infra, "dist_infrastructure_km")
# Same round, so fiscal terms and country risk are equal for every block; competition is
# your guess of rival bidders per block (here: more interest near the field).
blk["government_take_pct"] = 62.0
blk["political_risk"] = 0.2
blk["competition"] = (4 - blk["dist_infrastructure_km"] / 50).clip(lower=1).round()
ranked = score(blk, id_col="block_id")
ranked["p_top3"] = weight_sensitivity(ranked).reindex(ranked.index)
print("\nBlock shortlist (synthetic blocks):")
print(ranked[["block_id", "score", "rank", "p_top3", "prospectivity", "water_depth_m",
              "dist_infrastructure_km"]].head(6).round(3).to_string(index=False))
if not quick:
    block_map(ranked, "score", fig / "block_screening.png", "Synthetic blocks: screening score",
              overlay=infra, overlay_label="existing field (made up)")

# 4. Outputs for GIS, Excel and external software (generic connector package)
ranked.to_file(out / "blocks.gpkg", layer="blocks", driver="GPKG")
to_excel(out / "bid_pack.xlsx", rounds, blocks=ranked, bid_tracker=tracker, milestones=ms)
export_package(out / "connector_package", {"licensing_rounds": rounds}, {"screened_blocks": ranked},
               description="Licensing rounds and screened blocks (blocks are synthetic)")
print("\nwrote", sorted(p.name for p in out.iterdir()), "in", out)
