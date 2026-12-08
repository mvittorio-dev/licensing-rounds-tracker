"""GIS kit (GeoPackage, styles, mapfile) and the web app, on a small synthetic layers folder."""
import gzip
import json
import sqlite3
import xml.etree.ElementTree as ET

import pytest

gpd = pytest.importorskip("geopandas")


def _layer(path, features):
    path.write_bytes(gzip.compress(json.dumps({"type": "FeatureCollection", "features": features}).encode()))


def _f(geom, **props):
    base = {"feature_name": "x", "feature_status": "Producing", "status_group": "producing / injecting / active",
            "operator": "Op", "country": "HRV", "kind": "wells", "layer_id": "HRV-wells", "source": "AZU",
            "source_layer": "https://example.org/layer", "feature_url": "https://example.org/f/1",
            "feature_url_kind": "official service record", "retrieved": "2026-12-08"}
    base.update(props)
    return {"type": "Feature", "geometry": geom, "properties": base}


@pytest.fixture(scope="module")
def layers_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("layers")
    _layer(d / "HRV-wells.geojson.gz", [
        _f({"type": "Point", "coordinates": [16.0, 45.5]}, Status="Proizvodna", fid="a", FID2=1, Naziv="W-1"),
        _f({"type": "Point", "coordinates": [16.2, 45.6]}, feature_status="Likvidirana",
           status_group="plugged & abandoned", Status="Likvidirana", fid="b", FID2=2, Naziv="W-2")])
    # a facilities layer mixing points and polygons: the kit must split it by geometry
    fac = dict(kind="facilities", layer_id="EUR-platforms", status_group="in service", country="ITA")
    _layer(d / "EUR-platforms.geojson.gz", [
        _f({"type": "Point", "coordinates": [13.0, 44.0]}, **fac, id="p1", ID="dup"),
        _f({"type": "Polygon", "coordinates": [[[13, 44], [13.1, 44], [13.1, 44.1], [13, 44]]]}, **fac, id="p2", ID="d2")])
    index = {
        "HRV-wells": {"country": "HRV", "kind": "wells", "countries": {"HRV": 2}, "title": "Croatia wells", "n": 2,
                      "file": "HRV-wells.geojson.gz", "bbox": [16.0, 45.5, 16.2, 45.6], "source": "AZU",
                      "source_layer": "https://example.org/layer", "retrieved": "2026-12-08"},
        "EUR-platforms": {"country": "EUR", "kind": "facilities", "countries": {"ITA": 2}, "title": "Platforms",
                          "n": 2, "file": "EUR-platforms.geojson.gz", "bbox": [13.0, 44.0, 13.1, 44.1],
                          "source": "EMODnet", "source_layer": "https://example.org/emodnet", "retrieved": "2026-12-08"}}
    (d / "INDEX.json").write_text(json.dumps(index))
    return d


@pytest.fixture(scope="module")
def kit(layers_dir, tmp_path_factory):
    from bidrounds.gis_kit import build_kit
    out = tmp_path_factory.mktemp("kit")
    return out, build_kit(out, layers_dir)


def test_kit_tables_and_geometry(kit):
    out, m = kit
    t = m["tables"]
    for name in ("rounds", "blocks", "countries", "wells", "facilities_points", "facilities_polygons",
                 "src_hrv_wells", "src_eur_platforms_points", "src_eur_platforms_polygons"):
        assert name in t, name
    assert t["wells"]["features"] == 2 and t["wells"]["geometry"] == "Point"
    assert t["facilities_polygons"]["geometry"] == "MultiPolygon"
    for name in t:   # one geometry type per table, readable back from the GeoPackage
        g = gpd.read_file(out / m["gpkg"], layer=name)
        assert len(set(g.geom_type)) == 1, name
    src = gpd.read_file(out / m["gpkg"], layer="src_hrv_wells")
    assert {"Status", "Naziv", "source_fid", "FID2"} <= set(src.columns)       # original columns kept
    wells = gpd.read_file(out / m["gpkg"], layer="wells")
    assert set(wells.source_table) == {"src_hrv_wells"} and wells.feature_url.notna().all()
    assert (out / "parquet" / "wells.parquet").exists()
    for f in ("arcgis_pro_setup.py", "arcgis_publish.py", "qgis_open.py", "README.md", "licensing_tracker.map"):
        assert (out / f).exists(), f


