# Context layers

Files written by `bidrounds layers fetch layers` (weekly, `.github/workflows/update-layers.yml`):
one gzip-compressed GeoJSON per official layer listed in `src/bidrounds/data/layer_feeds.json`,
plus `INDEX.json` (country, kind, feature count, extent, source, retrieval date).
Every feature keeps all the source attributes. See `docs/LAYERS.md` for coverage and caveats.
