import json

import pandas as pd
import pytest

from bidrounds import load_rounds, with_status
from bidrounds import pipeline
from bidrounds.changes import diff, to_markdown
from bidrounds.connectors.generic import RestPusher, export_package
from bidrounds.screening import score, weight_sensitivity

AS_OF = "2026-12-05"


@pytest.fixture
def rounds():
    return with_status(load_rounds(), AS_OF)


def test_screening_ranks_and_flips_direction():
    df = pd.DataFrame({"id": ["a", "b", "c"], "good": [1.0, 0.5, 0.0], "bad": [0.0, 0.5, 1.0]})
    crit = {"good": ("max", 0.5), "bad": ("min", 0.5)}
    r = score(df, crit)
    assert list(r["id"]) == ["a", "b", "c"] and r["score"].iloc[0] == pytest.approx(1.0)
    p = weight_sensitivity(df, crit, top_k=1, n=200)
    assert p.loc[0] == pytest.approx(1.0)
    with pytest.raises(KeyError):
        score(df, {"missing": ("max", 1.0)})


def test_milestones_count_back_from_deadline(rounds):
    tr = pipeline.upsert(pipeline.load("does-not-exist.csv"), "BGD-OBR2026", stage="screening", owner="me")
    ms = pipeline.milestones(rounds, tr)
    submit = ms[ms.milestone == "Submit bid"].date.iloc[0]
    assert submit == pd.Timestamp("2027-03-31")
    assert ms.date.min() == pd.Timestamp("2027-03-31") - pd.Timedelta(days=90)
    assert "BEGIN:VEVENT" in pipeline.milestones_ics(ms)
    with pytest.raises(ValueError):
        pipeline.upsert(tr, "BGD-OBR2026", stage="nonsense")


def test_month_precision_deadlines_get_no_milestones(rounds):
    tr = pipeline.upsert(pipeline.load("none.csv"), "MYS-MBR2026", stage="watching")
    assert pipeline.milestones(rounds, tr).empty


def test_diff_finds_moved_deadline_and_new_round():
    new = load_rounds()
    old = new.copy()
    old.loc[old.round_id == "BGD-OBR2026", "bid_deadline"] = pd.Timestamp("2026-12-31")
    old = old[old.round_id != "CMR-LR2026"]
    d = diff(old, new)
    assert set(d.change) == {"changed", "added"}
    assert "2027-03-31" in to_markdown(d)


def test_connector_package_and_dry_run(tmp_path, rounds, capsys):
    out = export_package(tmp_path / "pkg", {"rounds": rounds})
    meta = json.loads((out / "metadata.json").read_text())
    assert meta["files"][0]["rows"] == len(rounds) and (out / "rounds.csv").exists()
    p = RestPusher(url="https://example.invalid/ingest", field_map={"round_id": "id", "country": "country"})
    batches = p.payloads(rounds)
    assert set(batches[0][0]) == {"id", "country"}
    assert p.push(rounds) == [] and "dry run" in capsys.readouterr().out


