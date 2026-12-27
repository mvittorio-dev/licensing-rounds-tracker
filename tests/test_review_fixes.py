"""Regression tests for the December 2026 review fixes."""
import json
import urllib.parse

import pandas as pd
import pytest

from bidrounds import load_rounds, to_ics, with_status
from bidrounds.status import ics_fold, status_as_of


def _row(**kw):
    base = {"status_reported": "open", "launch_date": pd.Timestamp("2026-01-10"), "bid_deadline": pd.NaT,
            "bid_deadline_precision": None, "award_date": pd.NaT, "blocks_awarded": float("nan")}
    return pd.Series(base | kw)


def test_month_deadline_counts_to_end_of_month():
    r = _row(bid_deadline=pd.Timestamp("2026-12-01"), bid_deadline_precision="month")
    assert status_as_of(r, "2026-12-06") == "open"          # due "December 2026": still open
    assert status_as_of(r, "2027-01-01") == "closed"
    r = _row(bid_deadline=pd.Timestamp("2026-12-01"), bid_deadline_precision="day")
    assert status_as_of(r, "2026-12-06") == "closed"


def test_days_to_deadline_uses_month_end():
    df = load_rounds().head(1).copy()
    df["bid_deadline"], df["bid_deadline_precision"] = pd.Timestamp("2026-12-01"), "month"
    assert with_status(df, "2026-12-06")["days_to_deadline"].iloc[0] == 25


def test_zero_awards_is_closed_not_awarded():
    r = _row(status_reported="closed", bid_deadline=pd.Timestamp("2026-03-03"), bid_deadline_precision="day",
             award_date=pd.Timestamp("2026-03-04"), blocks_awarded=0.0)
    assert status_as_of(r, "2026-12-06") == "closed"
    r["blocks_awarded"] = 3.0
    assert status_as_of(r, "2026-12-06") == "awarded"


def test_no_bid_sale_not_flagged_for_review():
    s = with_status(load_rounds(), "2026-12-06").set_index("round_id")
    assert s.loc["USA-BBC1", "status"] == "closed"            # Cook Inlet sale: no bids
    assert not s.loc["USA-BBC1", "needs_review"]


def test_ics_lines_are_folded():
    long = "SUMMARY:" + "Bid deadline: " + "é" * 80
    folded = ics_fold(long)
    assert all(len(x.encode()) <= 75 for x in folded.split("\r\n"))
    assert folded.replace("\r\n ", "") == long
    ics = to_ics(load_rounds())
    assert all(len(x.encode()) <= 75 for x in ics.split("\r\n"))


def test_milestone_uids_are_stable():
    from bidrounds import pipeline
    ms = pd.DataFrame({"round_id": ["X-1", "X-1"], "round_name": ["R", "R"], "country": ["C", "C"],
                       "owner": ["a", "a"], "milestone": ["Submit bid", "Management approval"],
                       "date": pd.to_datetime(["2027-02-01", "2027-01-11"])})
    a = pipeline.milestones_ics(ms)
    b = pipeline.milestones_ics(ms.iloc[::-1])
    uids = lambda t: sorted(x for x in t.split("\r\n") if x.startswith("UID:"))
    assert uids(a) == uids(b)
    assert "UID:X-1-submit-bid@licensing-rounds-tracker" in a


def test_ogc_item_with_slash_in_id():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from bidrounds.cli import create_service
    c = TestClient(create_service())
    r = c.get("/collections/licensing_blocks/items/" + urllib.parse.quote("NOR-APA2025:1/2", safe=""))
    assert r.status_code == 200
    assert r.json()["id"] == "NOR-APA2025:1/2"


def test_quality_gate_rejects_self_intersecting_ring():
    pytest.importorskip("geopandas")
    from bidrounds.pdfblocks import polygons, quality_gate
    bowtie = {"B1": [(0, 0), (1, 1), (1, 0), (0, 1)], "B2": [(0, 0), (1, 0), (1, 1), (0, 1)]}
    g, why = quality_gate(polygons(bowtie), {})
    assert list(g.block_id) == ["B2"]
    assert any("B1" in w and "self-intersecting" in w for w in why)


