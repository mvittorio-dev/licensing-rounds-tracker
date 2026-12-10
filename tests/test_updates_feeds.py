import xml.dom.minidom

from bidrounds import load_rounds, with_status
from bidrounds.feeds import deadlines_ics, rss
from bidrounds.update_checks import add_to_changelog, changelog_section, compare, today_notes


def test_compare_blocks_big_drops_and_emptied_layers():
    old = {"a": {"n": 1000, "title": "A"}, "b": {"n": 100, "title": "B"}, "c": {"n": 10, "title": "C"},
           "d": {"n": 500, "title": "D"}}
    new = {"a": {"n": 900, "title": "A"}, "b": {"n": 70, "title": "B"}, "c": {"n": 2, "title": "C"},
           "e": {"n": 5, "title": "E"}}
    problems, changes = compare(old, new)
    assert any("`b` dropped" in p for p in problems)          # 30 % drop on a layer with >= 50 features
    assert any("`d` had 500" in p for p in problems)          # layer vanished
    assert not any("`a`" in p or "`c`" in p for p in problems)  # 10 % drop; small layer
    assert any(c.startswith("New: E") for c in changes)


def test_changelog_newest_first(tmp_path):
    p = tmp_path / "CHANGELOG.md"
    add_to_changelog(p, changelog_section("x", ["one"], "2026-12-01"))
    add_to_changelog(p, changelog_section("y", ["two"], "2026-12-08"))
    t = p.read_text()
    assert t.index("2026-12-08") < t.index("2026-12-01")
    assert "two" in today_notes(p, "2026-12-08") and "one" not in today_notes(p, "2026-12-08")


def test_feeds_are_valid():
    d = with_status(load_rounds(), "2026-12-09")
    x = rss(d, "2026-12-09")
    xml.dom.minidom.parseString(x)
    assert x.count("<item>") == min(100, len(d))
    ics = deadlines_ics(d, "2026-12-09")
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.rstrip().endswith("END:VCALENDAR")
    assert "X-WR-CALNAME" in ics
