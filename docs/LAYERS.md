# Awarded licences, wells and pipelines

The web map can show, as switchable layers, the licences and leases already awarded, wells with their status, existing and planned pipelines, facilities and fields. Every feature keeps **all the attributes of the source table** and has a link to its official record: the regulator's own page for the feature when the source gives one (Norway, Netherlands, UK licences, Australian titles and pipelines), otherwise a link that asks the official service for that one feature.

**Coverage is limited to countries whose regulator publishes these layers as open data.** Countries not listed below have no layer here; that does not mean they have no licences, wells or pipelines. Planned pipelines are included only where the official source records them (for example BOEM status *PROP*, Sodir phase *INSTALLATION*); there is no worldwide official register of planned pipelines.

The *status group* is a colour key derived by keyword rules (`STATUS_GROUPS` in `src/bidrounds/layers.py`) from the source's own status, which is always shown and is authoritative. Codes are decoded only where the regulator documents them (BOEM pipeline status codes, see `status_map_source` in `layer_feeds.json`).

Countries with at least one official layer on file: AUS, BGR, BRA, CAN, COL, CYP, DEU, DNK, ESP, EST, FIN, FRA, FRO, GBR, GRC, HRV, IRL, ITA, LBY, LVA, MLT, MNE, NLD, NOR, POL, PRT, RUS, SWE, UKR, USA. The official layers are refreshed weekly by `.github/workflows/update-layers.yml`, which opens a pull request for review.

