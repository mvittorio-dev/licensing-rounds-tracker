# Awarded licences, wells and pipelines

The web map can show, as switchable layers, the licences and leases already awarded, wells with their status, existing and planned pipelines, facilities and fields. Every feature keeps **all the attributes of the source table** and has a link to its official record: the regulator's own page for the feature when the source gives one (Norway, Netherlands, UK licences, Australian titles and pipelines), otherwise a link that asks the official service for that one feature.

**Coverage is limited to countries whose regulator publishes these layers as open data.** Countries not listed below have no layer here; that does not mean they have no licences, wells or pipelines. Planned pipelines are included only where the official source records them (for example BOEM status *PROP*, Sodir phase *INSTALLATION*); there is no worldwide official register of planned pipelines.

The *status group* is a colour key derived by keyword rules (`STATUS_GROUPS` in `src/bidrounds/layers.py`) from the source's own status, which is always shown and is authoritative. Codes are decoded only where the regulator documents them (BOEM pipeline status codes, see `status_map_source` in `layer_feeds.json`).

Countries with at least one layer on file: AUS, BRA, EUR, GBR, HRV, NLD, NOR, USA. The layers are refreshed weekly by `.github/workflows/update-layers.yml`, which opens a pull request for review.

| Country | Layer | Kind | Features | Source (official service) | Retrieved |
|---|---|---|---|---|---|
| AUS | Western Australia petroleum titles (state) (`AUS-WA-titles`) | licences | 90 | [Western Australia DMIRS via SLIP public services](https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Industry_and_Mining/MapServer/9) | 2026-12-08 |
| AUS | Australia offshore petroleum titles (NOPTA) (`AUS-titles`) | licences | 244 | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Titles_and_Permits/MapServer/0) | 2026-12-08 |
| AUS | Western Australia onshore petroleum wells (state) (`AUS-WA-wells`) | wells | 4,375 | [Western Australia DMIRS via SLIP public services](https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Industry_and_Mining/MapServer/13) | 2026-12-08 |
| AUS | Australia offshore petroleum wells (NOPTA) (`AUS-wells`) | wells | 8,038 | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Wells/MapServer/0) | 2026-12-08 |
| AUS | Australia offshore petroleum pipelines (NOPTA) (`AUS-pipelines`) | pipelines | 1,552 | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Petroleum_Pipelines/MapServer/0) | 2026-12-08 |
| BRA | Brazil exploration blocks under contract (ANP) (`BRA-licences`) | licences | 408 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-08 |
| BRA | Brazil wells (ANP) (`BRA-wells`) | wells | 31,348 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-08 |
| BRA | Brazil gas transport pipelines (ANP) (`BRA-pipelines`) | pipelines | 108 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-08 |
| BRA | Brazil production fields under contract (ANP) (`BRA-fields`) | fields | 427 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-08 |
| EUR | Europe offshore active licences (EMODnet; other than NOR, GBR, NLD, HRV) (`EUR-licences`) | licences | 180 | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) | 2026-12-08 |
| EUR | Europe offshore boreholes (EMODnet; other than NOR, GBR, NLD, HRV) (`EUR-wells`) | wells | 3,695 | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) | 2026-12-08 |
| EUR | Europe offshore pipelines (EMODnet; other than NOR, GBR) (`EUR-pipelines`) | pipelines | 562 | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) | 2026-12-08 |
| EUR | Europe offshore installations (EMODnet; other than NOR, GBR, NLD) (`EUR-platforms`) | facilities | 252 | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) | 2026-12-08 |
| GBR | UK offshore petroleum licences (`GBR-licences-offshore`) | licences | 341 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS%20offshore%20petroleum%20licences%20WGS84/FeatureServer/0) | 2026-12-08 |
| GBR | UK (England) onshore petroleum licences (`GBR-licences-onshore`) | licences | 75 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/England%20onshore%20petroleum%20licences%20WGS84/FeatureServer/0) | 2026-12-08 |
| GBR | UK offshore wellbores (top holes) (`GBR-wells-offshore`) | wells | 13,395 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS_offshore_wellbore_top_holes_(WGS84)/FeatureServer/0) | 2026-12-08 |
| GBR | UK onshore wellbores (top holes) (`GBR-wells-onshore`) | wells | 2,135 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS%20onshore%20petroleum%20wells%20top%20holes%20WGS84/FeatureServer/0) | 2026-12-08 |
| GBR | UK offshore pipelines (NSTA infrastructure) (`GBR-pipelines`) | pipelines | 9,025 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS_offshore_infrastructure_pipeline_linear_(WGS84)/FeatureServer/1) | 2026-12-08 |
| GBR | UK offshore pipelines removed (NSTA) (`GBR-pipelines-removed`) | pipelines | 26 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS_offshore_infrastructure_pipeline_linear_removed_(WGS84)/FeatureServer/1) | 2026-12-08 |
| GBR | UK offshore surface installations (NSTA) (`GBR-facilities`) | facilities | 309 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS%20offshore%20infrastructure%20surface%20points%20WGS84/FeatureServer/1) | 2026-12-08 |
| GBR | UK offshore hydrocarbon fields (`GBR-fields`) | fields | 471 | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/Offshore_hydrocarbon_fields_(WGS84)/FeatureServer/0) | 2026-12-08 |
| HRV | Croatia hydrocarbon exploitation fields (granted production licence areas; AZU) (`HRV-licences-exploitation`) | licences | 62 | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/EPU/MapServer/0) | 2026-12-08 |
| HRV | Croatia hydrocarbon exploration licence areas (granted; AZU) (`HRV-licences-exploration`) | licences | 9 | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/IPU/MapServer/0) | 2026-12-08 |
| HRV | Croatia exploration areas and exploitation fields in preparation (AZU) (`HRV-licences-in-preparation`) | licences | 3 | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/7) | 2026-12-08 |
| HRV | Croatia open hydrocarbon exploration areas (available; AZU) (`HRV-licences-open`) | licences | 43 | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/8) | 2026-12-08 |
| HRV | Croatia wells, onshore and offshore (AZU well register) (`HRV-wells`) | wells | 3,580 (+13 listed without a location) | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Busotine_Methane/MapServer/1) | 2026-12-08 |
| HRV | Croatia exploitation fields in preparation (AZU) (`HRV-fields-in-preparation`) | fields | 2 | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/3) | 2026-12-08 |
| HRV | Croatia potential exploitation fields (AZU) (`HRV-fields-potential`) | fields | 5 | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/5) | 2026-12-08 |
| NLD | Netherlands licences (NLOG) (`NLD-licences`) | licences | 435 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NLD | Netherlands boreholes (NLOG) (`NLD-wells`) | wells | 6,740 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NLD | Netherlands production platforms (NLOG) (`NLD-facilities`) | facilities | 655 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NLD | Netherlands fields (NLOG) (`NLD-fields`) | fields | 567 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NOR | Norway production licences (active) (`NOR-licences`) | licences | 534 | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/616) | 2026-12-08 |
| NOR | Norway wellbores (all) (`NOR-wells`) | wells | 9,830 (+64 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/201) | 2026-12-08 |
| NOR | Norway pipelines (`NOR-pipelines`) | pipelines | 77 (+6 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/311) | 2026-12-08 |
| NOR | Norway facilities (all) (`NOR-facilities`) | facilities | 886 (+343 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/307) | 2026-12-08 |
| NOR | Norway fields (`NOR-fields`) | fields | 141 (+1 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/502) | 2026-12-08 |
| USA | US federal offshore oil and gas leases (Alaska) (`USA-AK-leases`) | licences | 6 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/AK_Layers/MapServer/6) | 2026-12-08 |
| USA | US federal offshore oil and gas leases (Gulf) (`USA-GOA-leases`) | licences | 1,803 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/7) | 2026-12-08 |
| USA | US federal offshore oil and gas leases (Pacific) (`USA-POC-leases`) | licences | 34 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/7) | 2026-12-08 |
| USA | US federal offshore wells (Alaska) (`USA-AK-wells`) | wells | 162 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/AK_Layers/MapServer/1) | 2026-12-08 |
| USA | US federal offshore wells (Gulf) (`USA-GOA-wells`) | wells | 54,600 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/1) | 2026-12-08 |
| USA | US federal offshore wells (Pacific) (`USA-POC-wells`) | wells | 1,689 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/1) | 2026-12-08 |
| USA | US federal offshore pipelines (Gulf) (`USA-GOA-pipelines`) | pipelines | 17,108 (+243 listed without a location) | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/2) | 2026-12-08 |
| USA | US federal offshore pipelines (Pacific) (`USA-POC-pipelines`) | pipelines | 55 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/2) | 2026-12-08 |
| USA | US federal offshore platforms (Gulf) (`USA-GOA-platforms`) | facilities | 1,278 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/0) | 2026-12-08 |
| USA | US federal offshore platforms (Pacific) (`USA-POC-platforms`) | facilities | 23 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/0) | 2026-12-08 |

