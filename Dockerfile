# Licensing tracker: web app (map, dashboard, OGC API, GIS kit downloads) and MapServer.
#   docker compose up            -> app on http://localhost:8080, MapServer WMS/WFS on http://localhost:8081
#   docker build -t licensing-tracker .   (the app image only)

# 1. Install the package and build the GIS kit from the layers in this repository
FROM python:3.12-slim AS base
WORKDIR /srv/app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[server,gis]"
COPY layers ./layers
RUN bidrounds gis-kit /srv/kit --layers-dir /srv/app/layers

# 2. MapServer serving the kit's GeoPackage through its mapfile (WMS and WFS)
FROM camptocamp/mapserver:8.0 AS mapserver
COPY --from=base /srv/kit/licensing_tracker.gpkg /srv/kit/licensing_tracker.map /etc/mapserver/
ENV MS_MAPFILE=/etc/mapserver/licensing_tracker.map

# 3. The web app (default target)
FROM base AS app
EXPOSE 8080
CMD ["bidrounds", "app", "--host", "0.0.0.0", "--port", "8080", "--layers-dir", "/srv/app/layers", "--kit-dir", "/srv/kit"]
