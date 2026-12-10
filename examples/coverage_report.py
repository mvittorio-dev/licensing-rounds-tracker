"""Coverage report: world and regional maps, completeness charts, and the README summary.

    python examples/coverage_report.py            # figures in docs/figures, docs/COVERAGE.md, README block
    python examples/coverage_report.py --quick    # same, into a temp folder (CI)
    python examples/coverage_report.py --as-of 2026-12-05   # status as of a given day (default: today)

Every country on the map is shown. Countries not yet checked against an official or
reputable source are hatched as "not yet verified", so a blank area is never mistaken for
"no licensing".
"""
import datetime
import pathlib
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from bidrounds import load_rounds, with_status
from bidrounds.countries import SYSTEM_COLORS, coverage, load_countries
from bidrounds.maps import world_map

quick = "--quick" in sys.argv
ROOT = pathlib.Path(__file__).resolve().parents[1]
FIG = pathlib.Path(tempfile.mkdtemp()) if quick else ROOT / "docs" / "figures"
DOCS = FIG if quick else ROOT / "docs"
AS_OF = (sys.argv[sys.argv.index("--as-of") + 1] if "--as-of" in sys.argv
         else datetime.date.today().isoformat())

rounds = with_status(load_rounds(), AS_OF)

# Subscribable feeds served by GitHub Pages: docs/feed.xml (RSS) and docs/deadlines.ics (calendar)
from bidrounds.feeds import write_feeds
write_feeds(rounds, AS_OF, ROOT / "docs" if "ROOT" in globals() else pathlib.Path(__file__).resolve().parents[1] / "docs")
countries = load_countries()
cov = coverage(countries, rounds)
stamp = f"Data checked up to {cov['last_verified']}"

REGIONS = {
    "world": ((-180, 180, -58, 84), (13, 7.4), "All countries"),
    "europe": ((-25, 45, 34, 72), (10, 8.2), "Europe"),
    "africa_mideast": ((-20, 65, -36, 40), (10, 8.6), "Africa and the Middle East"),
    "americas": ((-170, -30, -56, 75), (9, 9.5), "The Americas"),
    "asia_pacific": ((60, 180, -48, 56), (11, 7.4), "Asia and the Pacific"),
}
for key, (extent, size, label) in REGIONS.items():
    if quick and key != "world":
        continue
    world_map(rounds, FIG / f"coverage_{key}.png", countries=countries, extent=extent, figsize=size,
              title=f"Licensing rounds 2025-2027 and how each country awards acreage: {label}",
              note=f"{stamp}. Hatched = not yet verified. Points = rounds (approximate area). Basemap: Natural Earth.")
    plt.close("all")

# Completeness charts
fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
sysc = pd.Series(cov["by_system"]).reindex([k for k in SYSTEM_COLORS if k in cov["by_system"]])
ax[0].barh(sysc.index[::-1], sysc.values[::-1], color=[SYSTEM_COLORS[k] for k in sysc.index[::-1]],
           edgecolor="#777", hatch=None)
ax[0].set_title("Countries by acreage system", fontsize=10); ax[0].set_xlabel("countries")
st = rounds["status"].value_counts().reindex(["announced", "open", "closed", "awarded", "cancelled"]).fillna(0)
ax[1].bar(st.index, st.values, color=["#7b4fc0", "#1b9e4b", "#d98a1c", "#4a5a80", "#999999"])
ax[1].set_title("Rounds by status (as of " + AS_OF + ")", fontsize=10); ax[1].set_ylabel("rounds")
src = pd.crosstab(rounds["country"].map(lambda c: c), rounds["source_type"]).sum()
ax[2].bar(["countries\nverified", "countries\nofficial source", "rounds\nofficial source", "rounds\ntrade press"],
          [cov["countries_verified"], cov["countries_official_source"], cov["rounds_official_source"],
           cov["rounds"] - cov["rounds_official_source"]], color=["#2b8cbe", "#08589e", "#41ab5d", "#c7e9c0"])
ax[2].set_title("How well it is sourced", fontsize=10); ax[2].tick_params(axis="x", labelsize=8)
for a in ax:
    a.grid(axis="x" if a is ax[0] else "y", alpha=0.3)