| Country | Layer | Kind | Features | Source (official service) | Retrieved |
|---|---|---|---|---|---|
| AUS | Western Australia petroleum titles (state) (`AUS-WA-titles`) | licences | 90 | [Western Australia DMIRS via SLIP public services](https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Industry_and_Mining/MapServer/9) | 2026-12-09 |
| AUS | Australia offshore petroleum titles (NOPTA) (`AUS-titles`) | licences | 244 | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Titles_and_Permits/MapServer/0) | 2026-12-08 |
| AUS | Western Australia onshore petroleum wells (state) (`AUS-WA-wells`) | wells | 4,375 | [Western Australia DMIRS via SLIP public services](https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Industry_and_Mining/MapServer/13) | 2026-12-09 |
| AUS | Australia offshore petroleum wells (NOPTA) (`AUS-wells`) | wells | 8,038 | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Wells/MapServer/0) | 2026-12-08 |
| AUS | Australia offshore petroleum pipelines (NOPTA) (`AUS-pipelines`) | pipelines | 1,552 | [NOPTA (Australia) ArcGIS REST services](https://gis.spatial.nopta.gov.au/gis/rest/services/Public/Petroleum_Pipelines/MapServer/0) | 2026-12-08 |
| BRA | Brazil exploration blocks under contract (ANP) (`BRA-licences`) | licences | 405 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-08 |
| BRA | Brazil wells (ANP) (`BRA-wells`) | wells | 31,363 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-09 |
| BRA | Brazil gas transport pipelines (ANP) (`BRA-pipelines`) | pipelines | 108 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-08 |
| BRA | Brazil production fields under contract (ANP) (`BRA-fields`) | fields | 427 | [ANP (Brazil) GISHub WFS](https://gishub.anp.gov.br/geoserver/BD_ANP/ows) | 2026-12-09 |
| CAN | British Columbia petroleum and natural gas titles, not cancelled (`CAN-BC-titles`) | licences | 399 | [Province of British Columbia, BC Geographic Warehouse (BC Energy Regulator data), Open Government Licence - British Columbia](https://delivery.maps.gov.bc.ca/arcgis/rest/services/whse/bcgw_pub_whse_mineral_tenure/MapServer/78) | 2026-12-09 |
| CAN | Northwest Territories and Arctic oil and gas rights (GNWT) (`CAN-NWT-rights`) | licences | 226 | [Government of the Northwest Territories, Centre for Geomatics (ArcGIS REST)](https://www.apps.geomatics.gov.nt.ca/arcgis/rest/services/GNWT/Economy_LCC/MapServer/25) | 2026-12-09 |
| CAN | British Columbia wells, surface holes (BC Energy Regulator) (`CAN-BC-wells`) | wells | 10,000. The service's own statistics report exactly 10,000 records (object ids 365,811 to 375,810), a round number that may be a limit of this public view rather than the full register; check BC Energy Regulator data before relying on completeness. | [Province of British Columbia, BC Geographic Warehouse (BC Energy Regulator data), Open Government Licence - British Columbia](https://delivery.maps.gov.bc.ca/arcgis/rest/services/whse/bcgw_pub_whse_mineral_tenure/MapServer/49) | 2026-12-09 |
| CAN | British Columbia pipeline segment permits (BC Energy Regulator) (`CAN-BC-pipelines`) | pipelines | 5,426 | [Province of British Columbia, BC Geographic Warehouse (BC Energy Regulator data), Open Government Licence - British Columbia](https://delivery.maps.gov.bc.ca/arcgis/rest/services/whse/bcgw_pub_whse_mineral_tenure/MapServer/73) | 2026-12-09 |
| CAN | Canada federally regulated pipeline systems (Canada Energy Regulator) (`CAN-CER-pipelines`) | pipelines | 28 | [Canada Energy Regulator (ArcGIS Online open data)](https://services5.arcgis.com/vNzamREXvX2WcX6d/arcgis/rest/services/CER_Pipeline_Systems_WGS84_view/FeatureServer/3) | 2026-12-09 |
| CAN | Saskatchewan licensed pipelines (Ministry of Energy and Resources) (`CAN-SK-pipelines`) | pipelines | 4,490 | [Government of Saskatchewan, GeoHub ArcGIS REST (Economy/Pipelines)](https://gis.saskatchewan.ca/arcgis/rest/services/Economy/Pipelines/MapServer/0) | 2026-12-09 |
| CAN | British Columbia oil and gas facilities (BC Energy Regulator) (`CAN-BC-facilities`) | facilities | 10,000. The service's own statistics report exactly 10,000 records (object ids up to 44,762), a round number that may be a limit of this public view rather than the full register; check BC Energy Regulator data before relying on completeness. | [Province of British Columbia, BC Geographic Warehouse (BC Energy Regulator data), Open Government Licence - British Columbia](https://delivery.maps.gov.bc.ca/arcgis/rest/services/whse/bcgw_pub_whse_mineral_tenure/MapServer/42) | 2026-12-09 |
| CAN | British Columbia oil and gas field areas (`CAN-BC-fields`) | fields | 576 | [Province of British Columbia, BC Geographic Warehouse (BC Energy Regulator data), Open Government Licence - British Columbia](https://delivery.maps.gov.bc.ca/arcgis/rest/services/whse/bcgw_pub_whse_mineral_tenure/MapServer/50) | 2026-12-09 |
| COL | Colombia hydrocarbon areas: contracts, reserved and available (ANH 'Mapa de tierras') (`COL-areas`) | licences | 470 | [Agencia Nacional de Hidrocarburos (ANH), Geovisor ArcGIS REST](https://geovisor.anh.gov.co/server/rest/services/GEOVISOR_v32/ANH_TIERRAS_EGDB_ATTACH/MapServer/0) | 2026-12-09 |
| COL | Colombia wells (ANH) (`COL-wells`) | wells | 27,671 | [Agencia Nacional de Hidrocarburos (ANH), Geovisor ArcGIS REST](https://geovisor.anh.gov.co/server/rest/services/GEOVISOR_v32/ANH_InsGDB/MapServer/1) | 2026-12-09 |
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
| NLD | Netherlands licences (NLOG) (`NLD-licences`) | licences | 434 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-09 |
| NLD | Netherlands boreholes (NLOG) (`NLD-wells`) | wells | 6,740 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NLD | Netherlands production platforms (NLOG) (`NLD-facilities`) | facilities | 655 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NLD | Netherlands fields (NLOG) (`NLD-fields`) | fields | 567 | [NLOG (Geological Survey of the Netherlands, TNO) WFS](https://www.gdngeoservices.nl/geoserver/nlog/ows) | 2026-12-08 |
| NOR | Norway production licences (active) (`NOR-licences`) | licences | 534 | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/616) | 2026-12-08 |
| NOR | Norway wellbores (all) (`NOR-wells`) | wells | 9,830 (+64 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/201) | 2026-12-08 |
| NOR | Norway pipelines (`NOR-pipelines`) | pipelines | 77 (+6 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/311) | 2026-12-08 |
| NOR | Norway facilities (all) (`NOR-facilities`) | facilities | 886 (+343 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/307) | 2026-12-08 |
| NOR | Norway fields (`NOR-fields`) | fields | 141 (+1 listed without a location) | [Sodir (Norwegian Offshore Directorate) FactMaps](https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer/502) | 2026-12-08 |
| USA | Federal oil and gas leases, Cook Inlet (BLM Alaska) (`USA-AK-BLM-CookInlet`) | licences | 29 | [Bureau of Land Management, Alaska (ArcGIS REST, Energy/BLM_AK_Oil_Gas_Lease_Tracts)](https://gis.blm.gov/akarcgis/rest/services/Energy/BLM_AK_Oil_Gas_Lease_Tracts/FeatureServer/10) | 2026-12-09 |
| USA | Federal oil and gas leases, NPR-A (BLM Alaska) (`USA-AK-BLM-NPRA`) | licences | 446 | [Bureau of Land Management, Alaska (ArcGIS REST, Energy/BLM_AK_Oil_Gas_Lease_Tracts)](https://gis.blm.gov/akarcgis/rest/services/Energy/BLM_AK_Oil_Gas_Lease_Tracts/FeatureServer/1) | 2026-12-09 |
| USA | Alaska state oil and gas leases (Alaska DNR) (`USA-AK-DNR-leases`) | licences | 1,805 | [Alaska Department of Natural Resources, Division of Oil and Gas (ArcGIS Online open data)](https://services1.arcgis.com/7HDiw78fcUiM2BWn/ArcGIS/rest/services/Oil_Gas_Lease_Current/FeatureServer/0) | 2026-12-09 |
| USA | Alaska state exploration licences (Alaska DNR) (`USA-AK-DNR-licences`) | licences | 3 | [Alaska Department of Natural Resources, Division of Oil and Gas (ArcGIS Online open data)](https://services1.arcgis.com/7HDiw78fcUiM2BWn/ArcGIS/rest/services/Exploration_License_Current/FeatureServer/0) | 2026-12-09 |
| USA | US federal offshore oil and gas leases (Alaska) (`USA-AK-leases`) | licences | 6 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/AK_Layers/MapServer/6) | 2026-12-08 |
| USA | US federal offshore oil and gas leases (Gulf) (`USA-GOA-leases`) | licences | 1,803 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/7) | 2026-12-08 |
| USA | US federal offshore oil and gas leases (Pacific) (`USA-POC-leases`) | licences | 34 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/7) | 2026-12-08 |
| USA | Alaska wells, surface locations (AOGCC data via Alaska DNR) (`USA-AK-DNR-wells`) | wells | 10,326 | [Alaska Department of Natural Resources, Division of Oil and Gas (ArcGIS Online open data)](https://services1.arcgis.com/7HDiw78fcUiM2BWn/ArcGIS/rest/services/Well_Surface_Hole_Location/FeatureServer/0) | 2026-12-09 |
| USA | US federal offshore wells (Alaska) (`USA-AK-wells`) | wells | 162 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/AK_Layers/MapServer/1) | 2026-12-08 |
| USA | US federal offshore wells (Gulf) (`USA-GOA-wells`) | wells | 54,600 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/1) | 2026-12-08 |
| USA | US federal offshore wells (Pacific) (`USA-POC-wells`) | wells | 1,689 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/1) | 2026-12-08 |
| USA | US crude oil trunk pipelines (EIA) (`USA-EIA-crude-pipelines`) | pipelines | 236 | [U.S. Energy Information Administration, via US DOT / BTS National Transportation Atlas (ArcGIS REST)](https://geo.dot.gov/server/rest/services/hosted/Crude_Oil_Pipelines_US_EIA/FeatureServer/0) | 2026-12-09 |
| USA | US interstate and intrastate natural gas pipelines (EIA) (`USA-EIA-gas-pipelines`) | pipelines | 32,921 (+40 listed without a location) | [U.S. Energy Information Administration, via US DOT / BTS National Transportation Atlas (ArcGIS REST)](https://geo.dot.gov/server/rest/services/hosted/Natural_Gas_Pipelines_US_EIA/FeatureServer/0) | 2026-12-09 |
| USA | US hydrocarbon gas liquids pipelines (EIA) (`USA-EIA-hgl-pipelines`) | pipelines | 133 | [U.S. Energy Information Administration data, hosted by DOE NETL (ArcGIS REST)](https://arcgis.netl.doe.gov/server/rest/services/Hosted/EIA_pipeline_data/FeatureServer/0) | 2026-12-09 |
| USA | US petroleum product pipelines (EIA) (`USA-EIA-products-pipelines`) | pipelines | 329 | [U.S. Energy Information Administration data, hosted by DOE NETL (ArcGIS REST)](https://arcgis.netl.doe.gov/server/rest/services/Hosted/EIA_pipeline_data/FeatureServer/1) | 2026-12-09 |
| USA | US federal offshore pipelines (Gulf) (`USA-GOA-pipelines`) | pipelines | 17,108 (+243 listed without a location) | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/2) | 2026-12-08 |
| USA | US federal offshore pipelines (Pacific) (`USA-POC-pipelines`) | pipelines | 55 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/2) | 2026-12-08 |
| USA | US federal offshore platforms (Gulf) (`USA-GOA-platforms`) | facilities | 1,277 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/GOA_Layers/MapServer/0) | 2026-12-08 |
| USA | US federal offshore platforms (Pacific) (`USA-POC-platforms`) | facilities | 23 | [BOEM / BSEE ArcGIS REST services](https://gis.boem.gov/arcgis/rest/services/BOEM_BSEE/POC_Layers/MapServer/0) | 2026-12-08 |
| USA | Alaska oil and gas units (Alaska DNR) (`USA-AK-DNR-units`) | fields | 46 | [Alaska Department of Natural Resources, Division of Oil and Gas (ArcGIS Online open data)](https://services1.arcgis.com/7HDiw78fcUiM2BWn/ArcGIS/rest/services/Unit_Boundary_Current_/FeatureServer/0) | 2026-12-09 |

## Coverage by region (checked 8 Dec 2026)

- **Middle East.** No regulator in the region was found publishing licences, wells or pipelines as an open GIS service, so only compiled OGIM data is shown: fields for most producing countries, pipelines, and facilities (platforms, plants, LNG, refineries, terminals). OGIM has wells only for Saudi Arabia and the UAE and almost no licence blocks (5, on borders) in the region.
- **China.** No open official layer exists: the Ministry of Natural Resources announces block auctions as notices with maps, not GIS data. OGIM has no blocks, fields or wells for China, only pipelines, LNG terminals and refineries. China blocks, fields and wells are therefore not on the map.
- **Asia and Pacific.** Official: Australia (NOPTA, Western Australia). Compiled (OGIM): licence blocks for India, Kazakhstan, New Zealand, Bangladesh, Timor-Leste, Turkmenistan, Indonesia (few) and border areas; fields, pipelines and facilities across the region; wells for New Zealand and Papua New Guinea only. Indonesia's ESDM One Map, Malaysia, Thailand, Vietnam and the Philippines publish no open service that was found.
- **South America and Mexico.** Official: Brazil (ANP) and Colombia (ANH: all 470 contract, reserved and available areas, and the national well register). Compiled (OGIM, which cites each country's official source): Argentina wells (Secretaría de Energía) and transport pipelines, Mexico wells, fields and pipelines (CNH), Peru wells (Perupetro), Bolivia (GeoBolivia), Venezuela, Ecuador and others. Argentina's own open-data portal (datos.energia.gob.ar) and Peru's INGEMMET map services could not be reached from the build environment this round, and no open service was found for Mexico's CNH map, so these stay compiled for now.
- **United States and Alaska.** Official: federal offshore leases, wells, pipelines and platforms (BOEM/BSEE); Alaska state leases, exploration licences, units and wells (Alaska DNR / AOGCC); federal leases in NPR-A and Cook Inlet (BLM Alaska); interstate and intrastate gas, crude, product and HGL pipelines (EIA). Not covered: onshore wells in the lower 48 (held by each state; OGIM counts about 3.5 million) and federal onshore leases outside Alaska (the BLM national lease service refused automated access).
- **Canada.** Official: British Columbia titles in force, wells, pipeline permits, facilities and field areas (BC Energy Regulator data); Saskatchewan licensed pipelines; Northwest Territories and Arctic discovery and production rights (GNWT); federally regulated pipeline systems (CER). The BC wells and facilities services each return exactly 10,000 records, which may be a limit of the public view. Not covered yet: Alberta (AER wells and pipelines; OGIM counts about 685,000 Canadian wells, mostly Alberta), Saskatchewan wells, and offshore Newfoundland and Labrador and Nova Scotia licences.

## Compiled data where no official layer exists (OGIM)

Where no regulator publishes an open layer, the map fills in from the **Oil and Gas Infrastructure Mapping database (OGIM) v3.1** (O'Brien, Omara, Himmelberger, Weatherby, Gautam; Environmental Defense Fund / MethaneSAT, 2026; [doi:10.5281/zenodo.24505991](https://doi.org/10.5281/zenodo.24505991); licence CC BY 4.0). OGIM compiles public sources (government data where it exists, otherwise company, academic and other sources). **It is not an official register**: each feature keeps OGIM's source name (`ogim_source`), source type and source date (`SRC_DATE`), links to the source OGIM cites where it gives a web address, and is drawn with dashed outlines or dark-rimmed points. A country or kind with an official layer here is left out of the compiled layers (features shared with an uncovered country are kept). OGIM is a fixed release, so these layers are not refreshed weekly: to re-extract them set `OGIM_GPKG` to a local copy of the 3.8 GB GeoPackage and run `bidrounds layers fetch layers --layer OGIM-...`.

Countries with compiled data on file: AFG, AGO, ARE, ARG, ARM, AUS, AZE, BEN, BGD, BHR, BOL, BRA, BRN, CAF, CHL, CHN, CIV, CMR, COD, COG, COL, CRI, CUB, DOM, DZA, ECU, EGY, ERI, ESH, ESP, ETH, GAB, GHA, GMB, GNQ, GUY, IDN, IND, IRN, IRQ, ISR, JAM, JOR, JPN, KAZ, KEN, KGZ, KHM, KOR, KWT, LBN, LBY, LKA, MAR, MDG, MDV, MEX, MMR, MOZ, MRT, MTQ, MUS, MWI, MYS, NER, NGA, NIC, NZL, OMN, PAK, PAN, PER, PHL, PNG, PRK, PRY, QAT, RUS, SAU, SDN, SEN, SGP, SLV, SOM, SSD, SUR, SYC, SYR, TCD, TGO, THA, TJK, TKM, TLS, TTO, TUN, TUR, TWN, TZA, UGA, UKR, URY, USA, UZB, VEN, VNM, YEM, ZAF, ZMB, ZWE.

| Region | Layer | Kind | Features | Countries (features) |
|---|---|---|---|---|
| AFR | Wells, Africa (compiled: OGIM v3.1, not official) (`OGIM-wells-AFR`) | wells | 584 | LBY 437, NGA 54, SDN 42, MOZ 32, ETH 19 |
| AFR | Pipelines, Africa (compiled: OGIM v3.1, not official) (`OGIM-pipelines-AFR`) | pipelines | 797 | LBY 216, EGY 179, NGA 150, DZA 119, TUN 29, ZAF 16, GAB 15, COG 9, AGO 8, CIV 6, DZA;TUN 4, TZA 4 ... (34 in all) |
| AFR | Facilities (platforms, plants, LNG, refineries, terminals, compressors), Africa (compiled: OGIM v3.1, not official) (`OGIM-facilities-AFR`) | facilities | 719 | NGA 392, LBY 82, CMR 49, COD 38, DZA 30, EGY 25, SDN 18, ZAF 11, CIV 8, TUN 8, GHA 7, AGO 7 ... (29 in all) |
| AFR | Oil and gas fields, Africa (compiled: OGIM v3.1, not official) (`OGIM-fields-AFR`) | fields | 2,684 | EGY 779, LBY 743, DZA 522, NGA 392, MOZ 43, COG 39, ZAF 28, CMR 27, SSD 19, UGA 18, CIV 17, GHA 14 ... (22 in all) |
| ARG | Wells, Argentina (compiled: OGIM v3.1, not official) (`OGIM-wells-ARG`) | wells | 84,480 | ARG 84,480 |
| ASIA | Licence blocks, Asia, Pacific and Eurasia (compiled: OGIM v3.1, not official) (`OGIM-licences-ASIA`) | licences | 551 | IND 226, KAZ 134, NZL 37, BGD 34, BGD;IND 28, TLS 23, TKM 20, AUS;IDN 9, IDN 7, BGD;MMR 7, AZE;TKM 6, IND;LKA 2 ... (25 in all) |
| ASIA | Wells, Asia, Pacific and Eurasia (compiled: OGIM v3.1, not official) (`OGIM-wells-ASIA`) | wells | 1,340 | NZL 1,292, PNG 48 |
| ASIA | Pipelines, Asia, Pacific and Eurasia (compiled: OGIM v3.1, not official) (`OGIM-pipelines-ASIA`) | pipelines | 571 | IDN 68, IND 64, PAK 64, RUS 46, AZE 45, TKM 40, MYS 28, CHN 24, BGD 24, MMR 23, THA 16, KAZ 15 ... (48 in all) |
| ASIA | Facilities (platforms, plants, LNG, refineries, terminals, compressors), Asia, Pacific and Eurasia (compiled: OGIM v3.1, not official) (`OGIM-facilities-ASIA`) | facilities | 1,126 | AZE 398, CHN 128, AUS 101, JPN 77, THA 75, RUS 55, IND 48, TKM 42, IDN 34, PAK 28, KAZ 25, BGD 21 ... (27 in all) |
| ASIA | Oil and gas fields, Asia, Pacific and Eurasia (compiled: OGIM v3.1, not official) (`OGIM-fields-ASIA`) | fields | 2,121 | RUS 1,049, AUS 498, TKM 164, THA 94, AZE 85, PAK 73, IND 50, BGD 33, MMR 27, AFG 15, TLS 7, IDN 5 ... (23 in all) |
| LATAM | Licence blocks, Latin America and Mexico (compiled: OGIM v3.1, not official) (`OGIM-licences-LATAM`) | licences | 89 | BOL 82, BOL;PRY 3, ARG;BOL 2, BOL;PER 1, BOL;BRA;PER 1 |
| LATAM | Wells, Latin America and Mexico except Argentina and Mexico (compiled: OGIM v3.1, not official) (`OGIM-wells-LATAM`) | wells | 39,659 | VEN 20,697, PER 16,917, BOL 1,994, PRY 51 |
| LATAM | Pipelines, Latin America and Mexico (compiled: OGIM v3.1, not official) (`OGIM-pipelines-LATAM`) | pipelines | 12,596 | MEX 11,516, ARG 802, VEN 102, BOL 98, MEX;USA 32, ARG;CHL 12, ECU 11, PER 5, CHL 4, COL;VEN 3, ARG;BRA 2, BOL;BRA 2 ... (19 in all). Argentina gathering lines (about 122,000 short segments) are left out for size; they are in OGIM and in the Secretaría de Energía source. |
| LATAM | Facilities (platforms, plants, LNG, refineries, terminals, compressors), Latin America and Mexico (compiled: OGIM v3.1, not official) (`OGIM-facilities-LATAM`) | facilities | 2,297 | ARG 1,096, MEX 775, BRA 228, VEN 89, BOL 64, PER 7, COL 6, CHL 5, CUB 4, DOM 4, TTO 4, ECU 3 ... (20 in all) |
| LATAM | Oil and gas fields, Latin America and Mexico (compiled: OGIM v3.1, not official) (`OGIM-fields-LATAM`) | fields | 865 | MEX 852, MEX;USA 13 |
| MEA | Licence blocks, Middle East (compiled: OGIM v3.1, not official) (`OGIM-licences-MEA`) | licences | 5 | IRN;TKM 5 |
| MEA | Wells, Middle East (compiled: OGIM v3.1, not official) (`OGIM-wells-MEA`) | wells | 2,724 | SAU 2,033, ARE 691 |
| MEA | Pipelines, Middle East (compiled: OGIM v3.1, not official) (`OGIM-pipelines-MEA`) | pipelines | 4,014 | SAU 2,487, ARE 860, YEM 166, QAT 165, OMN 96, IRN 86, KWT 83, IRQ 40, OMN;ARE 7, IRN;TKM 6, IRN;IRQ 5, KWT;SAU 2 ... (20 in all) |
| MEA | Facilities (platforms, plants, LNG, refineries, terminals, compressors), Middle East (compiled: OGIM v3.1, not official) (`OGIM-facilities-MEA`) | facilities | 870 | ARE 424, SAU 134, IRN 110, QAT 98, KWT 39, YEM 24, OMN 20, IRQ 16, JOR 2, SYR 2, BHR 1 |
| MEA | Oil and gas fields, Middle East (compiled: OGIM v3.1, not official) (`OGIM-fields-MEA`) | fields | 741 | OMN 243, IRN 126, IRQ 113, SAU 89, YEM 63, ARE 48, KWT 13, QAT 10, IRN;IRQ 10, IRN;ARE 4, QAT;ARE 4, IRN;QAT 3 ... (21 in all) |
| MEX | Wells, Mexico (compiled: OGIM v3.1, not official) (`OGIM-wells-MEX`) | wells | 34,274 | MEX 34,274 |

## Mediterranean and Adriatic: completeness by country

Checked on 8 Dec 2026. Counts are features on file per country in all layers together. A zero means the layer is missing here, not that the country has none. For anything not covered, use the regulator's own maps and registers listed in [APPLYING.md](APPLYING.md) before relying on the map.

| Country | Licences | Wells | Pipelines | Facilities | Fields | What is covered and what is missing |
|---|---|---|---|---|---|---|
| HRV | 117 | 3,580 | 16 | 19 | 7 | Official national layers from the Croatian Hydrocarbon Agency (AZU), onshore and offshore: granted exploration areas, exploitation fields, open exploration areas, areas and fields in preparation, potential fields and the national well register (wells marked *Brisana*, deleted from the register, are left out). Offshore pipelines and platforms from EMODnet. Onshore pipelines: not covered. |
| ITA | 68 | 2,011 | 0 | 140 | 0 | Offshore only, from EMODnet. No official national GIS service was found (the Ministry's UNMIG publishes maps and lists as PDF and web pages), so onshore permits, concessions and wells are not covered and no pipelines are on file. |
| MLT | 20 | 11 | 0 | 0 | 0 | Offshore, from EMODnet. |
| GRC | 0 | 18 | 0 | 0 | 0 | EMODnet has wells only. Greece's active offshore leases (Ionian Sea, south and west of Crete, Peloponnese) are **not** on the map: HEREMA publishes them as maps, not as an open GIS service. |
| CYP | 10 | 15 | 0 | 0 | 0 | Offshore licences and wells from EMODnet. |
| ESP | 11 | 283 | 4 | 5 | 0 | From EMODnet (offshore, Mediterranean and Atlantic together). The national hydrocarbon permits and wells service of the Ministry (MITECO) was not found as an open GIS service. Compiled OGIM data on file (not official): 2 features. |
| FRA | 5 | 53 | 0 | 0 | 0 | From EMODnet (offshore, Mediterranean and Atlantic together). |
| MNE | 0 | 4 | 0 | 0 | 0 | EMODnet has a few wells only; no licence layer. |
| SVN | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| ALB | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| BIH | 0 | 0 | 0 | 0 | 0 | Not covered: no open layer found. |
| TUR | 0 | 0 | 2 | 0 | 0 | Not covered: licences are published in the Official Gazette, not as an open GIS layer. Compiled OGIM data on file (not official): 2 features. |
| EGY | 0 | 0 | 182 | 25 | 779 | Not covered: block maps are on the Egypt Upstream Gateway, which needs registration. Compiled OGIM data on file (not official): 986 features. |
| ISR | 0 | 0 | 1 | 0 | 0 | Not covered here: no open layer configured. Compiled OGIM data on file (not official): 1 features. |
| LBN | 0 | 0 | 1 | 0 | 0 | Not covered: no open layer found. Compiled OGIM data on file (not official): 1 features. |
| LBY | 0 | 437 | 221 | 83 | 748 | EMODnet has one installation only. Compiled OGIM data on file (not official): 1,488 features. |
| TUN | 0 | 0 | 35 | 8 | 7 | Not covered: no open layer found. Compiled OGIM data on file (not official): 50 features. |
| DZA | 0 | 0 | 126 | 30 | 528 | Not covered: no open layer found. Compiled OGIM data on file (not official): 684 features. |
| MAR | 0 | 0 | 5 | 6 | 0 | Not covered: no open layer found. Compiled OGIM data on file (not official): 11 features. |
| SYR | 0 | 0 | 2 | 2 | 1 | Not covered: no open layer found. Compiled OGIM data on file (not official): 5 features. |

## Boundary consistency between countries

Every outline is drawn exactly as its source publishes it (no simplification). Licence areas of two countries, from different authorities, should not overlap; where they do, the sources locate the shared boundary differently (for example from different charts or datums, as with the 1968 Italy-Yugoslavia continental shelf line, whose coordinates Italy and Croatia restated in WGS 84 in 2005). The tracker does not move either outline: check the boundary treaty or ask the regulators. Overlaps of 0.05 km2 or more:

| Country | Licence | Layer | Country | Licence | Layer | Overlap km2 |
|---|---|---|---|---|---|---|
| AUS | AC/P66 | AUS-titles | AUS;IDN | AC/P66 | OGIM-licences-ASIA | 3457.16 |
| AUS | NT/RL2 | AUS-titles | IDN;TLS | NT/RL2 | OGIM-licences-ASIA | 1770.87 |
| AUS | AC/P69 | AUS-titles | AUS;IDN | AC/P69 | OGIM-licences-ASIA | 1421.89 |
| AUS | AC/P71 | AUS-titles | AUS;IDN | AC/P71 | OGIM-licences-ASIA | 920.53 |
| AUS | NT/L1 | AUS-titles | AUS;IDN | NT/L1 | OGIM-licences-ASIA | 842.58 |
| AUS | NT/RL8 | AUS-titles | AUS;IDN | NT/RL8 | OGIM-licences-ASIA | 841.53 |
| AUS | G-13-AP | AUS-titles | AUS;IDN | AC/P69 | OGIM-licences-ASIA | 668.86 |
| AUS | AC/RL7 | AUS-titles | AUS;IDN | AC/RL7 | OGIM-licences-ASIA | 418.28 |
| AUS | AC/P61 | AUS-titles | AUS;IDN | AC/P61 | OGIM-licences-ASIA | 334.86 |
| AUS | G-13-AP | AUS-titles | AUS;IDN | AC/P66 | OGIM-licences-ASIA | 149.62 |
| AUS | AC/L5 | AUS-titles | IDN | AC/L5 | OGIM-licences-ASIA | 126.98 |
| AUS | NT/RL4 | AUS-titles | IDN;TLS | NT/RL4 | OGIM-licences-ASIA | 48.29 |
| AUS | WA-18-L | AUS-titles | IDN | WA-18-L | OGIM-licences-ASIA | 9.0 |
| ITA | A.C 16.AG | EUR-licences | HRV | Izabela | HRV-licences-exploitation | 6.75 |
| DEU | NE3-0005-01 | EUR-licences | NLD | M03b & N01a | NLD-licences | 1.71 |
| DEU | NE3-0005-01 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 1.4 |
| DEU | NB3-0001-00 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 0.41 |
| DEU | NB3-0001-00 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 0.36 |
| DEU | NE3-0005-01 | EUR-licences | NLD | N04, N05 & N08 | NLD-licences | 0.27 |
| DNK | Gert | EUR-licences | NOR | 1171 | NOR-licences | 0.18 |
| DNK | Hejre | EUR-licences | NOR | 1171 | NOR-licences | 0.13 |
| GBR | P455 | GBR-licences-offshore | NLD | J03b & J06a | NLD-licences | 0.05 |