def test_shipped_block_files_are_valid():
    gpd = pytest.importorskip("geopandas")
    from bidrounds.blocks import load_round_blocks
    g = load_round_blocks()
    assert len(g) and g.is_valid.all()


def test_unchanged_fetch_does_not_rewrite(tmp_path):
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import box
    from bidrounds.blocks import _write_if_changed
    g = gpd.GeoDataFrame({"block_id": ["A"], "retrieved": ["2026-12-01"]}, geometry=[box(0, 0, 1, 1)],
                         crs="EPSG:4326")
    p = tmp_path / "X.geojson"
    assert _write_if_changed(g, p)
    g["retrieved"] = "2026-12-08"
    assert not _write_if_changed(g, p)                          # only the date moved
    assert '"2026-12-01"' in p.read_text()
    g["geometry"] = [box(0, 0, 2, 1)]
    assert _write_if_changed(g, p)


def test_repair_keeps_polygons():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Polygon
    from bidrounds.blocks import _valid_polygons
    bowtie = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])
    fixed = _valid_polygons(gpd.GeoSeries([bowtie])).iloc[0]
    assert fixed.is_valid and fixed.geom_type in ("Polygon", "MultiPolygon")


def test_coverage_counts_hatched_countries():
    from bidrounds.countries import _outlines, coverage, load_countries
    c = load_countries()
    cov = coverage(c, load_rounds())
    on_map = set(_outlines())
    verified = set(c.loc[c.acreage_system != "not yet verified", "iso3"])
    assert cov["countries_not_verified"] == len(on_map - verified)
    assert cov["countries_verified_on_map"] + cov["countries_not_verified"] == cov["countries_on_map"]


def test_webmap_escapes_script_end():
    from bidrounds.webmap import build_webmap
    df = with_status(load_rounds(), "2026-12-06")
    df.loc[df.index[0], "notes"] = "bad </script><script>alert(1)</script>"
    page = build_webmap(df)
    assert "</script><script>alert(1)" not in page


def test_entry_terms_need_content(monkeypatch):
    from bidrounds import smallco
    rid = with_status(load_rounds(), "2026-12-06").query("status == 'open'").round_id.iloc[0]
    monkeypatch.setattr(smallco, "load_entry_terms",
                        lambda: pd.DataFrame({"round_id": [rid], "data_package_cost": [""]}))
    t = smallco.shortlist(load_rounds(), "2026-12-06")
    assert "entry terms recorded" not in t.set_index("round_id").loc[rid, "why"]


def test_webmap_split_blocks(tmp_path):
    pytest.importorskip("geopandas")
    from bidrounds.blocks import load_round_blocks
    from bidrounds.webmap import build_webmap
    s = with_status(load_rounds(), "2026-12-06")
    b = load_round_blocks(rounds=s)
    page = build_webmap(s, b, split_dir=tmp_path / "blocks")
    files = sorted(p.stem for p in (tmp_path / "blocks").glob("*.json"))
    assert files == sorted(b.round_id.unique())
    assert sum(len(json.loads(p.read_text())["features"]) for p in (tmp_path / "blocks").glob("*.json")) == len(b)
    assert '"NOR-APA2025": {"n":' in page                   # index embedded, outlines not
    assert len(page) < len(build_webmap(s, b)) / 2


def test_float_noise_is_not_a_change(tmp_path):
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import box
    from bidrounds.blocks import _write_if_changed
    g = gpd.GeoDataFrame({"block_id": ["A"], "area_km2": [3776.5356891866968]}, geometry=[box(0, 0, 1, 1)],
                         crs="EPSG:4326")
    p = tmp_path / "X.geojson"
    _write_if_changed(g, p)
    g["area_km2"] = 3776.5356891866923
    assert not _write_if_changed(g, p)