fig.suptitle(f"Coverage: {cov['countries_verified_on_map']} of {cov['countries_on_map']} mapped countries verified, "
             f"{cov['rounds']} rounds in {cov['countries_with_rounds']} countries. {stamp}.", fontsize=11)
fig.tight_layout(); fig.savefig(FIG / "coverage_charts.png", dpi=130); plt.close(fig)

# Per-country table
rows = ["| Country | How acreage is awarded | Rounds in the tracker | Source | Checked |", "|---|---|---|---|---|"]
for _, c in countries.sort_values("country").iterrows():
    src = f"[{c.source_type}]({c.source_url})" if c.source_url else "not yet verified"
    rows.append(f"| {c.country} | {c.acreage_system} | {c.round_ids.replace(';', ', ') or '-'} | {src} | {c.last_verified} |")
(DOCS / "COVERAGE.md").write_text(
    f"# Coverage by country\n\n{stamp}. {cov['countries_verified_on_map']} of the {cov['countries_on_map']} countries on "
    f"the map are verified, plus {cov['countries_verified_not_drawn']} too small to draw at this scale "
    f"({cov['countries_verified']} verified in all, {cov['countries_official_source']} from an official source); "
    f"{cov['rounds']} rounds are "
    f"recorded ({cov['rounds_official_source']} from official sources, the rest from trade press, marked "
    f"`secondary`).\n\nThe status column is a short summary; see `src/bidrounds/data/countries.csv` for the full "
    f"text and notes.\n\n" + "\n".join(rows) + "\n", encoding="utf-8")

# Block outlines: which rounds have them, and why the others do not
from bidrounds.availability import REASONS, outline_status
from bidrounds.blocks import load_round_blocks

av = outline_status(rounds, load_round_blocks(rounds=rounds)).merge(rounds[["round_id", "country", "round_name"]])
shown = av["outline_status"].isin(["official_gis", "pdf_coordinates", "map_digitised", "mixed"])
summary = av["outline_label"].value_counts()
orows = ["| Round | Country | Block outlines | Why not / notes | Open sources found |", "|---|---|---|---|---|"]
order = {k: i for i, k in enumerate(["official_gis", "mixed", "pdf_coordinates", "map_digitised", "pending_review", *REASONS, "not_checked"])}
for _, r in av.assign(o=av["outline_status"].map(order)).sort_values(["o", "country", "round_id"]).iterrows():
    links = " ".join(f"[{i + 1}]({u})" for i, u in enumerate(x for x in r.open_sources.split(" ; ") if x))
    label = r.outline_label + (f" ({r.n_blocks})" if r.n_blocks else "")
    why = (r.reason + " " + r.detail).strip().replace("|", "/")
    orows.append(f"| {r.round_name} (`{r.round_id}`) | {r.country} | {label} | {why} | {links} |")
(DOCS / "BLOCK_OUTLINES.md").write_text(
    "# Block outlines by round\n\n"
    f"{stamp}. For every round the tracker says whether block outlines are on the map and, if not, why not, "
    "together with the open sources that were found. When an official map, coordinate list or GIS file turns up, "
    "it is added as a feed in `src/bidrounds/data/block_feeds.json`; the update workflow opens a pull request, and "
    "once it is merged the round switches to *Shown* here and on the web map automatically.\n\n"
    "| Block outlines | Rounds |\n|---|---|\n" + "\n".join(f"| {k} | {v} |" for k, v in summary.items())
    + "\n\n**What the reasons mean**\n\n" + "\n".join(f"- **{lab}**: {txt}" for lab, txt in REASONS.values())
    + "\n\n" + "\n".join(orows) + "\n", encoding="utf-8")

# How to apply, country by country
arows = ["| Country | How acreage is awarded | When applications are possible | Official procedure | Secondary guide | Checked |",
         "|---|---|---|---|---|---|"]
def _cell(t):
    return str(t).replace("|", "/").replace("\n", " ")
