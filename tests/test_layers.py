import pytest
import gzip
import json

import pandas as pd

from bidrounds import layers as LY


def _fc(features):
    return json.dumps({"type": "FeatureCollection", "features": features}).encode()


def test_status_groups():
    assert LY.status_group("wells", "P&A") == "plugged & abandoned"
    assert LY.status_group("wells", "ABANDONADO TEMPORARIAMENTE COM MONITORAMENTO") == "suspended"
    assert LY.status_group("wells", "PRODUZINDO") == "producing / injecting / active"
    assert LY.status_group("wells", "Closed-In") == "suspended"
    assert LY.status_group("wells", None) == "status not given"
    assert LY.status_group("pipelines", "PROP (proposed)") == "planned / under construction"
    assert LY.status_group("pipelines", "PABN (propose abandonment)") == "out of service / abandoned / removed"
    assert LY.status_group("pipelines", "NOT IN USE") == "out of service / abandoned / removed"
    assert LY.status_group("pipelines", "PRECOMMISSIONED") == "planned / under construction"
    assert LY.status_group("fields", "PRODUCTION SUSPENDED") == "ceased / suspended"
    assert LY.status_group("fields", "Approved for production") == "development / approved"
    assert LY.status_group("wells", "Decomissioned") == "plugged & abandoned"
    assert LY.status_group("pipelines", "IN SERVICE") == "in service"
    assert LY.status_group("pipelines", "OUT (out of service)") == "out of service / abandoned / removed"
    assert LY.status_group("licences", "EXTENDED") == "active"


def test_standardize_keeps_all_fields_and_links(tmp_path):
    feed = {"layer_id": "T-wells", "country": "NOR", "kind": "wells", "url": "https://x/MapServer/1",
            "source": "test", "fields": {"name": "N", "status": "S", "operator": "O", "link": ["URL"]}}
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [3.1234567891, 60.0]},
              "properties": {"OBJECTID": 1, "N": "1/2-3", "S": "P&A", "O": "Co", "URL": "https://reg/1", "X": 7}},
             {"type": "Feature", "geometry": {"type": "Point", "coordinates": [3.0, 61.0]},
              "properties": {"OBJECTID": 2, "N": "1/2-4", "S": "SUSPENDED", "O": "Co", "URL": None, "X": 8}}]
    g = LY._download_layer(feed, opener=lambda u: _fc(feats))
    out = LY.standardize_layer(g, feed, retrieved="2026-12-07")
    assert {"X", "N", "feature_name", "feature_status", "status_group", "feature_url"} <= set(out.columns)
    assert out.loc[0, "feature_url"] == "https://reg/1" and out.loc[0, "feature_url_kind"] == "regulator page"
    assert out.loc[1, "feature_url"].startswith("https://x/MapServer/1/query?where=OBJECTID%3D2")
    assert out.loc[1, "feature_url_kind"] == "official service record"
    p = tmp_path / "T-wells.geojson.gz"
    assert LY.write_layer(out, p) is True
    assert LY.write_layer(out, p) is False                  # unchanged data -> no rewrite
    fc = json.loads(gzip.decompress(p.read_bytes()))
    assert fc["features"][0]["geometry"]["coordinates"][0] == 3.123457
    back = LY.read_layer(p)
    assert len(back) == 2 and set(back["status_group"]) == {"plugged & abandoned", "suspended"}


def test_status_map_decodes_and_keeps_code():
    feed = {"layer_id": "T-p", "country": "USA", "kind": "pipelines", "url": "https://x/MapServer/2",
            "fields": {"status": "STATUS_CODE"}, "status_map": {"ACT": "active"}}
    feats = [{"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
              "properties": {"OBJECTID": 1, "STATUS_CODE": "ACT"}},
             {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 2]]},
              "properties": {"OBJECTID": 2, "STATUS_CODE": "ZZZ"}}]
    out = LY.standardize_layer(LY._download_layer(feed, opener=lambda u: _fc(feats)), feed)
    assert list(out["feature_status"]) == ["ACT (active)", "ZZZ"]
    assert list(out["status_group"]) == ["in service", "other (see source status)"]