def test_kit_qgis_styles(kit):
    out, m = kit
    con = sqlite3.connect(out / m["gpkg"])
    rows = dict(con.execute("SELECT f_table_name, styleQML FROM layer_styles WHERE useAsDefault = 1").fetchall())
    assert set(rows) == set(m["tables"])
    root = ET.fromstring(rows["wells"].split("\n", 1)[1])       # skip the DOCTYPE line
    r = root.find("renderer-v2")
    assert r.get("type") == "categorizedSymbol" and r.get("attr") == "status_group"
    values = [c.get("value") for c in r.find("categories")]
    assert "plugged & abandoned" in values and len(r.find("symbols")) == len(values)


def test_kit_mapfile(kit):
    out, m = kit
    mf = (out / "licensing_tracker.map").read_text()
    assert mf.count("\n  LAYER\n") == len(m["tables"])
    assert 'EXPRESSION "plugged & abandoned"' in mf and 'CONNECTION "licensing_tracker.gpkg"' in mf
    assert mf.count("\n  END\n") >= len(m["tables"]) and mf.rstrip().endswith("END")


def test_app_pages_and_ogc(layers_dir, kit):
    from fastapi.testclient import TestClient

    from bidrounds.app import create_app
    out, _ = kit
    c = TestClient(create_app(layers_dir, out, as_of="2026-12-08"))
    for url in ("/", "/map", "/dashboard", "/setup", "/health", "/kit/kit.json", "/layers/INDEX.json",
                "/layers/HRV-wells.geojson.gz"):
        assert c.get(url).status_code == 200, url
    assert "Licences, wells and pipelines on file" in c.get("/dashboard").text
    assert "/ogc" in c.get("/setup").text
    assert c.get("/layers/..%2FINDEX.json").status_code == 404 and c.get("/layers/other.txt").status_code == 404
    cols = {col["id"]: col for col in c.get("/ogc/collections").json()["collections"]}
    assert {"licensing_rounds", "licensing_blocks", "licensing_countries", "HRV-wells", "EUR-platforms"} <= set(cols)
    assert cols["HRV-wells"]["extent"]["spatial"]["bbox"] == [[16.0, 45.5, 16.2, 45.6]]
    assert cols["HRV-wells"]["links"][1]["href"].endswith("/ogc/collections/HRV-wells/items")
    page = c.get("/ogc/collections/HRV-wells/items?limit=1").json()
    assert page["numberMatched"] == 2 and page["links"][-1]["rel"] == "next"
    assert "/ogc/collections/HRV-wells/items?limit=1&offset=1" in page["links"][-1]["href"]
    fid = page["features"][0]["id"]
    assert c.get(f"/ogc/collections/HRV-wells/items/{fid}").json()["properties"]["Naziv"] == "W-1"
    r = c.get("/ogc/collections", headers={"Origin": "https://web.geolibre.app"})
    assert r.headers.get("access-control-allow-origin") == "*"


def test_cli_gis_kit(layers_dir, tmp_path, capsys):
    from bidrounds.cli import main
    main(["gis-kit", str(tmp_path / "k"), "--layers-dir", str(layers_dir), "--no-source-tables",
          "--no-parquet", "--zip", str(tmp_path / "k.zip")])
    m = json.loads((tmp_path / "k" / "kit.json").read_text())
    assert not any(n.startswith("src_") for n in m["tables"]) and (tmp_path / "k.zip").exists()


def test_map_page_has_linked_dashboard_and_exact_geometry():
    from bidrounds.data_io import load_rounds
    from bidrounds.status import with_status
    from bidrounds.webmap import build_webmap
    page = build_webmap(with_status(load_rounds(), "2026-12-08"))
    assert 'id="dash"' in page and "function dselect" in page and "smoothFactor: 0" in page
    assert "tile.openstreetmap.org" in page and "SYS_MAXZOOM" in page


def test_boundary_conflicts_lists_cross_country_overlaps(tmp_path):
    from bidrounds.layers import boundary_conflicts
    sq = lambda x0: {"type": "Polygon", "coordinates": [[[x0, 44], [x0 + 1, 44], [x0 + 1, 45], [x0, 45], [x0, 44]]]}
    _layer(tmp_path / "A.geojson.gz", [_f(sq(13.0), kind="licences", country="ITA", layer_id="A", source="S1", feature_name="a")])
    _layer(tmp_path / "B.geojson.gz", [_f(sq(13.9), kind="licences", country="HRV", layer_id="B", source="S2", feature_name="b")])
    (tmp_path / "INDEX.json").write_text(json.dumps({
        "A": {"kind": "licences", "country": "ITA", "file": "A.geojson.gz"},
        "B": {"kind": "licences", "country": "HRV", "file": "B.geojson.gz"}}))
    d = boundary_conflicts(tmp_path)
    assert len(d) == 1 and 700 < d.overlap_km2.iloc[0] < 900     # 0.1 degree x 1 degree near 44.5 N