napply = 0
for _, c in countries.sort_values("country").iterrows():
    off = f"[{_cell(c.procedure_official_title) or 'official page'}]({c.procedure_official_url})" if c.procedure_official_url else "not found"
    sec = f"[{_cell(c.procedure_secondary_title) or 'guide'}]({c.procedure_secondary_url}) (not official)" if c.procedure_secondary_url else ""
    when = _cell(c.application_timing) + (f" ([source]({c.timing_source_url}))" if c.timing_source_url else "")
    napply += bool(c.procedure_official_url)
    arows.append(f"| {c.country} | {c.acreage_system} | {when} | {off} | {sec} | {c.procedure_checked} |")
vrows = [f"- **{c.country}**: {_cell(c.how_to_verify)}" for _, c in countries.sort_values("country").iterrows()
         if c.how_to_verify]
CLOSED = ["moratorium / no new licences", "no upstream licensing", "not yet verified"]
crows = []
for _, c in countries[countries.acreage_system.isin(CLOSED) | (countries.current_situation != "")].sort_values("country").iterrows():
    if not (c.current_situation or c.remaining_routes or c.procedure_steps):
        continue
    src = c.situation_source_url or c.source_url
    crows.append(f"### {c.country} ({c.acreage_system})\n\n"
                 f"- **Situation now:** {_cell(c.current_situation) or 'not established'}"
                 + (f" ([source]({src}))" if src else "") + "\n"
                 f"- **Still possible:** {_cell(c.remaining_routes) or 'not established'}\n"
                 f"- **Steps:** {_cell(c.procedure_steps) or 'not established'}\n"
                 + (f"- **Official page:** [{_cell(c.procedure_official_title) or 'link'}]({c.procedure_official_url})\n"
                    if c.procedure_official_url else "- **Official page:** none found\n"))
(DOCS / "APPLYING.md").write_text(
    "# How to apply for a licence, country by country\n\n"
    "**Status of this table (6 Dec 2026): first pass.** The links were found by web search and chosen from the "
    "search results' titles and addresses; the pages themselves have not yet been read and checked. Treat every "
    "entry as a pointer to verify, not as a confirmed fact. All countries were searched; 'not found' means no page "
    "was found, not that none exists.\n\n"
    "Not official and not legal advice: read [BEFORE_YOU_APPLY.md](BEFORE_YOU_APPLY.md) first and confirm every "
    "detail with the licensing authority. *Official procedure* links go to a ministry, regulator, national oil "
    "company, official gazette or legislation portal; *secondary guide* links (law firms, trade press) are pointers "
    f"only. {napply} of {len(countries)} countries have an official procedure link; blank or 'not found' means none "
    "was found on the check date.\n\n" + "\n".join(arows)
    + "\n\n## Where new licences are not available, restricted or unclear\n\n"
    "For countries with a ban or moratorium, no upstream licensing, or no verified information: what the situation "
    "is now, what a company can still do, and the steps. Same first-pass caveat as above.\n\n"
    + "\n".join(crows)
    + "\n\n## What to verify, by country\n\n" + "\n".join(vrows) + "\n", encoding="utf-8")

# Licences, wells and pipelines: which countries are covered, from which official service
import json as _json

from bidrounds.layers import KINDS, _feeds

_idx_path = ROOT / "layers" / "INDEX.json"
lidx = _json.loads(_idx_path.read_text()) if _idx_path.exists() else {}
lrows = ["| Country | Layer | Kind | Features | Source (official service) | Retrieved |", "|---|---|---|---|---|---|"]
orows = ["| Region | Layer | Kind | Features | Countries (features) |", "|---|---|---|---|---|"]
for fd in sorted(_feeds(), key=lambda f: (f["country"], KINDS.index(f["kind"]), f["layer_id"])):
    e = lidx.get(fd["layer_id"])
    n = (f"{e['n']:,}" + (f" (+{e['without_geometry']:,} listed without a location)" if e.get("without_geometry") else "")
         if e else "not fetched yet")
    if fd.get("compiled"):
        cc = ", ".join(f"{k} {v:,}" for k, v in sorted((e or {}).get("countries", {}).items(), key=lambda kv: -kv[1])[:12])
        orows.append(f"| {fd['country']} | {_cell(fd['title'])} (`{fd['layer_id']}`) | {fd['kind']} | {n} | {cc}"
                     + (f" ... ({len(e['countries'])} in all)" if e and len(e["countries"]) > 12 else "")
                     + (f". {_cell(fd['note'])}" if fd.get("note") else "") + " |")
        continue
    if fd.get("note"):
        n += f". {_cell(fd['note'])}"
    lrows.append(f"| {fd['country']} | {_cell(fd['title'])} (`{fd['layer_id']}`) | {fd['kind']} | {n} | "
                 f"[{_cell(fd['source'])}]({fd['url']}) | {e['retrieved'] if e else ''} |")
