---
title: 'licensing-rounds-tracker: an open, source-linked tracker and map of oil and gas licensing rounds, licences, wells and pipelines worldwide'
tags:
  - Python
  - oil and gas
  - energy policy
  - open data
  - GIS
authors:
  - name: Michele Vittorio
    orcid: 0000-0002-4980-8452
    affiliation: 1
affiliations:
  - name: Independent researcher
    index: 1
date: 9 December 2026
bibliography: paper.bib
---

# Summary

Governments award the right to explore for and produce oil and gas through licensing rounds,
lease sales and direct negotiation. What is on offer, the bid deadline, who won and where the
existing licences, wells and pipelines lie are published by dozens of regulators, in different
languages, formats and places, and change every week. `licensing-rounds-tracker` gathers this
information into one open dataset, a Python package (`bidrounds`) and a web map. Every round
record links to its source and is marked as official or secondary; every licence, well,
pipeline, facility and field comes from a named open-data service and keeps a link to the
regulator's own record where one exists.

At the time of writing the dataset holds 142 rounds (2025-2027) in 61 countries, a country-level
account of how acreage is awarded in 177 countries, block outlines for 28 rounds, and
context layers from official services in 32 countries (about 355,000 features). Where no official
layer exists, gaps are filled with compiled or community-mapped data that are marked as such on
the map, in every popup and in every export: the Oil and Gas Infrastructure Mapping database
(OGIM) [@omara2023; @ogim31], including flare sites detected by VIIRS Nightfire [@elvidge2016],
the Global Energy Monitor trackers [@gem] and OpenStreetMap [@osm].

# Statement of need

Comparable information is sold by commercial upstream data services; open sources cover parts of
it. Researchers studying resource governance and energy transition policy, journalists, civil
society groups and small exploration companies need to know which rounds are open, what
competition past rounds attracted, and what infrastructure and licences surround a block, and
they need to be able to check each fact against its source. Existing open compilations focus on
infrastructure for emissions work [@omara2023] or on project tracking [@gem]; neither records
licensing rounds, their deadlines and results, nor links each feature back to the regulator.

`licensing-rounds-tracker` addresses this with:

- a validated rounds dataset (`rounds.csv`) with deadlines, awards, competition metrics, source
  type and last-verified date, plus status, urgency and diff tools;
- fetchers for ArcGIS REST, WFS, OGIM, Global Energy Monitor and Overpass sources that
  standardise names, status and operator fields while keeping the source's own values;
- a static web map (Leaflet [@leaflet]) that lists, for the current view, which licences, wells,
  pipelines, facilities and fields are on file and from which sources, with an operator search;
- an OGC API - Features service, GeoPackage and GeoParquet exports, ArcGIS and QGIS set-up
  scripts, an Excel workbook, an iCalendar feed of deadlines and an RSS feed;
- weekly automated updates that merge only when tests pass and no layer is emptied or shrinks
  sharply, with a public data changelog.

The package is built on pandas and GeoPandas [@geopandas].

# Data quality and limitations

Official sources are preferred everywhere; compiled data are used only for a kind of feature
(for example wells) in a country with no official layer of that kind. Status values are mapped
to a small set of colour groups for display, but the source's own status is always shown and
treated as authoritative. Some regulators publish no machine-readable data, block outlines or
results; the dataset records why for each round rather than inferring missing values. Gaps
remaining at the time of writing are listed in `docs/LAYERS.md` and `docs/BLOCK_OUTLINES.md`.

# AI usage disclosure

The code, documentation and this paper were written with the assistance of an AI coding
assistant (Claude, Anthropic). The author directed the work, chose the sources, reviewed the
outputs and checked records against their sources.

# Acknowledgements

The author thanks the regulators and agencies that publish open data, the OGIM team at the
Environmental Defense Fund and MethaneSAT, Global Energy Monitor, and OpenStreetMap contributors.

# References
