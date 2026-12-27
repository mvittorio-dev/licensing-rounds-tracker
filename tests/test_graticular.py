import pytest

from bidrounds.graticular import area_outline, block_cell, parse_numbers, sheet_bounds

gpd = pytest.importorskip("geopandas")

# Block lists as printed in the WA gazette for Petroleum Acreage Release 1 of 2026
# (L26-2 as varied by the notice of 9 Dec 2026: one block, 6607).
WA = {"L26-1": {"SH50": "6822-6823 6894-6895 6966 7038"},
      "L26-2": {"SH50": "6607"},
      "L26-3": {"SH50": "7392-7395 7465-7467 7537-7539 7610-7611 7682-7683"},
      "L26-6": {"SE51": "6774-6775 6845-6847 6917-6918 6988-6990 7060-7062"}}


def test_sheet_bounds():
    assert sheet_bounds("SE53") == (132, -20, 138, -16)
    assert sheet_bounds("SH50") == (114, -32, 120, -28)
    with pytest.raises(ValueError):
        sheet_bounds("NE53")


def test_parse_numbers():
    assert parse_numbers("14, 15, 161 part, 6822-6824") == ([14, 15, 6822, 6823, 6824], [161])


def test_first_block_is_north_west_corner():
    assert block_cell("SE53", 1) == (132, -16 - 5 / 60, 132 + 5 / 60, -16)
    assert block_cell("SE53", 3456)[1] == -20
    with pytest.raises(ValueError):
        block_cell("SE53", 3457)


def test_wa_numbering_matches_official_outlines():
    """Same cells as the WA SLIP release-area polygons (shipped official GIS)."""
    from bidrounds.blocks import load_round_blocks
    off = load_round_blocks().query("round_id == 'AUS-WA2026'").set_index("block_id")
    for name, sheets in WA.items():
        geom, n, _ = area_outline(sheets, first_number=5001)
        assert n == int(off.loc[name, "graticular_blocks"])
        o = off.loc[name].geometry
        # The SLIP polygons sit about 150 m north-east of the gazette grid (same shift for every
        # area). For a one-block area that alone drops the overlap to ~0.94, so there the test
        # checks the same cell instead: centres within 0.003 degrees and areas within 3 %.
        iou = geom.intersection(o).area / geom.union(o).area
        same_cell = (geom.centroid.distance(o.centroid) < 0.003 and abs(geom.area / o.area - 1) < 0.03)
        assert iou > 0.95 or (n == 1 and same_cell), name


def test_nt_release_area_is_one_contiguous_area():
    from bidrounds.blocks import _feeds
    feed = next(f for f in _feeds() if f["round_id"] == "AUS-NT2026")
    geom, n, parts = area_outline(feed["areas"]["EPNT26-1"], feed["first_number"])
    assert n == 46 and len(parts) == 4                       # "46 full and 4-part blocks"
    assert geom.geom_type == "Polygon"                       # SD53 and SE53 join edge to edge
    assert 132 < geom.bounds[0] and geom.bounds[2] < 138


def test_graticular_feed_builds_without_download():
    from bidrounds.blocks import _feeds, fetch_feed
    feed = next(f for f in _feeds() if f["round_id"] == "AUS-NT2026")
    g = fetch_feed(feed, opener=lambda url: pytest.fail("no download expected"))
    assert list(g.block_id) == ["EPNT26-1"]
    assert g.geometry_source.iloc[0] == "pdf_coordinates"
    assert "SE53 161" in g.accuracy_note.iloc[0]
