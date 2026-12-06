# licensing-rounds-tracker

A tracker of oil and gas licensing rounds and lease sales around the world, onshore and offshore: what is open, what closes soon, who won and how much competition there was. Every entry links to its source. It comes with a checked starter dataset, a deadline calendar, an offline dashboard and map layers for ArcGIS Pro, QGIS and GeoLibre. Where the regulator publishes them, the official block outlines are included and appear on the map when you zoom in, each with its own attributes and the round's details. For exploration teams it adds block screening, a bid plan with internal milestones, a change log, Excel reports and generic connectors to external software.

![CI](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

![web map: rounds](docs/figures/webmap_world.png)

![timeline](docs/figures/timeline.png)

## Background

Licensing rounds decide who explores where for the next decade. The information is public but scattered across dozens of regulators' websites, press releases and gazettes, in several languages. Deadlines move often: India's OALP-X was extended repeatedly, and Bangladesh pushed its 2026 offshore round to March 2027. Commercial trackers are expensive.

This repository keeps a small, auditable dataset in which every row links to its source, says whether that source is official or secondary, and records when it was last checked. Anyone, from a policy analyst or journalist to a student, can see the overall picture and check each number against its source.

## What is in the dataset (status: 5 December 2026)

24 rounds in 13 countries, covering 2025–2027: Norway APA 2025/2026; the US Gulf "Big Beautiful Gulf" lease sales 1–3; Brazil's Open Acreage concession and production-sharing cycles; Nigeria 2025; Libya's first round since 2007; Algeria 2026; India OALP-X / XI and the special CBM round; Bangladesh 2026; Sri Lanka 2026; Indonesia 2026 phases I–II; Malaysia MBR 2026; three Australian releases; Cameroon 2025–26.

Each row includes launch, bid deadline and results dates; blocks offered and awarded; companies; bids; high bids or signature bonus; regime; and terrain. Rules the data follows:

- **Missing stays missing.** Nothing is estimated or back-filled. For example, Sri Lanka's bid deadline is empty because no official source confirmed it.
- **Precision is explicit.** A date known only to the month (e.g. Libya's launch, March 2025) is stored as `2025-03`. It is never shown as a specific day and is excluded from day-count indicators.
- **Discrepancies are noted.** When sources disagree (e.g. 26 vs 27 Bangladeshi blocks, 182,589 vs 191,986 km² for OALP-X), the `notes` column records it.
- **Status is computed, not assumed.** `with_status()` derives *announced / open / closed / awarded* from the dates for any reference day. Where that is newer than the last reported status, the row is flagged for re-verification.

## Quick start

```bash
pip install -e ".[dev]"
python examples/demo.py              # status, indicators, dashboard, calendar, map layer
bidrounds validate                   # dataset checks (also run in CI)
bidrounds status --within 120        # what closes in the next 120 days
bidrounds ics deadlines.ics          # import into Outlook / Google / Apple Calendar
bidrounds dashboard rounds.html      # single-file offline dashboard with source links
```

| Function | Purpose |
|---|---|
| `load_rounds`, `validate` | Load the shipped CSV (or your own with the same columns) and run more than 15 consistency checks |
| `with_status`, `upcoming_deadlines` | Date-derived status, days to deadline and a re-verification flag |
| `indicators` | Award rate, bids per awarded block, high bids per block, days open, days to results |
| `series_trend` | A recurring series over time, e.g. `USA-BBG` (US Gulf sales: −84% then +76% in high bids) |
| `to_ics` | RFC 5545 calendar of deadlines and results |
| `dashboard.build_html` | Sortable, filterable offline HTML table |

## Web map with block outlines

`bidrounds webmap rounds_map.html` writes one HTML file that works offline (Leaflet and the Natural Earth basemap are embedded; an OpenStreetMap background can be switched on when online). A copy is in [`docs/webmap/index.html`](docs/webmap/index.html): download it and open it in a browser, or enable GitHub Pages on the `docs` folder to host it.

- Zoomed out, each round is a point coloured by status. Click it for the full record and the source link.
- From zoom level 5, the block polygons appear. Click a block for its own attributes (block id, area, bids received, protraction or quadrant, depth limits where the regulator gives them), the regulator layer it came from, the retrieval date, and the round's authority, deadline, status and source.
- The side table lists the blocks in view; click a row to zoom to that block. The visible blocks can be downloaded as GeoJSON.

![web map: blocks](docs/figures/webmap_blocks.png)

### Where the block outlines come from

Blocks are read from each regulator's own GIS service, configured in [`src/bidrounds/data/block_feeds.json`](src/bidrounds/data/block_feeds.json), and stored per round in `src/bidrounds/data/blocks/`.

| Round | Source layer | Blocks on file |
|---|---|---|
| US Gulf BBG1, BBG2, BBG3 | BOEM lease-sale bid layers (blocks that received bids) | 181, 25, 59 (match the sale results in the dataset) |
| Norway APA 2025, APA 2026 | Sodir FactMaps layer 620, "Announced blocks hst" | fetched by the `Fetch block outlines` workflow |
| Australia 2025 Otway release | NOPTA Acreage Release Areas 2025 | fetched by the `Fetch block outlines` workflow |

`bidrounds blocks fetch <folder>` downloads them again; the `Fetch block outlines` GitHub workflow does the same and offers the result as a download for review. Other rounds have no machine-readable outlines yet: their regulators publish maps as PDFs or behind a data-room login. Adding a feed takes one entry in `block_feeds.json` (URL, filter, id field, which attributes to keep).

```bash
bidrounds blocks list                         # blocks and acreage per round
bidrounds blocks export blocks.gpkg           # also .parquet, .fgb, .geojson
```

## For exploration companies

The dataset tells you what is on offer. These tools help decide what to do about it. The worked example is `examples/exploration_company.py`.

```bash
pip install -e ".[gis,excel]"
python examples/exploration_company.py
bidrounds plan my_tracker.csv --ics bid_plan.ics --within 60   # your milestones, late ones first
bidrounds diff last_month.csv rounds.csv                        # what moved since the last update
bidrounds excel bid_pack.xlsx --tracker my_tracker.csv          # one workbook for the bid committee
bidrounds map rounds_map.png
```

| Module | What it is for |
|---|---|
| `blocks` | Load block outlines from a regulator's shapefile, geodatabase or ArcGIS REST layer (e.g. Sodir FactMaps, BOEM) into one schema; area on an equal-area projection; distance to fields, pipelines or ports |
| `sources` | Where each regulator publishes its block data (Norway, US Gulf, UK, Falklands so far) |
| `screening` | Weighted multi-criteria ranking of blocks or rounds with your own criteria, plus a test of how much the shortlist depends on the exact weights |
| `pipeline` | Your bid tracker (a CSV: stage, owner, partners, budget) and the internal milestones counted back from each deadline, exported to a calendar |
| `changes` | Field-by-field change log between two versions of the dataset, as a table or Markdown |
| `excel` | Rounds, country summary, upcoming deadlines, tracker and milestones in one workbook |
| `maps`, `webmap` | Static world and block maps for reports; the interactive web map |

![block screening](docs/figures/block_screening.png)

The blocks in this figure are a made-up grid. Real outlines come from the regulator feeds described above. Nothing in the screening is pre-scored: prospectivity, fiscal take and country risk are your company's own judgement, and the tool only makes the weighting explicit and testable.

## Connectors for external software

Many companies keep exploration data in a commercial platform (for example Kadme LUMIN, or a corporate GIS portal or document system). Their APIs are usually documented for customers only, so this repo does not target any product's endpoints. `bidrounds connect` offers two generic routes instead:

- **Data package:** `bidrounds connect --package drop_folder/ --blocks` writes CSV tables, GeoJSON or GeoPackage layers (rounds and block polygons) and a `metadata.json` describing them. Point it at a folder or bucket the target system already ingests.
- **REST push:** `bidrounds connect --config connector.json` posts the records as JSON batches to the endpoint, auth header and field names you take from the target system's API documentation (template: `examples/config/connector.example.json`; the token is read from the `CONNECTOR_TOKEN` environment variable). It is a dry run unless you add `--send`.

These have not been tested against any specific commercial product. Check the field mapping with the administrator of the target system first.

## GIS: ArcGIS Pro, QGIS and GeoLibre

```bash
pip install ".[server]"
bidrounds serve                      # OGC API - Features at http://127.0.0.1:8080
```

The service has two collections: `licensing_rounds` (points) and `licensing_blocks` (polygons, with the round's metadata on every block). The QGIS plugin and the ArcGIS Pro toolbox add the blocks layer with scale-dependent visibility, so the polygons appear only when you zoom in past about 1:5,000,000.

- **ArcGIS Pro:** Insert > Connections > Server > *New OGC API Server*, or use the Python toolbox `integrations/arcgis_pro/LicensingRounds.pyt` to copy the layer into a geodatabase.
- **QGIS:** add the URL as a *WFS / OGC API - Features* connection, or install the plugin in `integrations/qgis/`.
- **GeoLibre:** install the plugin in `integrations/geolibre/`, or open the GeoJSON / GeoParquet / FlatGeobuf export (`bidrounds export layers/ --format parquet`).

Each round is a point in its target area (e.g. the US Gulf, the Mannar basin) or at an approximate country centre. The `point_type` field tells which. Points are for navigation; the block outlines are the `licensing_blocks` layer. For rounds without a feed, load the regulator's file with `bidrounds.blocks.load_blocks` and save it as GeoPackage or GeoParquet, which ArcGIS Pro, QGIS, GeoLibre and geopandas all read. See [`integrations/README.md`](integrations/README.md).

## Contributing a round

New rounds and corrections are welcome. Every change needs an `https` source URL, `source_type` (prefer official regulator pages), and `last_verified`. `bidrounds validate` must pass. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Responsible use

This is an overview, not bidding advice. Always confirm dates, terms and eligibility with the regulator's official documents before acting. Data marked `secondary` comes from reputable trade press and should be re-checked against the regulator when an official page becomes available. Cross-country comparisons are rough: fiscal terms, block sizes and data access differ. Area-wide lease sales (like the US Gulf) are excluded from award rates because they offer the whole open area.

## Citation and license

See [`CITATION.cff`](CITATION.cff). Code under MIT; the dataset compiles facts from public sources, each attributed by URL.

---
Maintained by Michele Vittorio.