def test_disabled_feed_is_reported_not_fetched(monkeypatch, tmp_path):
    pytest.importorskip("geopandas")
    from bidrounds import blocks
    monkeypatch.setattr(blocks, "_feeds", lambda: [{"round_id": "X", "url": "https://example.org", "disabled": "why"}])
    rep = blocks.fetch_blocks(tmp_path, opener=lambda u: pytest.fail("no download"))
    assert rep.error.iloc[0] == "disabled: why" and not list(tmp_path.iterdir())


def test_country_procedure_columns_and_checks():
    from bidrounds.countries import PROCEDURE_COLUMNS, load_countries, validate_countries
    c = load_countries()
    assert all(col in c for col in PROCEDURE_COLUMNS)
    assert validate_countries(c) == []
    bad = c.copy()
    i = bad.index[bad.acreage_system != "not yet verified"][0]
    bad.loc[i, ["application_timing", "timing_source_url", "procedure_official_url"]] = ["any time", "", ""]
    assert any("application_timing needs a source" in x for x in validate_countries(bad))


def test_urgency_order():
    from bidrounds.status import urgency
    u = urgency(load_rounds(), "2026-12-06")
    assert list(u.urgency_rank) == list(range(1, len(u) + 1))
    dated = u[(u.status == "open") & u.days_to_deadline.notna()]
    assert list(dated.days_to_deadline) == sorted(dated.days_to_deadline)
    assert dated.urgency_rank.max() < u[u.status == "announced"].urgency_rank.min()
    assert u[u.status == "announced"].urgency_rank.max() < u[u.status == "closed"].urgency_rank.min()


def test_dashboard_and_map_list_by_urgency():
    from bidrounds.dashboard import build_html
    from bidrounds.webmap import build_webmap
    assert 'sortKey = "urgency_rank"' in build_html(load_rounds(), "2026-12-06")
    assert 'id="nextlist"' in build_webmap(with_status(load_rounds(), "2026-12-06"))


def test_probe_lists_service_layers_and_wfs_types():
    from bidrounds.blocks import probe
    pages = {
        "https://x/arcgis/rest/services/S/MapServer?f=json":
            {"layers": [{"id": 0, "name": "Wells", "geometryType": "esriGeometryPoint"},
                        {"id": 1, "name": "Group", "subLayerIds": [2]}]},
        "https://x/arcgis/rest/services/S/MapServer/0/query?where=1%3D1&returnCountOnly=true&f=json": {"count": 12},
        "https://x/arcgis/rest/services/S/MapServer/0?f=json": {"fields": [{"name": "WELL_NAME"}, {"name": "STATUS"}]},
    }
    out = probe("https://x/arcgis/rest/services/S/MapServer", opener=lambda u: json.dumps(pages[u]).encode())
    assert "layer 0: Wells | esriGeometryPoint | count 12 | fields: WELL_NAME, STATUS" in out
    assert "layer 1: Group | table | group" in out or "layer 1: Group" in out
    xml = b"<wfs:FeatureType><wfs:Name>BD_ANP:POCOS</wfs:Name><wfs:Title>Pocos</wfs:Title></wfs:FeatureType>"
    out = probe("https://g/ows?service=WFS&request=GetCapabilities", opener=lambda u: xml)
    assert "BD_ANP:POCOS | Pocos" in out


def test_visit_counter_only_when_configured(monkeypatch):
    import bidrounds.webmap as W
    from bidrounds import load_rounds
    df = load_rounds()
    monkeypatch.setattr(W, "visit_counter", lambda: "")
    assert "goatcounter" not in W.build_webmap(df)
    monkeypatch.setattr(W, "visit_counter", lambda: "lrt-test")
    page = W.build_webmap(df)
    assert 'data-goatcounter="https://lrt-test.goatcounter.com/count"' in page
    assert "goatcounter" not in W.build_webmap(df, site_url=None)      # offline copies never count