def _iso_set(official):
    return sorted({c for e in lidx.values() if e.get("official", True) == official
                   for k in e.get("countries", {}) for c in k.split(";")})
lcountries, ccountries = _iso_set(True), _iso_set(False)
_compiled_n = {}
for e in lidx.values():
    if e.get("official", True) is False and not e.get("summary"):
        for k, v in e.get("countries", {}).items():
            for c in k.split(";"):
                _compiled_n[c] = _compiled_n.get(c, 0) + v

# Mediterranean and Adriatic: what is covered, per country, and what is missing (checked 8 Dec 2026)
from bidrounds.layers import coverage as _coverage

MED_NOTES = {
    "HRV": "Official national layers from the Croatian Hydrocarbon Agency (AZU), onshore and offshore: granted "
           "exploration areas, exploitation fields, open exploration areas, areas and fields in preparation, potential "
           "fields and the national well register (wells marked *Brisana*, deleted from the register, are left out). "
           "Offshore pipelines and platforms from EMODnet. Onshore pipelines: not covered.",
    "ITA": "Offshore only, from EMODnet. No official national GIS service was found (the Ministry's UNMIG publishes "
           "maps and lists as PDF and web pages), so onshore permits, concessions and wells are not covered and no "
           "pipelines are on file.",
    "MLT": "Offshore, from EMODnet.",
    "GRC": "EMODnet has wells only. Greece's active offshore leases (Ionian Sea, south and west of Crete, Peloponnese) "
           "are **not** on the map: HEREMA publishes them as maps, not as an open GIS service.",
    "CYP": "Offshore licences and wells from EMODnet.",
    "ESP": "From EMODnet (offshore, Mediterranean and Atlantic together). The national hydrocarbon permits and wells "
           "service of the Ministry (MITECO) was not found as an open GIS service.",
    "FRA": "From EMODnet (offshore, Mediterranean and Atlantic together).",
    "MNE": "EMODnet has a few wells only; no licence layer.",
    "SVN": "Not covered: no open layer found.",
    "ALB": "Not covered: no open layer found.",
    "BIH": "Not covered: no open layer found.",
    "TUR": "Not covered: licences are published in the Official Gazette, not as an open GIS layer.",
    "EGY": "Not covered: block maps are on the Egypt Upstream Gateway, which needs registration.",
    "ISR": "Not covered here: no open layer configured.",
    "LBN": "Not covered: no open layer found.",
    "LBY": "EMODnet has one installation only.",
    "TUN": "Not covered: no open layer found.",
    "DZA": "Not covered: no open layer found.",
    "MAR": "Not covered: no open layer found.",
    "SYR": "Not covered: no open layer found.",
}
_cov = _coverage(lidx) if lidx else None
mrows = ["| Country | Licences | Wells | Pipelines | Facilities | Fields | What is covered and what is missing |",
         "|---|---|---|---|---|---|---|"]
for iso, note in MED_NOTES.items():
    r = _cov.loc[iso] if _cov is not None and iso in _cov.index else None
    nums = " | ".join(f"{int(r[k]):,}" if r is not None else "0" for k in KINDS)
    extra = (f" Compiled OGIM data on file (not official): {_compiled_n[iso]:,} features." if iso in _compiled_n else "")
    mrows.append(f"| {iso} | {nums} | {note}{extra} |")
