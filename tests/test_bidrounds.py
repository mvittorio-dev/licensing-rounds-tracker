import json

import pandas as pd
import pytest

from bidrounds import indicators, load_rounds, series_trend, to_ics, upcoming_deadlines, validate, with_status
from bidrounds.cli import create_service, main
from bidrounds.data_io import parse_partial_date
from bidrounds.dashboard import build_html
from bidrounds.gis_layers import build_layer
from bidrounds.gisio import export

AS_OF = "2026-12-05"


@pytest.fixture(scope="module")
def df():
    return load_rounds()


def test_shipped_dataset_is_valid(df):
    assert validate(df) == []
    assert len(df) >= 20
    assert df["source_url"].str.startswith("https://").all()


def test_partial_dates():
    assert parse_partial_date("2025-03") == (pd.Timestamp("2025-03-01"), "month")
    assert parse_partial_date("2026-03-11")[1] == "day"
    with pytest.raises(ValueError):
        parse_partial_date("March 2025")


def test_validation_catches_errors(df):
    bad = df.copy()
    bad.loc[0, "blocks_offered"], bad.loc[0, "blocks_awarded"] = 5, 9
    bad.loc[1, "source_url"] = "http://insecure.example"
    i = bad.index[bad["round_id"] == "USA-BBG2"][0]
    bad.loc[i, "bid_deadline"] = bad.loc[i, "launch_date"] - pd.Timedelta(days=10)
    issues = " ".join(validate(bad))
    assert "more blocks awarded" in issues and "https" in issues and "before launch" in issues


def test_status_logic(df):
    s = with_status(df, AS_OF).set_index("round_id")
    assert s.loc["USA-BBG1", "status"] == "awarded"
    assert s.loc["BGD-OBR2026", "status"] == "open"           # deadline extended to Mar 2027
    assert s.loc["NOR-APA2026", "status"] == "closed"         # awards due Q1 2027
    assert s.loc["USA-BBG1", "status"] == s.loc["USA-BBG1", "status_reported"]
    early = with_status(df, "2025-01-01").set_index("round_id")
    assert early.loc["NGA-LR2025", "status"] == "announced"


def test_upcoming_deadlines(df):
    up = upcoming_deadlines(df, AS_OF, within_days=120)
    assert "BGD-OBR2026" in set(up["round_id"])
    assert (up["days_to_deadline"] >= 0).all()


def test_indicators(df):
    ind = indicators(df).set_index("round_id")
    assert ind.loc["NGA-LR2025", "award_rate"] == pytest.approx(37 / 50)
    assert pd.isna(ind.loc["LBY-BR2025", "days_open"])            # month-precision launch
    trend = series_trend(df, "USA-BBG")
    assert list(trend["round_id"])[:3] == ["USA-BBG1", "USA-BBG2", "USA-BBG3"]


def test_ics(df):
    ics = to_ics(df)
    assert ics.startswith("BEGIN:VCALENDAR") and ics.count("BEGIN:VEVENT") > 10
    assert "LBY-BR2025-award_date" in ics      # day-precision results date kept
    assert "IDN-2026-I-award_date" not in ics  # month-precision skipped


def test_dashboard(df):
    page = build_html(df, AS_OF)
    assert "<table>" in page and "Bangladesh" in page and "</script></body>" in page


def test_layer_and_export(df, tmp_path):
    fc = build_layer(as_of=AS_OF)
    assert len(fc["features"]) == len(df)
    f = next(f for f in fc["features"] if f["id"] == "USA-BBG1")
    assert f["properties"]["point_type"] == "area"
    lon, lat = f["geometry"]["coordinates"]
    assert -100 < lon < -80 and 20 < lat < 32
    out = export(fc, tmp_path / "rounds.geojson")
    assert json.loads(out.read_text())["type"] == "FeatureCollection"


def test_ogc_api_features_service():
    from fastapi.testclient import TestClient
    c = TestClient(create_service())
    assert "conformsTo" in c.get("/conformance").json()
    cols = c.get("/collections").json()["collections"]
    assert cols[0]["id"] == "licensing_rounds"
    page = c.get("/collections/licensing_rounds/items?limit=5")
    assert page.headers["content-type"].startswith("application/geo+json")
    body = page.json()
    assert body["numberReturned"] == 5 and any(l["rel"] == "next" for l in body["links"])
    gulf = c.get("/collections/licensing_rounds/items?bbox=-100,20,-80,32").json()
    assert {"USA-BBG1", "USA-BBG2", "USA-BBG3"} <= {f["id"] for f in gulf["features"]}
    assert c.get("/collections/licensing_rounds/items/NGA-LR2025").json()["id"] == "NGA-LR2025"
    assert c.get("/collections/nope").status_code == 404
    assert c.get("/collections/licensing_rounds/items?bbox=1,2").status_code == 400


def test_cli(tmp_path, capsys):
    assert main(["validate"]) == 0
    assert main(["--as-of", AS_OF, "ics", str(tmp_path / "r.ics")]) == 0
    assert main(["--as-of", AS_OF, "export", str(tmp_path / "layers")]) == 0
    assert (tmp_path / "layers" / "licensing_rounds.geojson").exists()


@pytest.mark.parametrize("suffix", [".gpkg", ".parquet", ".fgb"])
def test_gis_formats(tmp_path, suffix):
    gpd = pytest.importorskip("geopandas")
    path = export(build_layer(as_of=AS_OF), tmp_path / f"rounds{suffix}")
    gdf = gpd.read_parquet(path) if suffix == ".parquet" else gpd.read_file(path)
    assert len(gdf) >= 20 and gdf.crs.to_epsg() == 4326
