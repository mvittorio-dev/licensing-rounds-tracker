# licensing-rounds-tracker

A tracker of oil and gas licensing rounds and lease sales around the world, onshore and offshore: what is open, what closes soon, who won and how much competition there was. Every entry links to its source. It comes with a checked starter dataset, a deadline calendar, an offline dashboard and map layers for ArcGIS Pro, QGIS and GeoLibre. Where the regulator publishes them, the official block outlines are included and appear on the map when you zoom in, each with its own attributes and the round's details. For exploration teams it adds block screening, a bid plan with internal milestones, a change log, Excel reports and generic connectors to external software.

![CI](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

## Coverage at a glance

![coverage: world](docs/figures/coverage_world.png)

Every country is drawn. Colours show how each country awards oil and gas acreage; points are the licensing rounds, lease sales and acreage releases recorded for 2025-2027. Hatched countries have not been verified yet, which is not the same as "no licensing": they are on the list for the next update.

<!-- coverage:start -->
| | |
|---|---|
| Data checked up to | **2026-12-06** |
| Countries on the map | 177 (all of them are drawn) |
| Countries verified | 166 (67 from an official source); 7 of them are too small to be drawn as outlines at the map scale |
| Countries not yet verified | 18 (hatched on the maps) |
| How to apply | official procedure link for 98 countries: see [docs/APPLYING.md](docs/APPLYING.md) and [docs/BEFORE_YOU_APPLY.md](docs/BEFORE_YOU_APPLY.md) |
| Rounds recorded (2025-2027) | 137 in 59 countries |
| Rounds from official sources | 74 (others from trade press, marked `secondary`) |
| Rounds open or announced | 26 open, 14 announced |
| Rounds with block outlines on the map | 27 (3180 blocks); 0 more awaiting review |
| Rounds without public outlines | 110, each with the reason and the open sources found: see [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md) |
<!-- coverage:end -->

Regional maps: [Europe](docs/figures/coverage_europe.png) · [Africa and the Middle East](docs/figures/coverage_africa_mideast.png) · [the Americas](docs/figures/coverage_americas.png) · [Asia and the Pacific](docs/figures/coverage_asia_pacific.png). The full country-by-country list, with the source for each, is in [docs/COVERAGE.md](docs/COVERAGE.md).

![coverage: Europe](docs/figures/coverage_europe.png)

![coverage charts](docs/figures/coverage_charts.png)

**Thinking of applying for a licence?** Each country lists the official application procedure, when applications are possible and what to verify, with every source labelled *official* or *secondary*: see [docs/APPLYING.md](docs/APPLYING.md) and read [docs/BEFORE_YOU_APPLY.md](docs/BEFORE_YOU_APPLY.md) first. This tracker is not an official source; always confirm with the licensing authority.

**How complete and how current is it?** Each country row and each round carries a source link, a `source_type` (`official` for the regulator or ministry, `secondary` for trade press) and a `last_verified` date. The numbers above are recomputed from the data by `examples/coverage_report.py`, so they always match the files. Rounds move quickly (deadlines get extended, results come out late), so treat anything older than a few weeks as needing a re-check; `bidrounds status` flags rounds whose dates imply a newer status than the one last reported. Updates are welcome as pull requests (see [Contributing a round](#contributing-a-round)).

![timeline](docs/figures/timeline.png)


## Background

Licensing rounds decide who explores where for the next decade. The information is public but scattered across dozens of regulators' websites, press releases and gazettes, in several languages. Deadlines move often: India's OALP-X was extended repeatedly, and Bangladesh pushed its 2026 offshore round to March 2027. Commercial trackers are expensive.

This repository keeps a small, auditable dataset in which every row links to its source, says whether that source is official or secondary, and records when it was last checked. Anyone, from a policy analyst or journalist to a student, can see the overall picture and check each number against its source.

## What is in the dataset

Two tables, both in `src/bidrounds/data/`:

- `rounds.csv`: one row per licensing round, bid round, lease sale or acreage release launched, open, closed or awarded from January 2025, plus rounds officially announced for 2027. The numbers are in the coverage table above. For large recurring programmes (US onshore federal sales, Canadian provincial land sales, Russian subsoil auctions) a row covers a quarter, a year or a province, as its notes explain, so adding those rows together can double-count.
- `countries.csv`: one row per country with how it awards acreage (licensing rounds, open door or permanent offer, direct negotiation, mixed, moratorium, or no upstream licensing), the regulator, a two-sentence status, its rounds and a source. See [docs/COVERAGE.md](docs/COVERAGE.md).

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

`bidrounds webmap rounds_map.html` writes one HTML file that works offline (Leaflet and the Natural Earth basemap are embedded; an OpenStreetMap background can be switched on when online). A copy is in [`docs/webmap/index.html`](docs/webmap/index.html): download it and open it in a browser, or enable GitHub Pages on the `docs` folder to host it. For a hosted site, `bidrounds webmap site/index.html --split-blocks` writes each round's blocks to `site/blocks/<round_id>.json` and the page fetches a round only when it comes into view or is chosen, so the first load is about 1.4 MB instead of about 5 MB (this version needs a web server; the single file does not).

- Zoomed out, every country is shaded by how it awards acreage (click for regulator, status and source), and each round is a point coloured by status (click for the full record and the source link).
- From zoom level 5, the block polygons appear. Click a block for its own attributes (block id, area, bids received, protraction or quadrant, depth limits where the regulator gives them), the regulator layer it came from, the retrieval date, and the round's authority, deadline, status and source.
- The side table lists the blocks in view; click a row to zoom to that block. The visible blocks can be downloaded as GeoJSON.

![web map: world](docs/figures/webmap_world.png)

![web map: blocks](docs/figures/webmap_blocks.png)

![web map: Norway APA blocks](docs/figures/webmap_blocks_norway.png)

### Where the block outlines come from

Blocks are read from each regulator's own GIS service, configured in [`src/bidrounds/data/block_feeds.json`](src/bidrounds/data/block_feeds.json), and stored per round in `src/bidrounds/data/blocks/`.

| Round | Source layer | Blocks on file |
|---|---|---|
| US Gulf BBG1, BBG2, BBG3 | BOEM lease-sale bid layers (blocks that received bids) | 181, 25, 59 (match the sale results in the dataset) |
| Norway APA 2025, APA 2026 | Sodir FactMaps layer 620, "Announced blocks hst" | 1,144 and 1,204 (blocks open for application at each round's lock date) |
| Australia 2025 Otway release | NOPTA Acreage Release Areas 2025 | 5 (their areas add up to 24,676 km², matching NOPTA's published areas) |

`bidrounds blocks fetch <folder>` downloads them again. The `Update block outlines (pull request)` GitHub workflow does the same on GitHub's servers and opens a pull request with the new files, so every change is reviewed before it reaches `main`. Each block records where its outline comes from in `geometry_source`:

| `geometry_source` | Meaning | How it looks on the web map |
|---|---|---|
| `official_gis` | The regulator's own GIS layer or file | solid dark outline |
| `pdf_coordinates` | Generated by this app from the corner coordinates printed in an official PDF (gazette, tender notice). Exact to the published coordinates, straight edges between them; the PDF link and page are in the attributes | dashed magenta outline, and the popup says it was generated by the app |
| `map_digitised` | Approximate: traced by this app from an official map image when no coordinates are published. Georeferenced with at least 4 control points; each block carries `error_km`, the estimated position error, and is rejected if that exceeds 5 km or the area differs from a published value by more than 10% | dotted orange outline; the popup says it is approximate and gives the error |

Rounds configured to be rebuilt from official documents (each one opens a pull request for review before it reaches the map):

| Round | Document | Coordinates as published | Caveat |
|---|---|---|---|
| Greece, HEREMA 2025 (4 areas) | EU Official Journal C/2025/3335 | WGS 84, degrees-minutes-seconds | none |
| Poland, 7th round (Gostyń) | EU Official Journal C/2025/3002 | PL-1992 (EPSG:2180), X = northing | none |
| Poland, Dunajec | EU Official Journal C/2025/5530 | PL-1992 (EPSG:2180) | outer boundary only; the three exclusion areas are not cut out yet |
| Croatia, onshore open door 2025 (3 blocks) | AZU tender documentation, Annex 3 | HTRS96/TM (EPSG:3765) | areas checked against the published km² |
| Bulgaria, Block 1-26 Khan Tervel | EU Official Journal C/2024/3850 | WGS 84, DMS | none |
| Ukraine, PSA 2025 (Mezhyhirska, Svichanska) | Ministry of Energy tender documents | DMS | datum not stated; plotted as WGS 84 (possible shift up to ~100 m) |
| Lebanon, 3rd licensing round | Decree 42/2017 (FAOLEX copy) | decimal degrees + UTM 36N | scanned text; check vertices |
| Angola, KON 3, 13, 14 | Presidential decrees, Anexo A (lex.ao) | DMS in sentences, RSAO13 datum | plotted as WGS 84 (difference under 10 m) |
| Australia, Northern Territory EPNT26-1 | NT Government Gazette S11 | graticular block numbers on map sheets SD53 and SE53 (not coordinates) | 46 full 5-minute blocks drawn; the 4 part blocks are left out because their boundaries are not given |

The regulators' sites are fetched by the GitHub workflow, so the outlines appear after the first workflow run and review. Australian releases that list graticular block numbers instead of coordinates are converted by `graticular.py`: blocks are 5-minute cells numbered row by row from the north-west corner of each 1:1,000,000 map sheet, starting at 1 in the Northern Territory and at 5001 in Western Australia (checked against WA's official release-area outlines).

**Rounds without outlines are not hidden.** Many regulators keep block coordinates in paid bid packages, data rooms or registration portals, or have not released the blocks yet. Every round still appears on the map, and its popup says why outlines are missing and links to the open sources that were found (announcements, maps, gazettes). The full list is in [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md). When an official source turns up, it is added as a feed and the round switches to *Shown* after review. `bidrounds outlines` prints the same table.

Where a regulator publishes only a map picture or nothing at all, the round has no outline and its record says so. Adding a feed takes one entry in `block_feeds.json`: an ArcGIS REST layer, a downloadable file, or a PDF with the pages, coordinate notation, datum and a pattern that marks where each block starts (see `bidrounds.pdfblocks`).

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
| `sources`, `data/block_feeds.json` | Where each regulator publishes its block data: GIS layers, shapefiles and coordinate tables in gazettes, for the rounds listed in [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md) |
| `availability` | For every round, whether outlines are public and, if not, why (paid data package, portal, map image only, not yet published) with the open sources found |
| `smallco` | Shortlist of live rounds a small company can realistically enter (see below) |
| `screening` | Weighted multi-criteria ranking of blocks or rounds with your own criteria, plus a test of how much the shortlist depends on the exact weights |
| `pipeline` | Your bid tracker (a CSV: stage, owner, partners, budget) and the internal milestones counted back from each deadline, exported to a calendar |
| `changes` | Field-by-field change log between two versions of the dataset, as a table or Markdown |
| `excel` | Rounds, country summary, upcoming deadlines, tracker and milestones in one workbook |
| `maps`, `webmap` | Static world and block maps for reports; the interactive web map |

![block screening](docs/figures/block_screening.png)

The blocks in this figure are a made-up grid. Real outlines come from the regulator feeds described above. Nothing in the screening is pre-scored: prospectivity, fiscal take and country risk are your company's own judgement, and the tool only makes the weighting explicit and testable.

### For small companies

A small team usually cannot buy every data package or chase every deadline. `bidrounds shortlist` ranks the rounds that are open or announced on practical grounds only, and says why:

```bash
bidrounds shortlist                    # favours onshore; at least 45 days to prepare
bidrounds shortlist --any-terrain --min-prep-days 60
```

| Points | For |
|---|---|
| 30 | Time to prepare: twice your minimum preparation time, or a rolling offer with no single deadline |
| 20 | Onshore acreage (10 for rounds with both onshore and offshore blocks) |
| 15 | Open-door or rolling format |
| 15 | Official source (trade-press-only records are flagged) |
| 10 | Block outlines on the map |
| 10 | Entry terms recorded |

Entry terms (data package cost, application fee, minimum work commitment, operator pre-qualification, whether non-operators can bid, local-partner rules) go in `src/bidrounds/data/entry_terms.csv`, filled only from the round documents. A blank means *not checked yet*, never *free* or *not required*. The scheduled research run fills it in as it re-checks rounds. The shortlist is a starting list for a conversation, not a recommendation: prospectivity and fiscal terms are for your team to judge.

Records whose status lags the dates, or that have been "open" for over a year with no deadline, are flagged `needs_review` with a `review_reason`, so you know which ones to re-check before relying on them.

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
