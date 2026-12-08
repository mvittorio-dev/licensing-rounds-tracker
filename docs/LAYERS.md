# Awarded licences, wells and pipelines

The web map can show, as switchable layers, the licences and leases already awarded, wells with their status, existing and planned pipelines, facilities and fields. Every feature keeps **all the attributes of the source table** and has a link to its official record: the regulator's own page for the feature when the source gives one (Norway, Netherlands, UK licences, Australian titles and pipelines), otherwise a link that asks the official service for that one feature.

**Coverage is limited to countries whose regulator publishes these layers as open data.** Countries not listed below have no layer here; that does not mean they have no licences, wells or pipelines. Planned pipelines are included only where the official source records them (for example BOEM status *PROP*, Sodir phase *INSTALLATION*); there is no worldwide official register of planned pipelines.

The *status group* is a colour key derived by keyword rules (`STATUS_GROUPS` in `src/bidrounds/layers.py`) from the source's own status, which is always shown and is authoritative. Codes are decoded only where the regulator documents them (BOEM pipeline status codes, see `status_map_source` in `layer_feeds.json`).

Countries with at least one layer on file: none yet. The layers are refreshed weekly by `.github/workflows/update-layers.yml`, which opens a pull request for review.

| Country | Layer | Kind | Features | Source (official service) | Retrieved |
|---|---|---|---|---|---|
| AUS | Western Australia petroleum titles (state) (`AUS-WA-titles`) | licences | not fetched yet | [Western Australia DMIRS via SLIP public services](https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Industry_and_Mining/MapServer/9) |  |
| AUS | Australia offshore petroleum titles (NOPTA) (`AUS-titles`) | licences | not fetched yet | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Titles_and_Permits/MapServer/0) |  |
| AUS | Western Australia onshore petroleum wells (state) (`AUS-WA-wells`) | wells | not fetched yet | [Western Australia DMIRS via SLIP public services](https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Industry_and_Mining/MapServer/13) |  |
| AUS | Australia offshore petroleum wells (NOPTA) (`AUS-wells`) | wells | not fetched yet | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Wells/MapServer/0) |  |
| AUS | Australia offshore petroleum pipelines (NOPTA) (`AUS-pipelines`) | pipelines | not fetched yet | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Petroleum_Pipelines/MapServer/0) |  |
| BRA | Brazil exploration blocks under contract (ANP) (`BRA-licences`) | licences | not fetched yet | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) |  |
| BRA | Brazil wells (ANP) (`BRA-wells`) | wells | not fetched yet | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) |  |
| BRA | Brazil gas transport pipelines (ANP) (`BRA-pipelines`) | pipelines | not fetched yet | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) |  |
| BRA | Brazil production fields under contract (ANP) (`BRA-fields`) | fields | not fetched yet | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) |  |
| EUR | Europe offshore active licences (EMODnet; other than NOR, GBR, NLD, HRV) (`EUR-licences`) | licences | not fetched yet | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) |  |
| EUR | Europe offshore boreholes (EMODnet; other than NOR, GBR, NLD, HRV) (`EUR-wells`) | wells | not fetched yet | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) |  |
| EUR | Europe offshore pipelines (EMODnet; other than NOR, GBR) (`EUR-pipelines`) | pipelines | not fetched yet | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) |  |
| EUR | Europe offshore installations (EMODnet; other than NOR, GBR, NLD) (`EUR-platforms`) | facilities | not fetched yet | [EMODnet Human Activities (EU marine data service; compiled from national authorities)](https://ows.emodnet-humanactivities.eu/wfs) |  |
| GBR | UK offshore petroleum licences (`GBR-licences-offshore`) | licences | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS%20offshore%20petroleum%20licences%20WGS84/FeatureServer/0) |  |
| GBR | UK (England) onshore petroleum licences (`GBR-licences-onshore`) | licences | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/England%20onshore%20petroleum%20licences%20WGS84/FeatureServer/0) |  |
| GBR | UK offshore wellbores (top holes) (`GBR-wells-offshore`) | wells | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS_offshore_wellbore_top_holes_(WGS84)/FeatureServer/0) |  |
| GBR | UK onshore wellbores (top holes) (`GBR-wells-onshore`) | wells | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS%20onshore%20petroleum%20wells%20top%20holes%20WGS84/FeatureServer/0) |  |
| GBR | UK offshore pipelines (NSTA infrastructure) (`GBR-pipelines`) | pipelines | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS_offshore_infrastructure_pipeline_linear_(WGS84)/FeatureServer/1) |  |
| GBR | UK offshore pipelines removed (NSTA) (`GBR-pipelines-removed`) | pipelines | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS_offshore_infrastructure_pipeline_linear_removed_(WGS84)/FeatureServer/1) |  |
| GBR | UK offshore surface installations (NSTA) (`GBR-facilities`) | facilities | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/UKCS%20offshore%20infrastructure%20surface%20points%20WGS84/FeatureServer/1) |  |
| GBR | UK offshore hydrocarbon fields (`GBR-fields`) | fields | not fetched yet | [North Sea Transition Authority (NSTA) open data, ArcGIS Online](https://services-eu1.arcgis.com/OZMfUznmLTnWccBc/arcgis/rest/services/Offshore_hydrocarbon_fields_(WGS84)/FeatureServer/0) |  |
| HRV | Croatia hydrocarbon exploitation fields (granted production licence areas; AZU) (`HRV-licences-exploitation`) | licences | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/EPU/MapServer/0) |  |
| HRV | Croatia hydrocarbon exploration licence areas (granted; AZU) (`HRV-licences-exploration`) | licences | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/IPU/MapServer/0) |  |
| HRV | Croatia exploration areas and exploitation fields in preparation (AZU) (`HRV-licences-in-preparation`) | licences | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/7) |  |
| HRV | Croatia open hydrocarbon exploration areas (available; AZU) (`HRV-licences-open`) | licences | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/8) |  |
| HRV | Croatia wells, onshore and offshore (AZU well register) (`HRV-wells`) | wells | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Busotine_Methane/MapServer/1) |  |
| HRV | Croatia exploitation fields in preparation (AZU) (`HRV-fields-in-preparation`) | fields | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/3) |  |
| HRV | Croatia potential exploitation fields (AZU) (`HRV-fields-potential`) | fields | not fetched yet | [Croatian Hydrocarbon Agency (AZU / Agencija za ugljikovodike) official ArcGIS services, gis.azu.hr](https://gis.azu.hr/server/rest/services/Ugljikovodici/MapServer/5) |  |
| NLD | Netherlands licences (NLOG) (`NLD-licences`) | licences | not fetched yet | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) |  |
| NLD | Netherlands boreholes (NLOG) (`NLD-wells`) | wells | not fetched yet | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) |  |
| NLD | Netherlands production platforms (NLOG) (`NLD-facilities`) | facilities | not fetched yet | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) |  |
| NLD | Netherlands fields (NLOG) (`NLD-fields`) | fields | not fetched yet | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) |  |
| NOR | Norway production licences (active) (`NOR-licences`) | licences | not fetched yet | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/616) |  |
| NOR | Norway wellbores (all) (`NOR-wells`) | wells | not fetched yet | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/201) |  |
| NOR | Norway pipelines (`NOR-pipelines`) | pipelines | not fetched yet | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/311) |  |
| NOR | Norway facilities (all) (`NOR-facilities`) | facilities | not fetched yet | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/307) |  |
| NOR | Norway fields (`NOR-fields`) | fields | not fetched yet | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/502) |  |
| USA | US federal offshore oil and gas leases (Alaska) (`USA-AK-leases`) | licences | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/AK_Layers/MapServer/6) |  |
| USA | US federal offshore oil and gas leases (Gulf) (`USA-GOA-leases`) | licences | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/7) |  |
| USA | US federal offshore oil and gas leases (Pacific) (`USA-POC-leases`) | licences | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/7) |  |
| USA | US federal offshore wells (Alaska) (`USA-AK-wells`) | wells | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/AK_Layers/MapServer/1) |  |
| USA | US federal offshore wells (Gulf) (`USA-GOA-wells`) | wells | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/1) |  |
| USA | US federal offshore wells (Pacific) (`USA-POC-wells`) | wells | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/1) |  |
| USA | US federal offshore pipelines (Gulf) (`USA-GOA-pipelines`) | pipelines | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/2) |  |
| USA | US federal offshore pipelines (Pacific) (`USA-POC-pipelines`) | pipelines | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/2) |  |
| USA | US federal offshore platforms (Gulf) (`USA-GOA-platforms`) | facilities | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/0) |  |
| USA | US federal offshore platforms (Pacific) (`USA-POC-platforms`) | facilities | not fetched yet | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/0) |  |