def test_feed_config_is_complete():
    ids = set()
    for fd in LY._feeds():
        assert fd["layer_id"] not in ids; ids.add(fd["layer_id"])
        assert fd["kind"] in LY.KINDS and (len(fd["country"]) == 3 or fd.get("type") in ("ogim", "overpass"))
        if fd.get("type") == "ogim":     # compiled fallback: must say so and map countries per feature
            assert fd.get("compiled") and fd.get("ogim_layers") and fd.get("country_field") == "ISO3"
        if fd.get("type") == "overpass":
            assert fd.get("compiled") and fd.get("selector") and fd.get("countries") and fd.get("country_field") == "ISO3"
        if fd["country"] == "EUR" and fd.get("type") not in ("ogim", "overpass"):
            assert fd.get("country_field") and fd.get("country_map")
        assert fd["url"].startswith("https://") and fd["source"]
        if fd.get("type") == "wfs":
            assert fd.get("type_name") and fd.get("oid_field")


def test_fetch_layers_writes_index(tmp_path, monkeypatch):
    feeds = [{"layer_id": "T-a", "country": "NOR", "kind": "pipelines", "url": "https://x/MapServer/3",
              "source": "s", "title": "t", "fields": {"name": "N"}}]
    monkeypatch.setattr(LY, "_feeds", lambda: feeds)
    feats = [{"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
              "properties": {"OBJECTID": 1, "N": "a"}}]
    man = LY.fetch_layers(tmp_path, opener=lambda u: _fc(feats))
    assert man.loc[0, "features"] == 1
    idx = json.loads((tmp_path / "INDEX.json").read_text())
    assert idx["T-a"]["n"] == 1 and idx["T-a"]["file"] == "T-a.geojson.gz"
    assert LY.coverage(out_dir=tmp_path).loc["NOR", "pipelines"] == 1


def test_multicountry_feed_maps_names_and_excludes():
    feed = {"layer_id": "EUR-x", "country": "EUR", "kind": "pipelines", "url": "https://e/wfs", "type": "wfs",
            "type_name": "emodnet:pipelines", "oid_field": "id", "fields": {"name": "name"},
            "country_field": "country", "country_map": {"Germany": "DEU", "Russia": "RUS", "Italy": "ITA"},
            "exclude": {"country": ["Norway"]}}
    feats = [{"type": "Feature", "id": "pipelines.1", "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
              "properties": {"name": "Nord", "country": "Germany, Russia"}},
             {"type": "Feature", "id": "pipelines.2", "geometry": {"type": "LineString", "coordinates": [[0, 0], [2, 1]]},
              "properties": {"name": "X", "country": "Norway"}}]
    g = LY._download_layer(feed, opener=lambda u: _fc(feats))
    out = LY.standardize_layer(g, feed)
    assert list(out["country"]) == ["DEU;RUS"]
    assert "featureID=pipelines.1" in out.loc[0, "feature_url"]
    assert "cql_filter=id%3D%27153%27" in LY._record_url(feed, {"id": 153})


def test_wfs_pages_until_short_page():
    calls = []
    def opener(u):
        calls.append(u)
        n = 2 if len(calls) == 1 else 1
        return _fc([{"type": "Feature", "id": f"t.{len(calls)}{i}", "geometry": {"type": "Point", "coordinates": [i, 0]},
                     "properties": {"a": i}} for i in range(n)])
    feed = {"layer_id": "T", "country": "NLD", "kind": "wells", "url": "https://w/ows", "type": "wfs",
            "type_name": "x:y", "oid_field": "id", "page_size": 2, "fields": {}}
    g = LY._download_layer(feed, opener=opener)
    assert len(g) == 3 and len(calls) == 2 and "startIndex=2" in calls[1]