# Where two countries' licence areas overlap (published by different authorities)
from bidrounds.layers import boundary_conflicts as _bc
_conf = _bc(ROOT / "layers") if lidx else None
conflict_section = (
    "\n## Boundary consistency between countries\n\n"
    "Every outline is drawn exactly as its source publishes it (no simplification). Licence areas of two "
    "countries, from different authorities, should not overlap; where they do, the sources locate the "
    "shared boundary differently (for example from different charts or datums, as with the 1968 "
    "Italy-Yugoslavia continental shelf line, whose coordinates Italy and Croatia restated in WGS 84 in 2005). "
    "The tracker does not move either outline: check the boundary treaty or ask the regulators. Overlaps of "
    "0.05 km2 or more:\n\n"
    + ("| Country | Licence | Layer | Country | Licence | Layer | Overlap km2 |\n|---|---|---|---|---|---|---|\n"
       + "\n".join(f"| {r.country_a} | {r.feature_a} | {r.layer_a} | {r.country_b} | {r.feature_b} | {r.layer_b} | {r.overlap_km2} |"
                    for r in _conf.itertuples()) + "\n"
       if _conf is not None and len(_conf) else "None found.\n"))
med_section = (
    "\n## Mediterranean and Adriatic: completeness by country\n\n"
    "Checked on 8 Dec 2026. Counts are features on file per country in all layers together. A zero means the layer "
    "is missing here, not that the country has none. For anything not covered, use the regulator's own maps and "
    "registers listed in [APPLYING.md](APPLYING.md) before relying on the map.\n\n" + "\n".join(mrows) + "\n")
REGION_NOTES = [
    ("Middle East", "No regulator in the region was found publishing licences, wells or pipelines as an open GIS "
     "service, so only compiled OGIM data is shown: fields for most producing countries, pipelines, and facilities "
     "(platforms, plants, LNG, refineries, terminals). OGIM has wells only for Saudi Arabia and the UAE and almost no "
     "licence blocks (5, on borders) in the region. OpenStreetMap adds community-mapped pipelines and wells "
     "for every country of the region, and Global Energy Monitor adds fields (374), oil and gas trunk pipelines and "
     "LNG terminals with status and owners; no open source for licence blocks was found."),
    ("China", "No open official layer exists: the Ministry of Natural Resources announces block auctions as notices "
     "with maps, not GIS data. OGIM has no blocks, fields or wells for China, only pipelines, LNG terminals and "
     "refineries. Global Energy Monitor adds 261 fields (mostly as points), about 1,160 oil and gas pipeline "
     "segments and 134 LNG terminal units, and OpenStreetMap adds community-mapped pipelines and wells. China "
     "licence blocks are not on the map: no open source for them was found."),
    ("Asia and Pacific", "Official: Australia (NOPTA, Western Australia) and New Zealand (NZP&M permits in force, "
     "applications and the national well register). Compiled (OGIM): licence blocks for India, Kazakhstan, Bangladesh, Timor-Leste, Turkmenistan, "
     "Indonesia (few) and border areas; fields, pipelines and facilities across the region; wells for Papua New "
     "Guinea only. Indonesia's ESDM One Map, Malaysia, Thailand, Vietnam and the Philippines publish no "
     "open service that was found."),
    ("Europe", "Official: Norway, UK, Netherlands, Croatia and the EU EMODnet service (offshore licences, wells, "
     "pipelines and platforms for most coastal states). Compiled (OGIM) fills the onshore side where no official "
     "layer covers it: wells (mostly Germany, Italy, the UK is official), fields (Italy, Denmark, onshore UK), "
     "onshore pipelines, and LNG terminals, refineries and plants."),
    ("South America, Mexico and the Caribbean", "Official: Brazil (ANP), Colombia (ANH: all 470 contract, reserved "
     "and available areas, and the national well register) and Trinidad and Tobago (136 concession blocks, open, "
     "licensed or unavailable, from the Ministry of Energy and Energy Industries). Compiled (OGIM, which cites each "
     "country's official source): Argentina wells (Secretaría de Energía) and transport pipelines, Mexico wells, "
     "fields and pipelines (CNH), Peru wells (Perupetro), Bolivia (GeoBolivia), Venezuela, Ecuador and others. "
     "Argentina's own open-data portal (datos.energia.gob.ar) and Peru's INGEMMET map services could not be reached "
     "from the build environment. Mexico's licence areas are published in the Energy Ministry's five-year plan as "
     "PDF maps; the hydrocarbons map site (mapa.hidrocarburos.gob.mx) did not respond in December 2026."),
    ("United States and Alaska", "Official: federal offshore leases, wells, pipelines and platforms (BOEM/BSEE); "
     "Alaska state leases, exploration licences, units and wells (Alaska DNR / AOGCC); federal leases in NPR-A and "
     "Cook Inlet (BLM Alaska); interstate and intrastate gas, crude, product and HGL pipelines (EIA). Compiled (OGIM): "
     "field outlines outside Alaska and onshore facilities (processing plants, compressor stations, LNG, refineries, "
     "terminals), and onshore wells in the lower 48 as counts per 0.1° cell (about 3.5 million wells, held one by "
     "one by each state's agency). Not covered: federal onshore leases outside Alaska (BLM's national lease service "
     "refuses automated access from the build environment)."),
    ("Canada", "Official: British Columbia titles, wells, pipeline permits, facilities and field areas (BC Energy "
     "Regulator data); Alberta pipeline segments (AER, via the Alberta Geological Survey's March 2024 copy); "
     "Saskatchewan licensed pipelines; Northwest Territories and Arctic rights (GNWT); Newfoundland and Labrador "
     "offshore exploration, significant discovery and production licences and wells (C-NLOPB data, NL government); "
     "federally regulated pipeline systems (CER). Compiled (OGIM): wells outside Alberta, Saskatchewan, BC and NL; "
     "fields outside BC; facilities; pipelines in the other provinces. The BC wells and facilities services each "
     "return exactly 10,000 records, which may be a limit of the public view. Alberta and Saskatchewan wells (about "
     "615,000) are given as counts per 0.1° cell. Not covered: Nova Scotia offshore licences (no open official "
     "service found)."),
    ("Africa", "No open GIS service from an African regulator is configured yet; round blocks come from the "
     "round documents (see the blocks layer). Compiled (OGIM): fields, wells, pipelines and facilities."),
]
region_section = ("\n## Coverage by region (checked 9 Dec 2026)\n\n"
                  + "\n".join(f"- **{r}.** {t}" for r, t in REGION_NOTES) + "\n")
