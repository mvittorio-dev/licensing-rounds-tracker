import pytest

gpd = pytest.importorskip("geopandas")

from bidrounds.mapdigitise import fit_affine, from_feed  # noqa: E402


def _feed(**kw):
    # a made-up 1000 x 800 px map: 0.01 degree per pixel, top-left at 5E, 6N
    px = lambda lon, lat: [(lon - 5) / 0.01, (6 - lat) / 0.01]
    cps = [px(*c) + list(c) for c in [(5, 6), (13, 6), (5, 0), (13, 0), (9, 3)]]
    f = {"round_id": "TEST", "type": "map_digitised", "url": "https://example.org/map.jpg",
         "control_points": cps, "trace_error_px": 2,
         "areas": {"B1": [px(6, 5), px(7, 5), px(7, 4), px(6, 4)]}}
    return f | kw


def test_affine_fit_recovers_coordinates():
    m, resid = fit_affine(_feed()["control_points"])
    assert resid.max() < 1e-6
    assert m[0, 0] == pytest.approx(0.01) and m[1, 1] == pytest.approx(-0.01)


def test_traced_block_lands_where_drawn_with_error_estimate():
    g = from_feed(_feed())
    assert list(g.block_id) == ["B1"]
    assert g.geometry.iloc[0].bounds == pytest.approx((6, 4, 7, 5))
    assert 1.5 < g.error_km.iloc[0] < 3                # 2 px x ~1.1 km per px
    assert "Approximate" in g.accuracy_note.iloc[0]


def test_needs_four_control_points():
    f = _feed()
    f["control_points"] = f["control_points"][:3]
    g = from_feed(f)
    assert g.empty and "4 control points" in g.attrs["rejected"][0]


def test_bad_fit_is_rejected():
    f = _feed()
    f["control_points"][4][2] += 0.3                    # one control point 33 km off
    assert from_feed(f).empty


def test_area_check_against_published_value():
    assert from_feed(_feed(expected_area_km2={"B1": 12300})).empty is False
    g = from_feed(_feed(expected_area_km2={"B1": 20000}))
    assert g.empty and "B1" in g.attrs["rejected"][0]


def test_fetch_feed_marks_source():
    from bidrounds.blocks import fetch_feed
    g = fetch_feed(_feed(), opener=lambda u: pytest.fail("no download"))
    assert g.geometry_source.iloc[0] == "map_digitised" and g.error_km.iloc[0] > 0
