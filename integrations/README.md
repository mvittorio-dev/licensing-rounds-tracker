# Use the data in your GIS: ArcGIS Pro, ArcGIS Enterprise / Server, QGIS, MapServer, GeoLibre

Everything the tracker holds can reach your GIS in three ways. All data are WGS 84 (EPSG:4326).

| What | Content |
|---|---|
| Licensing rounds | rounds (points), blocks offered or bid (polygons), how each country awards acreage and how to apply (polygons) |
| Context layers from official open data | awarded licences and leases, wells by status, existing and planned pipelines, facilities and platforms, oil and gas fields |

## 1. The quickest start: the app

```bash
pip install ".[server,gis]"
bidrounds gis-kit kit                      # build the GIS kit (see 2) from the layers/ folder
bidrounds app --kit-dir kit                # http://127.0.0.1:8080
```

or, with Docker, the app and a MapServer together:

```bash
docker compose up --build                  # app http://localhost:8080, MapServer http://localhost:8081
```

| Page | What it is |
|---|---|
| `/` | summary and next deadlines |
| `/map` | interactive map: rounds, blocks, countries, licences, wells, pipelines, facilities, fields |
| `/dashboard` | rounds table, most urgent first, and which layers each country has |
| `/setup` | these instructions with your server's own URLs, and the kit downloads |
| `/ogc` | OGC API - Features service: every layer is a collection (read-only, paged, `bbox` filter) |

The app has no access control: run it behind your organisation's reverse proxy and sign-in if it
must not be public. CORS is open for GET so browser GIS (GeoLibre, ArcGIS Map Viewer) can read it.

## 2. The GIS kit (files)

`bidrounds gis-kit kit` writes one folder; a ready-made zip with the latest data is attached to the
release [**gis-kit**](https://github.com/mvittorio-dev/licensing-rounds-tracker/releases/tag/gis-kit) of this repository (built by `.github/workflows/gis-integrations.yml`, which
also checks it with real MapServer and QGIS).

| File | For |
|---|---|
| `licensing_tracker.gpkg` | every table in one GeoPackage, with QGIS styles stored inside |
| `licensing_tracker.qgz` | QGIS project with all layers grouped and styled (in the release zip) |
| `licensing_tracker.map` | MapServer 8 mapfile: WMS and WFS of every table |
| `arcgis_pro_setup.py` | ArcGIS Pro: file geodatabase + styled map "Licensing tracker" |
| `arcgis_publish.py` | ArcGIS Enterprise (federated server) or stand-alone ArcGIS Server publishing |
| `qgis_open.py` | QGIS: add all tables, grouped and styled |
| `parquet/*.parquet` | GeoParquet copies (GeoLibre, DuckDB and other cloud-native tools) |
| `kit.json`, `README.md` | contents, counts, sources, colours; instructions |

Tables: `rounds`, `blocks`, `countries`; one table per kind (`licences`, `wells`, `pipelines`,
`facilities`, `fields`, split by geometry when needed) with the same columns for every country:
name, status as published, status group, operator, country, source, `feature_url` (official
record) and `source_table`; and one `src_<layer>` table per official source with every original
column. `bidrounds gis-kit kit --no-source-tables` leaves the `src_` tables out (about half the size).

## 3. Product by product

### ArcGIS Pro
* **Live**: Insert > Connections > Server > **New OGC API Server**, URL `http://<host>:8080/ogc`. The
  collections appear under *Servers* in the Catalog pane; drag one onto the map. Read-only.
* **Files**: add `licensing_tracker.gpkg` in the Catalog pane, or use the toolbox
  `arcgis_pro/LicensingRounds.pyt` (Catalog > Toolboxes > Add Toolbox) > **Load GIS Kit**, which copies
  every table into a file geodatabase and adds a styled map. Same as running `arcgis_pro_setup.py`.

### ArcGIS Enterprise and ArcGIS Server
* **Live, nothing to publish**: Map Viewer > Add layer from URL > *OGC API - Features*, URL
  `https://<host>/ogc` (the portal must reach the app; CORS is open).
* **Published service**: after loading the kit in ArcGIS Pro, run from the ArcGIS Pro command prompt
  `propy arcgis_publish.py --aprx <project> --target federated --server https://<host>/server`
  (portal with federated server: map image layer) or `--target standalone --ags <file.ags>`
  (stand-alone ArcGIS Server: map service, ArcGIS Pro 3.2+). Enable WMS/WFS/OGC Features in the server
  settings if needed.

### QGIS (3.22+)
* **Files**: drag `licensing_tracker.gpkg` into QGIS: each table loads with its colours and a map tip
  linking to the official record. Or open `licensing_tracker.qgz` from the release zip.
* **Plug-in** `qgis/licensing_rounds/` (copy into your profile's `python/plugins/`, enable in Plugins >
  Manage): *Open GIS kit...* (all layers, grouped and styled), *Connect to service...* (choose all layers
  or one kind from the OGC API), *Build layers locally*.
* **Live without the plug-in**: Layer > Add Layer > **Add WFS / OGC API - Features Layer** > New, URL
  `http://<host>:8080/ogc`.

### MapServer (8.x)
* Keep `licensing_tracker.map` next to `licensing_tracker.gpkg`. Every table is a WMS layer and a WFS
  feature type, coloured like the web map. Test: `map2img -m licensing_tracker.map -l wells -o wells.png`.
* Docker: `docker compose up` runs the `mapserver` service (camptocamp/mapserver) on port 8081 with
  the kit built into the image.

### GeoLibre
* **Files**: open the GeoParquet files from `parquet/`.
* **Live**: plug-in `geolibre/licensing-rounds/` (GeoLibre > Manage Plugins > install from folder, zip
  or the raw `plugin.json` URL) > *Licensing Rounds* > *Load from OGC API service...*, URL
  `http://<host>:8080/ogc`, then "rounds", "all", a kind (`wells`...) or a country code (`HRV`).

## Testing status

MapServer (rendering, WMS, WFS), QGIS (opening every table with its stored style, saving a project)
and the Docker set-up are checked by `.github/workflows/gis-integrations.yml`. The ArcGIS scripts and
toolbox, the QGIS plug-in's dialogs and the GeoLibre plug-in are not run in CI (no ArcGIS licence,
no QGIS window or GeoLibre runtime there): please report problems as issues.