## Mediterranean and Adriatic: completeness by country

Checked on 8 Dec 2026. Counts are features on file per country in all layers together. A zero means the layer is missing here, not that the country has none. For anything not covered, use the regulator's own maps and registers listed in [APPLYING.md](APPLYING.md) before relying on the map.

| Country | Licences | Wells | Pipelines | Facilities | Fields | What is covered and what is missing |
|---|---|---|---|---|---|---|
| HRV | 0 | 0 | 0 | 0 | 0 | Official national layers from the Croatian Hydrocarbon Agency (AZU), onshore and offshore: granted exploration areas, exploitation fields, open exploration areas, areas and fields in preparation, potential fields and the national well register (wells marked *Brisana*, deleted from the register, are left out). Offshore pipelines and platforms from EMODnet. Onshore pipelines: not covered. |
| ITA | 0 | 0 | 0 | 0 | 0 | Offshore only, from EMODnet. No official national GIS service was found (the Ministry's UNMIG publishes maps and lists as PDF and web pages), so onshore permits, concessions and wells are not covered and no pipelines are on file. |
| MLT | 0 | 0 | 0 | 0 | 0 | Offshore, from EMODnet. |
| GRC | 0 | 0 | 0 | 0 | 0 | EMODnet has wells only. Greece's active offshore leases (Ionian Sea, south and west of Crete, Peloponnese) are **not** on the map: HEREMA publishes them as maps, not as an open GIS service. |
| CYP | 0 | 0 | 0 | 0 | 0 | Offshore licences and wells from EMODnet. |
| ESP | 0 | 0 | 0 | 0 | 0 | From EMODnet (offshore, Mediterranean and Atlantic together). The national hydrocarbon permits and wells service of the Ministry (MITECO) was not found as an open GIS service. |
| FRA | 0 | 0 | 0 | 0 | 0 | From EMODnet (offshore, Mediterranean and Atlantic together). |
| MNE | 0 | 0 | 0 | 0 | 0 | EMODnet has a few wells only; no licence layer. |
| SVN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| ALB | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| BIH | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| TUR | 0 | 0 | 0 | 0 | 0 | Not covered: licences are published in the Official Gazette, not as an open GIS layer. |
| EGY | 0 | 0 | 0 | 0 | 0 | Not covered: block maps are on the Egypt Upstream Gateway, which needs registration. |
| ISR | 0 | 0 | 0 | 0 | 0 | Not covered here: no open layer configured. |
| LBN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| LBY | 0 | 0 | 0 | 0 | 0 | EMODnet has one installation only. |
| TUN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| DZA | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| MAR | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| SYR | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