compiled_section = (
    "\n## Compiled and community data where no official layer exists\n\n"
    "Where no regulator publishes an open layer, the map fills in from three open sources, none of them an "
    "official register:\n\n"
    "- **OGIM v3.1**, the Oil and Gas Infrastructure Mapping database (O'Brien, Omara, Himmelberger, Weatherby, "
    "Gautam; Environmental Defense Fund / MethaneSAT, 2026; [doi:10.5281/zenodo.24505991](https://doi.org/10.5281/zenodo.24505991); "
    "CC BY 4.0). It compiles public sources (government data where it exists, otherwise company, academic and other "
    "sources). Each feature keeps OGIM's source name (`ogim_source`), source type and date (`SRC_DATE`) and links "
    "to the source OGIM cites where it gives a web address. OGIM is a fixed release: to re-extract set `OGIM_GPKG` "
    "to a local copy of the 3.8 GB GeoPackage and run `bidrounds layers fetch layers --layer OGIM-...`. Well sets too "
    "large to ship one by one (US lower 48, about 3.5 million; Alberta and Saskatchewan, about 615,000) are given as "
    "counts per 0.1° cell, split by status.\n"
    "- **Global Energy Monitor** trackers (CC BY 4.0): Global Oil and Gas Extraction Tracker (fields, March 2026 "
    "release), Global Gas Infrastructure Tracker (gas pipelines and LNG terminals, October 2026) and Global Oil "
    "Infrastructure Tracker (oil and NGL pipelines, June 2026). Researched from company, government and press "
    "sources, with a GEM wiki page per project; cancelled projects are left out, and so are countries with an "
    "official layer of the same kind. GEM's files come through a download form, so these layers are refreshed on "
    "request: set `GEM_DIR` to the folder with the downloads and run `bidrounds layers fetch layers --layer GEM-...`. "
    "Citation: Global Energy Monitor, Global Oil and Gas Extraction Tracker (March 2026), Global Gas Infrastructure "
    "Tracker (October 2026), Global Oil Infrastructure Tracker (June 2026).\n"
    "- **Gas flare sites seen by satellite** (27,364 upstream sites, 2012-2025): the World Bank's Global Gas "
    "Flaring Data, produced by the Earth Observation Group at the Colorado School of Mines from VIIRS satellite "
    "observations, as compiled in OGIM. Every site has its estimated flared volume per year; a flare marks an "
    "active field, plant or terminal, so this is the best open indicator of activity where wells are not published "
    "(Middle East, Russia, Central Asia, Africa, China).\n"
    "- **OpenStreetMap** (© OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/)), "
    "through the Overpass API, for pipelines and wells in China and the Middle East, where neither official data nor "
    "OGIM has much. These are mapped by volunteers; completeness and attributes vary. Each feature links to its "
    "OpenStreetMap record. The OSM-derived layer files are available under the ODbL.\n\n"
    "Both are drawn with dashed outlines or dark-rimmed points, marked in every popup, and can be switched off. A "
    "country or kind with an official layer here is left out of the OGIM layers (features shared with an uncovered "
    "country are kept).\n\n"
    f"Countries with compiled data on file: {', '.join(ccountries) or 'none'}.\n\n" + "\n".join(orows) + "\n")