def test_dates_become_text_and_missing_geometry_is_counted(tmp_path):
    import geopandas as gpd
    from shapely.geometry import Point
    feed = {"layer_id": "T", "country": "NLD", "kind": "wells", "url": "https://x/MapServer/1", "fields": {}}
    g = gpd.GeoDataFrame({"OBJECTID": [1, 2], "D": [pd.Timestamp("2020-01-02"), pd.NaT]},
                         geometry=[Point(1, 2), None], crs="EPSG:4326")
    out = LY.standardize_layer(g, feed)
    assert len(out) == 1 and out.attrs["without_geometry"] == 1 and out.iloc[0]["D"] == "2020-01-02"
    assert LY.write_layer(out, tmp_path / "T.geojson.gz") is True


def test_ogim_fallback_keeps_uncovered_countries_and_cites_source(tmp_path, monkeypatch):
    import geopandas as gpd
    from shapely.geometry import Point
    import pyogrio
    path = tmp_path / "ogim.gpkg"
    wells = gpd.GeoDataFrame({"OGIM_ID": [1, 2, 3], "COUNTRY": ["OMAN", "AUSTRALIA", "AUSTRALIA, TIMOR-LESTE"],
                              "REGION": ["MIDDLE EAST", "ASIA PACIFIC", "ASIA PACIFIC"], "FAC_NAME": ["A", "B", "C"],
                              "OGIM_STATUS": ["PRODUCING", "N/A", "ABANDONED"], "OPERATOR": ["x", "y", "z"],
                              "SRC_REF_ID": ["7", "8", "7, 8"], "SRC_DATE": ["2024", "2024", "2024"]},
                             geometry=[Point(57, 22), Point(130, -20), Point(126, -10)], crs="EPSG:4326")
    pyogrio.write_dataframe(wells, path, layer="Oil_and_Natural_Gas_Wells")
    cat = gpd.GeoDataFrame({"SRC_ID": [7, 8], "SRC_NAME": ["MINISTRY X", "AGENCY Y"],
                            "SRC_URL": ["https://x.example/wells", ""], "SRC_TYPE": ["GOVERNMENT", "GOVERNMENT"]},
                           geometry=[None, None])
    pyogrio.write_dataframe(cat, path, layer="Data_Catalog")
    feed = {"layer_id": "OGIM-wells-T", "country": "TST", "kind": "wells", "type": "ogim", "compiled": True,
            "url": "https://zenodo.example/OGIM.gpkg", "source": "OGIM", "ogim_layers": ["Oil_and_Natural_Gas_Wells"],
            "exclude_countries": ["AUS"], "country_field": "ISO3",
            "fields": {"name": "FAC_NAME", "status": "status_ogim", "link": "ogim_source_url"}}
    with pytest.raises(LY.SourceUnavailable):
        LY._download_layer(feed)
    monkeypatch.setenv(LY.OGIM_ENV, str(path))
    out = LY.standardize_layer(LY._download_layer(feed), feed)
    assert list(out["feature_name"]) == ["A", "C"]                 # Australia-only well dropped
    assert list(out["country"]) == ["OMN", "AUS;TLS"]
    assert list(out["ogim_source"]) == ["MINISTRY X", "MINISTRY X; AGENCY Y"]
    assert list(out["feature_url_kind"]) == ["source cited by OGIM"] * 2
    assert list(out["status_group"]) == ["producing / injecting / active", "plugged & abandoned"]


def test_keyset_paging_gets_past_a_server_cap():
    from bidrounds.blocks import arcgis_rest_query
    import urllib.parse as up
    rows = [{"type": "Feature", "id": i, "geometry": {"type": "Point", "coordinates": [0, i / 100]},
             "properties": {"OBJECTID": i}} for i in range(1, 26)]

    def opener(url):                       # a server that never returns more than 10 records
        q = dict(up.parse_qsl(up.urlparse(url).query))
        m = __import__("re").search(r"OBJECTID > (\d+)", q["where"])
        last = int(m.group(1)) if m else 0
        feats = [r for r in rows if r["id"] > last][:min(10, int(q["resultRecordCount"]))]
        return json.dumps({"type": "FeatureCollection", "features": feats}).encode()
    g = arcgis_rest_query("https://x/MapServer/1", page_size=1000, opener=opener, page_by_oid="OBJECTID")
    assert sorted(g["OBJECTID"]) == list(range(1, 26))