def test_connector_send_uses_token(monkeypatch, rounds):
    sent = []
    p = RestPusher(url="https://example.invalid/ingest", field_map={"round_id": "id"}, dry_run=False, batch_size=10)
    with pytest.raises(RuntimeError):
        p.push(rounds, sender=sent.append)
    monkeypatch.setenv("CONNECTOR_TOKEN", "t")
    codes = p.push(rounds, sender=lambda req: sent.append(req) or 200)
    assert codes == [200] * -(-len(rounds) // 10) and sent[-1].get_header("Authorization") == "Bearer t"


def test_blocks_area_distance_and_rest_paging():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Point
    from bidrounds import blocks as B
    blk = B.demo_blocks(n_side=2)
    assert len(blk) == 4 and blk.area_km2.between(800, 2000).all()   # 0.5 x 0.25 deg near 58N
    infra = gpd.GeoDataFrame(geometry=[Point(3.1, 58.1)], crs="EPSG:4326")
    d = B.distance_km(blk, infra, "d")
    assert d.loc[d.block_id == "D00", "d"].iloc[0] == 0
    pages = [{"features": [blk.iloc[[0]].__geo_interface__["features"][0]], "exceededTransferLimit": True},
             {"features": [blk.iloc[[1]].__geo_interface__["features"][0]], "exceededTransferLimit": False}]
    calls = []
    got = B.arcgis_rest_query("https://x.invalid/MapServer/802", page_size=1,
                              opener=lambda url: calls.append(url) or json.dumps(pages[len(calls) - 1]).encode())
    assert len(got) == 2 and "resultOffset=1" in calls[1]


def test_shipped_blocks_match_round_records(rounds):
    from bidrounds.gis_layers import block_features
    fc = block_features(rounds)
    per_round = pd.Series([f["properties"]["round_id"] for f in fc["features"]]).value_counts()
    recorded = rounds.set_index("round_id")["blocks_awarded"]
    for rid, n in per_round.items():          # BOEM "received bids" layers vs the sale results
        if rid.startswith("USA-BBG"):
            assert n == recorded[rid], rid
    assert per_round["AUS-OTWAY2025"] == 5    # NOPTA 2025 release areas
    f = fc["features"][0]
    assert f["geometry"]["type"] in ("Polygon", "MultiPolygon")
    assert {"block_id", "source_layer", "retrieved", "round_name", "source_url"} <= set(f["properties"])


def test_webmap_embeds_rounds_and_blocks(rounds):
    pytest.importorskip("geopandas")
    from bidrounds.blocks import load_round_blocks
    from bidrounds.webmap import build_webmap
    html = build_webmap(rounds, load_round_blocks(rounds=rounds), block_zoom=6)
    assert "BLOCK_ZOOM = 6" in html and "USA-BBG1" in html and "L.geoJSON" in html
    assert "__" + "ROUNDS__" not in html


def test_pdf_coordinate_parser():
    pytest.importorskip("geopandas")
    from bidrounds.pdfblocks import parse_blocks, polygons
    text = """Block A-1
1  33°10'00"N  34°20'00"E
2  33°10'00"N  34°40'00"E
3. 32°50'00"N  34°40'00"E
P4 32°50.000'N  34°20.000'E
Block B-2 N 33 10 00 E 34 40 00
N 33 10 00 E 35 00 00
S 02 30 15.5 W 045 10 00
Block C-3
1  33°00'00"N  35°00'00"E
"""
    b = parse_blocks(text, r"Block\s+([A-Z]-\d)")
    assert b["A-1"][0] == pytest.approx((34 + 20 / 60, 33 + 10 / 60))
    assert b["B-2"][2] == pytest.approx((-(45 + 10 / 60), -(2 + 30 / 60 + 15.5 / 3600)))
    g = polygons(b)
    assert list(g.block_id) == ["A-1", "B-2"] and g.attrs["skipped"] == ["C-3"]
    assert g.iloc[0].geometry.bounds == pytest.approx((34 + 1 / 3, 32 + 5 / 6, 34 + 2 / 3, 33 + 1 / 6))


def test_projected_coordinates_are_reprojected():
    pytest.importorskip("geopandas")
    from bidrounds.pdfblocks import parse_blocks, polygons
    text = "Block 7\n1 500000 6600000\n2 510000 6600000\n3 510000 6590000\n"
    g = polygons(parse_blocks(text, r"Block\s+(\d+)", "projected", "x_y"), "EPSG:32631")
    lon, lat = g.iloc[0].geometry.exterior.coords[0]
    assert 2.9 < lon < 3.1 and 59.4 < lat < 59.6


def test_screening_rejects_unusable_weights():
    import pandas as pd
    import pytest
    from bidrounds.screening import score, weight_sensitivity
    df = pd.DataFrame({"a": [1, 2, 3], "b": [3, 2, 1]})
    with pytest.raises(ValueError):
        score(df, {"a": ("max", 0)})
    with pytest.raises(ValueError):
        score(df, {"a": ("max", -1), "b": ("min", 2)})
    with pytest.raises(ValueError):
        score(df, {"a": ("up", 1)})
    with pytest.raises(ValueError):
        weight_sensitivity(df, {"a": ("max", 1), "b": ("min", 0)})
    assert score(df, {"a": ("max", 1), "b": ("min", 0)})["rank"].tolist() == [1, 2, 3]