(DOCS / "LAYERS.md").write_text(
    "# Awarded licences, wells and pipelines\n\n"
    "The web map can show, as switchable layers, the licences and leases already awarded, wells with their status, "
    "existing and planned pipelines, facilities and fields. Every feature keeps **all the attributes of the source "
    "table** and has a link to its official record: the regulator's own page for the feature when the source gives "
    "one (Norway, Netherlands, UK licences, Australian titles and pipelines), otherwise a link that asks the official "
    "service for that one feature.\n\n"
    "**Coverage is limited to countries whose regulator publishes these layers as open data.** Countries not listed "
    "below have no layer here; that does not mean they have no licences, wells or pipelines. Planned pipelines are "
    "included only where the official source records them (for example BOEM status *PROP*, Sodir phase "
    "*INSTALLATION*); there is no worldwide official register of planned pipelines.\n\n"
    "The *status group* is a colour key derived by keyword rules (`STATUS_GROUPS` in `src/bidrounds/layers.py`) "
    "from the source's own status, which is always shown and is authoritative. Codes are decoded only where the "
    "regulator documents them (BOEM pipeline status codes, see `status_map_source` in `layer_feeds.json`).\n\n"
    f"Countries with at least one official layer on file: {', '.join(lcountries) or 'none yet'}. The official layers "
    "are refreshed weekly by `.github/workflows/update-layers.yml`, which opens a pull request and merges it automatically when the tests and the safety checks pass (no layer emptied, none shrinking by more than 20 %); changes are logged in [CHANGELOG-data.md](CHANGELOG-data.md).\n\n"
    + "\n".join(lrows) + "\n" + region_section + compiled_section + med_section + conflict_section, encoding="utf-8")