def test_overpass_feed_builds_features_and_drops_tags():
    feed = {"layer_id": "OSM-pipelines-T", "kind": "pipelines", "type": "overpass", "compiled": True,
            "selector": 'way["man_made"="pipeline"](area);', "countries": {"CN": "CHN"},
            "drop_tags": {"usage": ["distribution"]}, "country_field": "ISO3", "url": "https://www.openstreetmap.org",
            "source": "OSM", "fields": {"name": "osm_name", "status": "usage", "operator": "operator", "link": "osm_url"}}
    seen = []
    def opener(q):
        seen.append(q)
        return json.dumps({"elements": [
            {"type": "way", "id": 1, "tags": {"name": "West-East", "usage": "transmission", "operator": "PipeChina"},
             "geometry": [{"lat": 30, "lon": 100}, {"lat": 31, "lon": 101}]},
            {"type": "way", "id": 2, "tags": {"usage": "distribution"}, "geometry": [{"lat": 0, "lon": 0}, {"lat": 1, "lon": 1}]}]}).encode()
    out = LY.standardize_layer(LY._download_layer(feed, opener=opener), feed)
    assert '"ISO3166-1"="CN"' in seen[0] and "(area.a)" in seen[0]
    assert list(out["feature_name"]) == ["West-East"] and list(out["country"]) == ["CHN"]
    assert list(out["feature_url"]) == ["https://www.openstreetmap.org/way/1"]
    assert list(out["feature_url_kind"]) == ["OpenStreetMap feature"]


def test_gem_feed_reads_download_and_applies_country_rules(tmp_path, monkeypatch):
    import geopandas as gpd
    import pyogrio
    from shapely.geometry import LineString
    d = tmp_path / "gem"; d.mkdir()
    g = gpd.GeoDataFrame({"PipelineName": ["A", "B", "C", "D"], "Status": ["operating", "proposed", "cancelled", "operating"],
                          "CountriesOrAreas": ["China", "Norway", "China", "Russia, China"], "Owner": ["x", "y", "z", "w"],
                          "Wiki": ["https://www.gem.wiki/A", "", "", ""], "RouteType": ["onshore"] * 4},
                         geometry=[LineString([(0, 0), (1, 1)])] * 4, crs="EPSG:4326")
    pyogrio.write_dataframe(g, d / "GEM-GGIT-Gas-Pipelines-2026-10.gpkg")
    feed = {"layer_id": "GEM-t", "country": "WLD", "kind": "pipelines", "type": "gem", "compiled": True,
            "url": "https://globalenergymonitor.org", "source": "GEM", "gem_file": "GEM-GGIT-Gas-Pipelines-*.gpkg",
            "gem_release": "GGIT test", "exclude_status": ["cancelled"], "exclude_countries": ["NOR"], "country_field": "ISO3",
            "fields": {"name": "PipelineName", "status": "Status", "operator": "Owner", "link": "Wiki"}}
    with pytest.raises(LY.SourceUnavailable):
        LY._download_layer(feed)
    monkeypatch.setenv(LY.GEM_ENV, str(d))
    out = LY.standardize_layer(LY._download_layer(feed), feed)
    assert list(out["feature_name"]) == ["A", "D"]
    assert list(out["country"]) == ["CHN", "RUS;CHN"]
    assert out["feature_url_kind"].iloc[0] == "GEM wiki page" and out["gem_release"].iloc[0] == "GGIT test"


def test_extent_cells_count_points_and_spread_lines():
    import geopandas as gpd
    from shapely.geometry import LineString, Point
    g = gpd.GeoDataFrame(geometry=[Point(10.5, 45.5), Point(10.2, 45.9), LineString([(11.5, 45.5), (12.5, 46.5)]), None], crs="EPSG:4326")
    assert LY.extent_cells(g) == [[10, 45, 2], [11, 45, 1], [11, 46, 1], [12, 45, 1], [12, 46, 1]]
