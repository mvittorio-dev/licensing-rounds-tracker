# licensing-rounds-tracker

**The open map of where oil and gas acreage is on offer, who holds the licences around it, and what is already drilled and piped there, with every record linked to its source.**

**[Open the live map](https://mvittorio-dev.github.io/licensing-rounds-tracker/webmap/)** ·
[Dashboard](https://mvittorio-dev.github.io/licensing-rounds-tracker/) ·
[Deadline calendar (subscribe)](https://mvittorio-dev.github.io/licensing-rounds-tracker/deadlines.ics) ·
[RSS feed](https://mvittorio-dev.github.io/licensing-rounds-tracker/feed.xml) ·
[Data changelog](docs/CHANGELOG-data.md) ·
[Cite](CITATION.cff)

[![CI](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/ci.yml)
[![Weekly data update](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/update-layers.yml/badge.svg)](https://github.com/mvittorio-dev/licensing-rounds-tracker/actions/workflows/update-layers.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25098329.svg)](https://doi.org/10.5281/zenodo.25098329)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/mvittorio-dev/licensing-rounds-tracker?label=release)](https://github.com/mvittorio-dev/licensing-rounds-tracker/releases)

[![The web map: Equinor Energy AS licences highlighted on the Norwegian shelf, the list of what is on file in view, and the rounds dashboard](docs/img/webmap.png)](https://mvittorio-dev.github.io/licensing-rounds-tracker/webmap/)

**What you get**

- **Every licensing round, lease sale and acreage release for 2025-2027** that could be verified, with deadlines, blocks offered and awarded, bids and the official source of each record (numbers in the coverage table below), plus how every country awards acreage.
- **Licences, wells, pipelines, facilities and fields** from the regulators' own open-data services (Norway, UK, Netherlands, US, Canada, Brazil, Australia, New Zealand, EMODnet for other European seas and more), each feature linked to its official record. Where no official layer exists, gaps are filled with OGIM, Global Energy Monitor and OpenStreetMap data, marked "not official" everywhere they appear.
- **A map that tells you what is in view**: for any area it lists which licences, wells and pipelines are on file and from which sources, and an **operator search** highlights everything a company holds or operates. Every view has its own link (**Copy link to this view**), for example [Equinor's acreage on the Norwegian shelf](https://mvittorio-dev.github.io/licensing-rounds-tracker/webmap/#map=6/58.500/3.000&show=licences,pipelines&op=Equinor%20Energy%20AS). The map also works on phones.
- **Updated every week, automatically**: new data go live only when the tests pass and no layer has shrunk suspiciously; every change is logged in the [data changelog](docs/CHANGELOG-data.md).
- **Use it anywhere**: calendar and RSS feeds, CSV/Excel, GeoPackage, GeoParquet, an OGC API - Features service, and ready-made set-ups for ArcGIS Pro, QGIS and MapServer.

<details><summary>More detail</summary>

A tracker of oil and gas licensing rounds and lease sales around the world, onshore and offshore: what is open, what closes soon, who won and how much competition there was. Every entry links to its source. It comes with a checked starter dataset, a deadline calendar, an offline dashboard and map layers for ArcGIS Pro, QGIS and GeoLibre. Where the regulator publishes them, the official block outlines are included and appear on the map when you zoom in, each with its own attributes and the round's details. The web map can also show, as switchable layers, the licences already awarded, wells by status, existing and planned pipelines, facilities and fields, from the regulators' own open-data services (Norway, UK, Netherlands, US federal offshore, Brazil, Australia, and other European seas through the EU's EMODnet service), each feature with its full attribute table and a link to its official record: see [docs/LAYERS.md](docs/LAYERS.md). For exploration teams it adds block screening, a bid plan with internal milestones, a change log, Excel reports and generic connectors to external software.

</details>

## Coverage

![coverage: world](docs/figures/coverage_world.png)

Every country is drawn. Colours show how each country awards oil and gas acreage; points are the licensing rounds, lease sales and acreage releases recorded for 2025-2027. Hatched countries have not been verified yet, which is not the same as "no licensing": they are on the list for the next update.

<!-- coverage:start -->
| | |
|---|---|
| Data checked up to | **2027-01-01** (rounds); licences, wells and pipelines updated **2026-12-28**; weekly updates are listed in [docs/CHANGELOG-data.md](docs/CHANGELOG-data.md) |
| Countries on the map | 177 (all of them are drawn) |
| Countries verified | 166 (68 from an official source); 7 of them are too small to be drawn as outlines at the map scale |
| Countries not yet verified | 18 (hatched on the maps) |
| How to apply | official procedure link for 103 countries: see [docs/APPLYING.md](docs/APPLYING.md) and [docs/BEFORE_YOU_APPLY.md](docs/BEFORE_YOU_APPLY.md) |
| Rounds recorded (2025-2027) | 144 in 61 countries |
| Rounds from official sources | 83 (others from trade press, marked `secondary`) |
| Rounds open or announced | 23 open, 21 announced |
| Licences, wells, pipelines (official open data) | licences 8,848, wells 189,778, pipelines 141,778, facilities 13,407, fields 2,235 in 32 countries: see [docs/LAYERS.md](docs/LAYERS.md) |
| Compiled or community-mapped, not official (OGIM v3.1, Global Energy Monitor, OpenStreetMap) | licences 608, wells 246,078, pipelines 35,338, facilities 56,949, fields 22,285 covering 169 countries, only where no official layer of that kind exists; plus well-density summaries for the US lower 48, Alberta and Saskatchewan |
| Rounds with block outlines on the map | 28 (3214 blocks); 0 more awaiting review |
| Rounds without public outlines | 116, each with the reason and the open sources found: see [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md) |
<!-- coverage:end -->

<!-- deadlines:start -->
**Next deadlines (most urgent first, as of 2027-01-01)**: open rounds with a deadline, soonest first, then open rounds with no deadline on file, then announced rounds. Always confirm the date with the regulator; see [docs/BEFORE_YOU_APPLY.md](docs/BEFORE_YOU_APPLY.md).

| # | Deadline | Days left | Country | Round | Status | Source |
|---|---|---|---|---|---|---|
| 1 | 2027-01-08 | 7 | Tunisia | Joint Oil (Libya-Tunisia) bid round: Zarat development and Joint Oil Block exploration (`TUN-JOINTOIL2026`) | open | [secondary](https://www.energy-pedia.com/news/tunisia/joint-oil-provides-update-on-launched-bid-round-for-zarat-development-and-joint-oil-block-exploration-205778) |
| 2 | 2027-01-27 | 26 | Egypt | Egypt 2026 International Bid Round: EGPC (Gulf of Suez, Sinai, Western Desert; via EUG) (`EGY-EGPC2026`) | open | [official](https://egas.com.eg/w/minister-of-petroleum-and-mineral-resources-announces-egypt-s-launch-of-a-major-international-bid-round-for-investment-in-oil-and-gas-exploration-in-14-blocks) |
| 3 | 2027-01-27 | 26 | Israel | Fifth Offshore Bid Round (`ISR-OBR5`) | open | [secondary](https://www.mees.com/2026/7/10/oil-gas/israel-finally-launches-fifth-offshore-bid-round/f75385e0-7c57-11f1-b0c4-215384d3a6c6) |
| 4 | 2027-02-15 | 45 | Egypt | Egypt 2026 International Bid Round: EGAS (Mediterranean, Nile Delta, North Sinai; via EUG) (`EGY-EUG2026`) | open | [official](https://egas.com.eg/w/minister-of-petroleum-and-mineral-resources-announces-egypt-s-launch-of-a-major-international-bid-round-for-investment-in-oil-and-gas-exploration-in-14-blocks) |
| 5 | 2027-02-19 | 49 | Australia | Western Australia Petroleum Acreage Release 1 of 2026 (`AUS-WA2026`) | open | [official](https://www.wa.gov.au/service/natural-resources/energy-resources/petroleum-acreage-release-1-of-2026) |
| 6 | 2027-03-03 | 61 | United States | Big Beautiful Cook Inlet 2 (BBC2) OCS oil and gas lease sale (`USA-BBC2`) | open | [official](https://public-inspection.federalregister.gov/2026-20892.pdf) |
| 7 | 2027-03-31 | 89 | Bangladesh | Offshore Bidding Round 2026 (`BGD-OBR2026`) | open | [official](https://www.bppa.gov.bd/advertisement-works/details-97573.html) |
| 8 | 2027-03 | 89 | United States | Gulf of America Lease Sale Big Beautiful Gulf 4 (BBG4) (`USA-BBG4`) | open | [official](https://www.boem.gov/oil-gas-energy/leasing/big-beautiful-gulf-4-bbg4-oil-gas-lease-sale) |
| 9 | 2027-04-07 | 96 | Argentina | Neuquén Plan Exploratorio Ronda 2/2026 (Vaca Muerta gas) (`ARG-NQN26R2`) | open | [secondary](https://www.iprofesional.com/energia/470733-vaca-muerta-neuquen-sale-al-mercado-a-licitar-diez-areas-de-gas) |
| 10 | 2027-04-15 | 104 | Liberia | 2026 Offshore Direct Negotiation Licensing Round (`LBR-DNLR2026`) | open | [secondary](https://frontpageafricaonline.com/liberia-opens-15-offshore-blocks-to-international-oil-companies/) |
| 11 | 2027-04-15 | 104 | Nigeria | 2026 Nigeria Upstream Licensing Round (`NGA-LR2026`) | open | [official](https://br2026.nuprc.gov.ng/media/i5fdecf3/2026-guidelines-review-2111206-upload-pdf_final.pdf) |
| 12 | 2027-05-28 | 147 | Cameroon | 2026 Bid Round (6 blocks, launched at AEW 2026) (`CMR-BR2026B`) | open | [secondary](https://africaoilgasreport.com/2026/10/farm-in-farm-out/cameroon-returns-to-the-bid-round-market-six-months-after-with-six-blocks/) |
| 13 | 2027-12-31 | 364 | Slovenia | Javni razpis za izbor nosilca rudarske pravice za izkoriscanje mineralnih surovin nafta in zemeljski plin v pridobivalnem prostoru Murska depresija (`SVN-MURSKA2026`) | open | [official](https://www.gov.si/zbirke/javne-objave/javni-razpis-za-izbor-nosilca-rudarske-pravice-za-izkoriscanje-mineralnih-surovin-nafta-in-zemeljski-plin-v-pridobivalnem-prostoru-murska-depresija/) |
| 14 | not on file |  | Canada | Alberta public offerings of Crown PNG and oil sands rights, 2026 (aggregate) (`CAN-AB2026`) | open | [official](https://www.alberta.ca/petroleum-natural-gas-sales) |
| 15 | not on file |  | Canada | British Columbia Crown PNG tenure dispositions, 2026 (aggregate) and 2027 schedule (`CAN-BC2026`) | open | [official](https://www2.gov.bc.ca/assets/gov/farming-natural-resources-and-industry/natural-gas-oil/png-crown-sale/results/results-2026-2027/nov26res.pdf) |
| 16 | not on file |  | Canada | Saskatchewan Crown oil and gas public offerings, fiscal 2026-27 (aggregate) (`CAN-SK2627`) | open | [official](https://www.saskatchewan.ca/government/news-and-media/2026/october/09/october-oil-and-gas-public-offering-raises-29-million-in-revenue) |
| 17 | not on file |  | India | Special OALP deepwater/ultra-deepwater monthly windows (Samudra Manthan) (`IND-OALPSPDW2026`) | open | [secondary](https://swarajyamag.com/news-brief/india-opens-year-round-bidding-for-deepwater-oil-and-gas-blocks-under-rs-83734-crore-samudra-manthan-scheme) |
| 18 | not on file |  | Sri Lanka | Sri Lanka Licensing Round 2026 (SL2026-01) (`LKA-SL2026`) | open | [secondary](https://www.worldoil.com/news/2026/8/25/sri-lanka-offers-four-offshore-exploration-blocks-in-new-licensing-round/) |
| 19 | not on file |  | Malta | Open acreage on a permanent basis (exploration licence or exploration and production licence) (`MLT-OPENACREAGE2026`) | open | [official](https://eur-lex.europa.eu/eli/C/2026/1943/oj/eng/pdf) |
| 20 | not on file |  | Mongolia | Open International Petroleum Tender 2026 (16 blocks) (`MNG-OIT2026`) | open | [official](https://mrpam.gov.mn/news/international-petroleum-tender-announcement) |
| 21 | not on file |  | Malaysia | Malaysia Bid Round 2026 (MBR 2026) (`MYS-MBR2026`) | open | [official](https://www.petronas.com/media/media-releases/petronas-launches-malaysia-bid-round-2026-strengthening-malaysia-energy) |
| 22 | not on file |  | Suriname | Staatsolie Offshore Open-Door Offering (`SUR-OD2025`) | open | [official](https://www.staatsolie.com/en/news/staatsolie-launches-open-door-offering/) |
| 23 | not on file |  | United States | BLM oil and gas lease sales Q4 2026 (partial) (`USA-BLM26Q4`) | open | [official](https://www.blm.gov/press-release/blm-oil-and-gas-lease-sale-new-mexico-oklahoma-kansas-and-texas-generates-more-125) |
| 24 | not on file |  | Angola | 2025 Licensing Round (last cycle of 2019-2025 multi-year strategy) (`AGO-LR2025`) | announced | [official](https://anpg.co.ao/wp-content/uploads/2025/07/0.Opportunities_2025_Adv.pdf) |
| 25 | not on file |  | Angola | Post-2025 acreage opening (multi-year rounds to be dropped; >100 blocks, mainly onshore) (`AGO-OPEN2027`) | announced | [secondary](https://www.oedigital.com/amp/news/543704-angola-plans-faster-oil-and-gas-licensing-to-boost-investment) |
| 26 | not on file |  | Argentina | Concurso Público Internacional - permiso de exploración offshore CAN_200 (Cuenca Argentina Norte) (`ARG-CAN200`) | announced | [secondary](https://www.bakermckenzie.com/en/insight/publications/2026/07/offshore-arg-launches-new-international-tender-in-the-north-argentina-basin) |
| 27 | not on file |  | Bangladesh | Onshore bidding round (planned) (`BGD-ONBR2026`) | announced | [secondary](https://thefinancialexpress.com.bd/trade/hydrocarbon-exploration-govt-plans-onshore-bid-round-after-28-years) |
| 28 | not on file |  | DR Congo | Relaunched hydrocarbon block tender (52 new blocks) (`COD-LR2025`) | announced | [secondary](https://acp.cd/economie/rdc-cinquante-deux-blocs-petroliers-sains-prets-pour-lexploration-ministre-des-hydrocarbures/) |
| 29 | not on file |  | Republic of the Congo | 2025 Licensing Round (open blocks) (`COG-LR2025`) | announced | [secondary](https://worldoil.com/news/2025/4/29/congo-s-hydrocarbons-minister-to-advance-licensing-round-gas-agenda-at-aew-2025/) |
| 30 | not on file |  | Dominican Republic | Segunda Ronda Petrolera (`DOM-R2`) | announced | [secondary](https://diariolibre.com/economia/energia/2026/02/11/nueva-ronda-petrolera-sera-en-noviembre/3432598) |
| 31 | not on file |  | Ecuador | Ronda de Optimización y Exploración (`ECU-ROE2026`) | announced | [secondary](https://primicias.ec/economia/gobierno-ronda-petrolera-diciembre-inversion-blum-133885/) |
| 32 | not on file |  | Iran | NIOC exploration block offering (23 blocks) (`IRN-EXPL2025`) | announced | [secondary](https://www.offshore-mag.com/regional-reports/middle-east/news/55284703/national-iranian-oil-company-nioc-iran-opening-caspian-sea-blocks-for-exploration) |
| 33 | not on file |  | Kenya | Competitive licensing round for 10 blocks (Anza and Lamu basins) (`KEN-LR2025`) | announced | [secondary](https://www.businessdailyafrica.com/bd/corporate/industry/energy-ministry-restarts-delayed-licensing-of-10-oil-blocks-5391814) |
| 34 | not on file |  | Lebanon | Fourth Offshore Licensing Round (in preparation) (`LBN-LR4`) | announced | [secondary](https://www.thenationalnews.com/business/2026/01/10/lebanon-signs-offshore-gas-deal-with-totalenergies-eni-and-qatarenergy) |
| 35 | not on file |  | Libya | NOC 2027 bid round for discovered undeveloped/marginal fields (`LBY-BR2027`) | announced | [secondary](https://www.worldoil.com/news/2026/11/25/libya-s-noc-plans-2027-bid-round-for-undeveloped-fields-exploration-round-in-2028/) |
| 36 | not on file |  | Montenegro | Planned public call for offshore hydrocarbon exploration and production contracts (`MNE-OFFSHORE2026`) | announced | [official](https://www.gov.me/en/article/press-release-from-the-100th-cabinet-session) |
| 37 | not on file |  | Mauritania | Offshore licensing round (15 blocks, auction) (`MRT-LR2026`) | announced | [secondary](https://aecweek.com/news/west-african-exploration-licensing-rounds-frontier-projects-drive-investment-momentum) |
| 38 | not on file |  | Norway | 26th Licensing Round (numbered frontier round) (`NOR-26R`) | announced | [official](https://www.sodir.no/en/facts/production-licences/licensing-rounds/26th-round/) |
| 39 | not on file |  | Senegal | Acreage offering after 2026 block reorganization (113 blocks) (`SEN-AR2026`) | announced | [secondary](https://www.worldoil.com/news/2026/10/15/senegal-opens-104-blocks-seeks-yakaar-teranga-partners-after-kosmos-exit/) |
| 40 | not on file |  | Sierra Leone | Sixth Offshore Licensing Round (`SLE-LR6`) | announced | [secondary](https://worldoil.com/news/2026/3/25/sierra-leone-promotes-offshore-licensing-upstream-potential-at-paris-energy-forum/) |
| 41 | not on file |  | South Sudan | Planned licensing round (5 greenfield blocks) (`SSD-LR2026`) | announced | [secondary](https://oilprice.com/Latest-Energy-News/World-News/South-Sudan-Readies-Licensing-Round-to-Boost-Oil-Production.html) |
| 42 | not on file |  | Timor-Leste | ANP 2026 Licensing Round (announced) (`TLS-ANP2026`) | announced | [secondary](https://www.newsfilecorp.com/release/273998/ANP-TimorLeste-Concludes-a-HighImpact-ADIPEC-2025-Strengthening-Global-Partnerships-and-Investor-Interest-Ahead-of-Major-2026-Licensing-Round) |
| 43 | not on file |  | Tanzania | Fifth Licensing Round (mainland) (`TZA-LR5`) | announced | [official](https://www.pura.go.tz/news/ndejembi-calls-for-strategies-to-accelerate-oil-gas-exploration) |
| 44 | not on file |  | Uganda | Third Petroleum Licensing Round (`UGA-LR3`) | announced | [secondary](https://www.ugandaonline.net/news/2026-04-29--uganda-plans-third-oil-exploration-licensing-round-for-2026-27--f828d86a06a2/) |
<!-- deadlines:end -->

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
- Visits to the hosted map can be counted with [GoatCounter](https://www.goatcounter.com/) (no cookies, no personal data): put the site code in `src/bidrounds/data/site.json` (`{"goatcounter": "<code>"}`). It is off while the code is empty, and copies opened from a file never count.

![web map: world](docs/figures/webmap_world.png)

![web map: blocks](docs/figures/webmap_blocks.png)

![web map: Norway APA blocks](docs/figures/webmap_blocks_norway.png)

### Where the block outlines come from

Blocks are read from each regulator's own GIS service, configured in [`src/bidrounds/data/block_feeds.json`](src/bidrounds/data/block_feeds.json), and stored per round in `src/bidrounds/data/blocks/`. Some examples (all 28 rounds with outlines are listed in [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md)):

| Round | Source layer | Blocks on file |
|---|---|---|
| US Gulf BBG1, BBG2, BBG3 | BOEM lease-sale bid layers (blocks that received bids) | 181, 25, 59 (match the sale results in the dataset) |
| Norway APA 2025, APA 2026 | Sodir FactMaps layer 620, "Announced blocks hst" | 1,144 and 1,204 (blocks open for application at each round's lock date) |
| Australia 2025 Otway release | NOPTA Acreage Release Areas 2025 | 5 (their areas add up to 24,676 km², matching NOPTA's published areas) |

`bidrounds blocks fetch <folder>` downloads them again. The `Update block outlines (pull request)` GitHub workflow does the same every week on GitHub's servers and opens a pull request with the new files. It is merged automatically when the tests pass and no layer is emptied or shrinks by more than 20 %; otherwise it waits for review. Each block records where its outline comes from in `geometry_source`:

| `geometry_source` | Meaning | How it looks on the web map |
|---|---|---|
| `official_gis` | The regulator's own GIS layer or file | solid dark outline |
| `pdf_coordinates` | Generated by this app from the corner coordinates printed in an official PDF (gazette, tender notice). Exact to the published coordinates, straight edges between them; the PDF link and page are in the attributes | dashed magenta outline, and the popup says it was generated by the app |
| `map_digitised` | Approximate: traced by this app from an official map image when no coordinates are published. Georeferenced with at least 4 control points; each block carries `error_km`, the estimated position error, and is rejected if that exceeds 5 km or the area differs from a published value by more than 10% | dotted orange outline; the popup says it is approximate and gives the error |

Rounds configured to be rebuilt from official documents (each one arrives through the same pull request and checks):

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

The regulators' sites are fetched by the GitHub workflow, so the outlines appear after its next run. Australian releases that list graticular block numbers instead of coordinates are converted by `graticular.py`: blocks are 5-minute cells numbered row by row from the north-west corner of each 1:1,000,000 map sheet, starting at 1 in the Northern Territory and at 5001 in Western Australia (checked against WA's official release-area outlines).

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

## App and GIS: ArcGIS Pro, ArcGIS Enterprise / Server, QGIS, MapServer, GeoLibre

```bash
pip install ".[server,gis]"
bidrounds gis-kit kit                # one GeoPackage + GeoParquet + MapServer mapfile + ArcGIS/QGIS scripts
bidrounds app --kit-dir kit          # http://127.0.0.1:8080: map, dashboard, set-up page, OGC API at /ogc
docker compose up --build            # the same app on :8080 plus MapServer (WMS/WFS) on :8081
```

The app puts the map, the dashboard and an **OGC API - Features** service of every layer (rounds,
blocks, countries, and each official licences / wells / pipelines / facilities / fields layer) behind
one address, with a `/setup` page that gives the exact steps for your server's URL. The **GIS kit**
is the same data as files: a GeoPackage that opens styled in QGIS, a QGIS project, a MapServer
mapfile, scripts that load it into an ArcGIS Pro geodatabase and map and publish it to ArcGIS
Enterprise or a stand-alone ArcGIS Server, and GeoParquet for GeoLibre. The latest kit is attached
to the release **gis-kit**, rebuilt and checked with MapServer and QGIS by
`.github/workflows/gis-integrations.yml`.

- **ArcGIS Pro:** *New OGC API Server* with `http://<host>:8080/ogc`, or the toolbox `integrations/arcgis_pro/LicensingRounds.pyt` > *Load GIS Kit*.
- **ArcGIS Enterprise / Server:** Map Viewer > add an *OGC API - Features* layer from the URL, or publish with the kit's `arcgis_publish.py`.
- **QGIS:** drag the GeoPackage in (styles included), open the project, use the plugin in `integrations/qgis/`, or add the OGC API URL.
- **MapServer:** the kit's `licensing_tracker.map`, or the `mapserver` service of `compose.yaml`.
- **GeoLibre:** the kit's GeoParquet files, or the plugin in `integrations/geolibre/` with the OGC API URL.

The original service (`bidrounds serve`, rounds and blocks at the root URL) still works. Each round is
a point in its target area or at an approximate country centre (`point_type` says which); block
outlines are the `licensing_blocks` layer. Full instructions: [`integrations/README.md`](integrations/README.md).

## Contributing a round

New rounds and corrections are welcome. Every change needs an `https` source URL, `source_type` (prefer official regulator pages), and `last_verified`. `bidrounds validate` must pass. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Responsible use

This is an overview, not bidding advice. Always confirm dates, terms and eligibility with the regulator's official documents before acting. Data marked `secondary` comes from reputable trade press and should be re-checked against the regulator when an official page becomes available. Cross-country comparisons are rough: fiscal terms, block sizes and data access differ. Area-wide lease sales (like the US Gulf) are excluded from award rates because they offer the whole open area.

## Technical notes

The data rules, how round status is computed from dates, four things to watch when screening acreage, and how block outlines are parsed, checked and labelled. See [TECHNICAL_NOTES.md](TECHNICAL_NOTES.md).

## Citation and license

See [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" button uses it). Every release is archived on Zenodo: cite [doi:10.5281/zenodo.25098329](https://doi.org/10.5281/zenodo.25098329) for the project (always resolves to the latest version), or the version DOI shown on the Zenodo page for a specific release (v0.2.0: [10.5281/zenodo.25098330](https://doi.org/10.5281/zenodo.25098330)). A short software paper is drafted in [`paper/`](paper/).

Code under MIT; the dataset compiles facts from public sources, each attributed by URL. Layers keep their sources' licences: OGIM and Global Energy Monitor data are CC BY 4.0, OpenStreetMap data are ODbL 1.0, and official layers follow each regulator's open-data terms (listed in [docs/LAYERS.md](docs/LAYERS.md)).

---
Maintained by Michele Vittorio.