# README summary block between markers
block = (f"<!-- coverage:start -->\n"
         f"| | |\n|---|---|\n"
         f"| Data checked up to | **{cov['last_verified']}** (rounds); licences, wells and pipelines updated "
         f"**{max((e.get('retrieved') or '' for e in lidx.values()), default='') or 'not yet'}**; weekly updates are listed in "
         f"[docs/CHANGELOG-data.md](docs/CHANGELOG-data.md) and as [releases](https://github.com/mvittorio-dev/licensing-rounds-tracker/releases) |\n"
         f"| Countries on the map | {cov['countries_on_map']} (all of them are drawn) |\n"
         f"| Countries verified | {cov['countries_verified']} ({cov['countries_official_source']} from an official source); "
         f"{cov['countries_verified_not_drawn']} of them are too small to be drawn as outlines at the map scale |\n"
         f"| Countries not yet verified | {cov['countries_not_verified']} (hatched on the maps) |\n"
         f"| How to apply | official procedure link for {napply} countries: see [docs/APPLYING.md](docs/APPLYING.md) and "
         f"[docs/BEFORE_YOU_APPLY.md](docs/BEFORE_YOU_APPLY.md) |\n"
         f"| Rounds recorded (2025-2027) | {cov['rounds']} in {cov['countries_with_rounds']} countries |\n"
         f"| Rounds from official sources | {cov['rounds_official_source']} (others from trade press, marked `secondary`) |\n"
         f"| Rounds open or announced | {int(st.get('open', 0))} open, {int(st.get('announced', 0))} announced |\n"
         f"| Licences, wells, pipelines (official open data) | "
         + (", ".join(f"{k} {sum(e['n'] for e in lidx.values() if e['kind'] == k and e.get('official', True)):,}" for k in KINDS
                      if any(e['kind'] == k and e.get('official', True) for e in lidx.values())) + f" in {len(lcountries)} countries"
            if lidx else "not fetched yet") + ": see [docs/LAYERS.md](docs/LAYERS.md) |\n"
         f"| Compiled or community-mapped, not official (OGIM v3.1, Global Energy Monitor, OpenStreetMap) | "
         + (", ".join(f"{k} {sum(e['n'] for e in lidx.values() if e['kind'] == k and not e.get('official', True) and not e.get('summary')):,}" for k in KINDS
                      if any(e['kind'] == k and not e.get('official', True) for e in lidx.values())) + f" covering {len(ccountries)} countries, only where no official layer of that kind exists"
            if ccountries else "none") + "; plus well-density summaries for the US lower 48, Alberta and Saskatchewan |\n"
         f"| Rounds with block outlines on the map | {int(shown.sum())} ({int(av.loc[shown, 'n_blocks'].sum())} blocks); "
         f"{int((av.outline_status == 'pending_review').sum())} more awaiting review |\n"
         f"| Rounds without public outlines | {int((~shown & (av.outline_status != 'pending_review')).sum())}, each with the reason and the open "
         f"sources found: see [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md) |\n"
         f"<!-- coverage:end -->")
# Next deadlines, most urgent first
from bidrounds.status import urgency
u = urgency(load_rounds(), AS_OF)
u = u[u["status"].isin(["open", "announced"])]
drows = ["| # | Deadline | Days left | Country | Round | Status | Source |", "|---|---|---|---|---|---|---|"]
for i, (_, r) in enumerate(u.iterrows(), 1):
    dl = "" if pd.isna(r.bid_deadline) else (r.bid_deadline.strftime("%Y-%m") if r.bid_deadline_precision == "month"
                                              else r.bid_deadline.strftime("%Y-%m-%d"))
    days = "" if pd.isna(r.days_to_deadline) else str(int(r.days_to_deadline))
    name = str(r.round_name).replace("|", "/")
    drows.append(f"| {i} | {dl or 'not on file'} | {days} | {r.country} | {name} (`{r.round_id}`) | {r.status} | "
                 f"[{r.source_type}]({r.source_url}) |")
dblock = (f"<!-- deadlines:start -->\n**Next deadlines (most urgent first, as of {AS_OF})**: open rounds with a deadline, "
          f"soonest first, then open rounds with no deadline on file, then announced rounds. Always confirm the date with "
          f"the regulator; see [docs/BEFORE_YOU_APPLY.md](docs/BEFORE_YOU_APPLY.md).\n\n" + "\n".join(drows)
          + "\n<!-- deadlines:end -->")

if not quick:
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if "<!-- coverage:start -->" in text:
        pre, rest = text.split("<!-- coverage:start -->", 1)
        text = pre + block + rest.split("<!-- coverage:end -->", 1)[1]
        if "<!-- deadlines:start -->" in text:
            pre, rest = text.split("<!-- deadlines:start -->", 1)
            text = pre + dblock + rest.split("<!-- deadlines:end -->", 1)[1]
        else:
            text = text.replace("<!-- coverage:end -->", "<!-- coverage:end -->\n\n" + dblock, 1)
        readme.write_text(text, encoding="utf-8")
print(block)
