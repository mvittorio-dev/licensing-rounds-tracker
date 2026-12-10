"""Safety checks for the weekly automatic updates, and the data changelog.

An automatic update goes live (is merged) only when the tests pass and nothing looks wrong:
no layer or round file that had data loses it, and none shrinks sharply. A sharp drop is more
often a source failing half-way, or changing its service, than real change, so it waits for a
person to look at it.
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib

MAX_DROP = 0.20     # a layer may lose at most this share of its features without review
MIN_N = 50          # below this many features, swings are normal and not checked


def layer_counts(index_path) -> dict:
    p = pathlib.Path(index_path)
    if not p.exists():
        return {}
    return {lid: {"n": e.get("n", 0), "title": e.get("title", lid)} for lid, e in json.loads(p.read_text()).items()}


def block_counts(blocks_dir) -> dict:
    out = {}
    for p in sorted(pathlib.Path(blocks_dir).glob("*.geojson")):
        try:
            out[p.stem] = {"n": len(json.loads(p.read_text()).get("features", [])), "title": p.stem}
        except ValueError:
            out[p.stem] = {"n": 0, "title": p.stem}
    return out


def compare(old: dict, new: dict, max_drop: float = MAX_DROP, min_n: int = MIN_N):
    """Returns (problems, changes): problems block an automatic merge; changes go in the changelog."""
    problems, changes = [], []
    for k in sorted(set(old) | set(new)):
        a, b = old.get(k, {}).get("n"), new.get(k, {}).get("n")
        title = (new.get(k) or old.get(k))["title"]
        if a == b:
            continue
        if a is None:
            changes.append(f"New: {title} (`{k}`), {b:,} features")
        elif b is None or b == 0:
            changes.append(f"Removed or empty: {title} (`{k}`), was {a:,}")
            if a:
                problems.append(f"`{k}` had {a:,} features and now has none")
        else:
            d = b - a
            changes.append(f"{title} (`{k}`): {a:,} to {b:,} ({'+' if d > 0 else ''}{d:,})")
            if a >= min_n and d < 0 and -d / a > max_drop:
                problems.append(f"`{k}` dropped from {a:,} to {b:,} ({-d / a:.0%})")
    return problems, changes


def changelog_section(what: str, changes: list, day: str | None = None) -> str:
    day = day or _dt.date.today().isoformat()
    body = "\n".join(f"- {c}" for c in changes) if changes else "- No changes."
    return f"### {day}: {what}\n\n{body}\n"


def add_to_changelog(path, section: str) -> None:
    """Newest first, under the file's heading."""
    p = pathlib.Path(path)
    head = "# Data changelog\n\nWhat each automatic update changed. Releases carry the same notes.\n\n"
    old = p.read_text(encoding="utf-8") if p.exists() else head
    rest = old[len(head):] if old.startswith(head) else old
    p.write_text(head + section + "\n" + rest, encoding="utf-8")


def today_notes(path, day: str | None = None) -> str:
    """The changelog sections dated today (both weekly jobs may add one)."""
    day = day or _dt.date.today().isoformat()
    p = pathlib.Path(path)
    if not p.exists():
        return ""
    parts = p.read_text(encoding="utf-8").split("\n### ")
    return "\n".join("### " + s.strip() + "\n" for s in parts[1:] if s.startswith(day))


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="check an automatic update before it goes live")
    ap.add_argument("kind", choices=["layers", "blocks"])
    ap.add_argument("--old", required=True, help="JSON of counts before the update (see --snapshot)")
    ap.add_argument("--snapshot", action="store_true", help="write the current counts to --old and stop")
    ap.add_argument("--changelog", default="docs/CHANGELOG-data.md")
    ap.add_argument("--report", default="check_report.md")
    a = ap.parse_args(argv)
    current = layer_counts("layers/INDEX.json") if a.kind == "layers" else block_counts("src/bidrounds/data/blocks")
    if a.snapshot:
        pathlib.Path(a.old).write_text(json.dumps(current))
        return 0
    old = json.loads(pathlib.Path(a.old).read_text())
    problems, changes = compare(old, current)
    what = "licences, wells, pipelines, facilities and fields" if a.kind == "layers" else "round block outlines"
    if changes:
        add_to_changelog(a.changelog, changelog_section(what, changes))
    lines = ["**Safety checks: " + ("passed**" if not problems else "need a person to look**")]
    lines += [f"- {p}" for p in problems]
    lines += ["", "Changes:"] + [f"- {c}" for c in changes or ["none"]]
    pathlib.Path(a.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
