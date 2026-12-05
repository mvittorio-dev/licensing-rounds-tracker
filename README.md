# licensing-rounds-tracker

A tracker of oil and gas licensing rounds and lease sales around the world, onshore and offshore: what is open, what closes soon, who won and how much competition there was. Every entry links to its source. It comes with a checked starter dataset, a deadline calendar, an offline dashboard and map layers for ArcGIS Pro, QGIS and GeoLibre.

![CI](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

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

## GIS: ArcGIS Pro, QGIS and GeoLibre

```bash
pip install ".[server]"
bidrounds serve                      # OGC API - Features at http://127.0.0.1:8080
```

- **ArcGIS Pro:** Insert > Connections > Server > *New OGC API Server*, or use the Python toolbox `integrations/arcgis_pro/LicensingRounds.pyt` to copy the layer into a geodatabase.
- **QGIS:** add the URL as a *WFS / OGC API - Features* connection, or install the plugin in `integrations/qgis/`.
- **GeoLibre:** install the plugin in `integrations/geolibre/`, or open the GeoJSON / GeoParquet / FlatGeobuf export (`bidrounds export layers/ --format parquet`).

Each round is a point in its target area (e.g. the US Gulf, the Mannar basin) or at an approximate country centre. The `point_type` field tells which. Points are for navigation, not block boundaries; join official block polygons on `round_id`. See [`integrations/README.md`](integrations/README.md).

## Contributing a round

New rounds and corrections are welcome. Every change needs an `https` source URL, `source_type` (prefer official regulator pages), and `last_verified`. `bidrounds validate` must pass. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Responsible use

This is an overview, not bidding advice. Always confirm dates, terms and eligibility with the regulator's official documents before acting. Data marked `secondary` comes from reputable trade press and should be re-checked against the regulator when an official page becomes available. Cross-country comparisons are rough: fiscal terms, block sizes and data access differ. Area-wide lease sales (like the US Gulf) are excluded from award rates because they offer the whole open area.

## Citation and license

See [`CITATION.cff`](CITATION.cff). Code under MIT; the dataset compiles facts from public sources, each attributed by URL.

---
Maintained by Michele Vittorio.
