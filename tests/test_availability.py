from bidrounds import load_rounds
from bidrounds.availability import REASONS, load_availability, outline_status


def test_every_round_has_an_availability_row_with_known_reason():
    r = load_rounds()
    av = load_availability()
    assert set(av.round_id) == set(r.round_id)
    assert set(av.reason_code) - {""} <= set(REASONS)


def test_found_outlines_override_the_recorded_reason():
    import geopandas as gpd
    from shapely.geometry import box
    r = load_rounds()
    rid = load_availability().query("reason_code == 'paid_data_package'").round_id.iloc[0]
    blocks = gpd.GeoDataFrame({"round_id": [rid], "block_id": ["X"], "geometry_source": ["official_gis"]},
                              geometry=[box(0, 0, 1, 1)], crs=4326)
    row = outline_status(r, blocks).set_index("round_id").loc[rid]
    assert row.outline_status == "official_gis" and row.n_blocks == 1 and row.reason == ""


def test_small_company_shortlist_ranks_live_rounds_with_reasons():
    from bidrounds.smallco import shortlist
    t = shortlist(load_rounds(), "2026-12-05")
    assert len(t) and t["access_score"].between(0, 100).all()
    assert t["access_score"].is_monotonic_decreasing
    assert (t["why"].str.len() > 0).all()


def test_reported_award_without_date_stays_awarded():
    from bidrounds import with_status
    r = with_status(load_rounds(), "2026-12-05").set_index("round_id")
    assert r.loc["IDN-2025-III", "status"] == "awarded"
