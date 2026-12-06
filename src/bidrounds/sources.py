"""Where to get official block outlines. Checked December 2026; agencies move pages, so
re-check before automating anything against them."""

BLOCK_SOURCES = [
    {"country": "Norway", "agency": "Norwegian Offshore Directorate (Sodir)",
     "what": "Blocks, quadrants, APA areas and historic announced blocks (shape and CSV); FactMaps ArcGIS REST service",
     "url": "https://www.sodir.no/en/about-us/open-data",
     "rest": "https://factmaps.sodir.no/api/rest/services/Factmaps/FactMapsWGS84/MapServer"},
    {"country": "United States (Gulf)", "agency": "BOEM / BSEE Data Center",
     "what": "OCS lease blocks, active lease polygons, platforms, pipelines (shapefile and geodatabase)",
     "url": "https://www.data.boem.gov/Main/Mapping.aspx"},
    {"country": "United States (all OCS)", "agency": "BOEM",
     "what": "Index of BOEM GIS data for block grids, boundaries, leases, wells and pipelines",
     "url": "https://www.boem.gov/oil-gas-energy/mapping-and-data"},
    {"country": "United Kingdom", "agency": "North Sea Transition Authority",
     "what": "UKCS offshore licence blocks (shapefile, GeoJSON, file geodatabase)",
     "url": "https://www.data.gov.uk/dataset/ukcs-offshore-petroleum-licence-blocks-ed50"},
    {"country": "Falkland Islands", "agency": "Falkland Islands Government, Mineral Resources",
     "what": "Licence areas, quadrants and blocks (shapefile)",
     "url": "https://www.falklands.gov.fk/mineralresources/offshore/maps"},
]