## Mediterranean and Adriatic: completeness by country

Checked on 8 Dec 2026. Counts are features on file per country in all layers together. A zero means the layer is missing here, not that the country has none. For anything not covered, use the regulator's own maps and registers listed in [APPLYING.md](APPLYING.md) before relying on the map.

| Country | Licences | Wells | Pipelines | Facilities | Fields | What is covered and what is missing |
|---|---|---|---|---|---|---|
| HRV | 117 | 3,580 | 16 | 19 | 7 | Official national layers from the Croatian Hydrocarbon Agency (AZU), onshore and offshore: granted exploration areas, exploitation fields, open exploration areas, areas and fields in preparation, potential fields and the national well register (wells marked *Brisana*, deleted from the register, are left out). Offshore pipelines and platforms from EMODnet. Onshore pipelines: not covered. |
| ITA | 68 | 2,011 | 0 | 140 | 0 | Offshore only, from EMODnet. No official national GIS service was found (the Ministry's UNMIG publishes maps and lists as PDF and web pages), so onshore permits, concessions and wells are not covered and no pipelines are on file. |
| MLT | 20 | 11 | 0 | 0 | 0 | Offshore, from EMODnet. |
| GRC | 0 | 18 | 0 | 0 | 0 | EMODnet has wells only. Greece's active offshore leases (Ionian Sea, south and west of Crete, Peloponnese) are **not** on the map: HEREMA publishes them as maps, not as an open GIS service. |
| CYP | 10 | 15 | 0 | 0 | 0 | Offshore licences and wells from EMODnet. |
| ESP | 11 | 283 | 2 | 5 | 0 | From EMODnet (offshore, Mediterranean and Atlantic together). The national hydrocarbon permits and wells service of the Ministry (MITECO) was not found as an open GIS service. |
| FRA | 5 | 53 | 0 | 0 | 0 | From EMODnet (offshore, Mediterranean and Atlantic together). |
| MNE | 0 | 4 | 0 | 0 | 0 | EMODnet has a few wells only; no licence layer. |
| SVN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| ALB | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| BIH | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| TUR | 0 | 0 | 0 | 0 | 0 | Not covered: licences are published in the Official Gazette, not as an open GIS layer. |
| EGY | 0 | 0 | 0 | 0 | 0 | Not covered: block maps are on the Egypt Upstream Gateway, which needs registration. |
| ISR | 0 | 0 | 0 | 0 | 0 | Not covered here: no open layer configured. |
| LBN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| LBY | 0 | 0 | 0 | 1 | 0 | EMODnet has one installation only. |
| TUN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| DZA | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| MAR | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| SYR | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |

## Boundary consistency between countries

Every outline is drawn exactly as its source publishes it (no simplification). Licence areas of two countries, from different authorities, should not overlap; where they do, the sources locate the shared boundary differently (for example from different charts or datums, as with the 1968 Italy-Yugoslavia continental shelf line, whose coordinates Italy and Croatia restated in WGS 84 in 2005). The tracker does not move either outline: check the boundary treaty or ask the regulators. Overlaps of 0.05 km2 or more:

| Country | Licence | Layer | Country | Licence | Layer | Overlap km2 |
|---|---|---|---|---|---|---|
| ITA | A.C 16.AG | EUR-licences | HRV | Izabela | HRV-licences-exploitation | 6.75 |
| DEU | NE3-0005-01 | EUR-licences | NLD | M03b & N01a | NLD-licences | 1.71 |
| DEU | NE3-0005-01 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 1.3 |
| DNK | Gert | EUR-licences | NOR | 1171 | NOR-licences | 0.45 |
| DEU | NB3-0001-00 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 0.41 |
| DEU | NB3-0001-00 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 0.37 |
| DEU | NE3-0005-01 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 0.27 |
| DNK | Hejre | EUR-licences | NOR | 1171 | NOR-licences | 0.25 |
| GBR | P2631 | GBR-licences-offshore | NOR | 1147 | NOR-licences | 0.07 |
| DNK | Lulita | EUR-licences | NOR | 147 | NOR-licences | 0.05 |
| GBR | P455 | GBR-licences-offshore | NLD | J03b & J06a | NLD-licences | 0.05 |
