"""Single-file, offline HTML dashboard: sortable, filterable table with source links."""
from __future__ import annotations

import html
import json

import pandas as pd

from .status import urgency

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Oil and gas licensing rounds</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:system-ui,sans-serif;margin:24px;color:#1d2433}
h1{font-size:22px;margin:0 0 4px} .sub{color:#5b6478;margin-bottom:16px}
.kpis{display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap}
.kpi{border:1px solid #dde2ea;border-radius:8px;padding:10px 14px;min-width:120px}
.kpi b{display:block;font-size:22px}
input,select{padding:6px 8px;margin-right:8px;border:1px solid #c7cedb;border-radius:6px}
table{border-collapse:collapse;width:100%;margin-top:12px;font-size:13px}
th,td{border-bottom:1px solid #e6e9ef;padding:6px 8px;text-align:left;vertical-align:top}
th{cursor:pointer;background:#f5f7fa;position:sticky;top:0}
.s-open{color:#0a7d32;font-weight:600}.s-closed{color:#a15c00}.s-awarded{color:#3b4a6b}
.s-announced{color:#6b3fa0}.s-cancelled{color:#888;text-decoration:line-through}.review{background:#fff6e0}
</style></head><body>
<h1>Oil and gas licensing rounds</h1>
<div class="sub">Status as of __ASOF__ &middot; every row links to its source &middot;
sorted by urgency (open rounds closing soonest first; click a column to re-sort) &middot;
rows highlighted need re-verification (dates suggest a newer status than last reported)</div>
<div class="kpis" id="kpis"></div>
<input id="q" placeholder="Search country, round, authority">
<select id="st"><option value="">All statuses</option><option>open</option><option>announced</option>
<option>closed</option><option>awarded</option><option>cancelled</option></select>
<select id="te"><option value="">All terrains</option><option>offshore</option><option>onshore</option>
<option>mixed</option></select>
<table><thead><tr>__HEAD__</tr></thead><tbody id="tb"></tbody></table>
<script>
const DATA = __DATA__;
const COLS = __COLS__;
let sortKey = "urgency_rank", asc = true;   // most urgent first
function fmt(v){return v===null||v===undefined?"":String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function render(){
  const q=document.getElementById("q").value.toLowerCase(), st=document.getElementById("st").value,
        te=document.getElementById("te").value;
  let rows=DATA.filter(r=>(!st||r.status===st)&&(!te||r.terrain===te)&&
    (!q||[r.country,r.round_name,r.authority].join(" ").toLowerCase().includes(q)));
  rows.sort((a,b)=>{const x=a[sortKey],y=b[sortKey];
    if(x==null||x==="")return (y==null||y==="")?0:1; if(y==null||y==="")return -1;   // blanks last
    return (x>y?1:x<y?-1:0)*(asc?1:-1)});
  document.getElementById("tb").innerHTML=rows.map(r=>"<tr class='"+(r.needs_review?"review":"")+"'>"+
    COLS.map(c=>c==="source_url"?"<td><a href='"+fmt(r[c])+"' target='_blank' rel='noopener'>"+fmt(r.source_type)+"</a></td>":
      c==="status"?"<td class='s-"+fmt(r[c])+"'>"+fmt(r[c])+"</td>":"<td>"+fmt(r[c])+"</td>").join("")+"</tr>").join("");
  const k={rounds:rows.length,open:rows.filter(r=>r.status==="open").length,
    blocks:rows.reduce((s,r)=>s+(r.blocks_offered||0),0),countries:new Set(rows.map(r=>r.country)).size};
  document.getElementById("kpis").innerHTML=[["Rounds",k.rounds],["Open now",k.open],
    ["Countries",k.countries],["Blocks offered (where reported)",k.blocks]]
    .map(([l,v])=>"<div class='kpi'><b>"+v+"</b>"+l+"</div>").join("");
}
document.querySelectorAll("th").forEach(th=>th.onclick=()=>{const k=th.dataset.k;
  asc=sortKey===k?!asc:true;sortKey=k;render()});
["q","st","te"].forEach(id=>document.getElementById(id).oninput=render);
render();
</script></body></html>"""

COLUMNS = {"country": "Country", "round_name": "Round", "terrain": "Terrain", "status": "Status",
           "launch_date": "Launch", "bid_deadline": "Bid deadline", "days_to_deadline": "Days left", "award_date": "Results",
           "blocks_offered": "Offered", "blocks_awarded": "Awarded", "source_url": "Source"}


LAYERS_SECTION = """<h2 style="font-size:18px;margin-top:32px">Licences, wells and pipelines on file, by country</h2>
<div class="sub">Per kind: features from official open data (national regulators, EMODnet). Last column: features from the
compiled OGIM v3.1 dataset (EDF / MethaneSAT, CC BY 4.0), used only where no official layer of that kind exists; it is
not an official register. A blank means nothing is on file for that country, not that it has none. Open the map to see them.</div>
<input id="lq" placeholder="Search country">
<table><thead><tr><th>Country</th>__LHEAD__</tr></thead><tbody id="lb"></tbody></table>
<script>
const LROWS = __LROWS__, LKINDS = __LKINDS__;
function lrender(){const q=document.getElementById("lq").value.toLowerCase();
  document.getElementById("lb").innerHTML=LROWS.filter(r=>!q||r.country.toLowerCase().includes(q)).map(r=>
    "<tr><td>"+fmt(r.country)+"</td>"+LKINDS.map(k=>"<td>"+(r[k]?r[k].toLocaleString():"")+"</td>").join("")+"</tr>").join("")}
document.getElementById("lq").oninput=lrender; lrender();
</script>"""


def _layers_section(layers_index: dict) -> str:
    from .countries import load_countries
    from .layers import KINDS, coverage
    cov, comp = coverage(layers_index, official=True), coverage(layers_index, official=False)
    try:
        names = load_countries().set_index("iso3")["country"].to_dict()
    except Exception:  # pragma: no cover
        names = {}
    isos = sorted(set(cov.index) | set(comp.index))
    rows = [{"country": f"{names.get(iso, iso)} ({iso})",
             **{k: int(cov.loc[iso, k]) if iso in cov.index else 0 for k in KINDS},
             "compiled": int(comp.loc[iso].sum()) if iso in comp.index else 0} for iso in isos]
    rows.sort(key=lambda r: r["country"])
    cols = list(KINDS) + ["compiled"]
    head = "".join(f"<th>{html.escape(k.capitalize())}</th>" for k in KINDS) + "<th>Compiled, not official (OGIM)</th>"
    return (LAYERS_SECTION.replace("__LHEAD__", head).replace("__LKINDS__", json.dumps(cols))
            .replace("__LROWS__", json.dumps(rows).replace("</", "<\\/")))


def build_html(df: pd.DataFrame, as_of=None, layers_index: dict | None = None) -> str:
    s = urgency(df, as_of)
    recs = []
    for _, r in s.iterrows():
        rec = {}
        for c in list(COLUMNS) + ["authority", "source_type", "needs_review", "urgency_rank"]:
            v = r[c]
            if c in ("launch_date", "bid_deadline", "award_date"):
                v = None if pd.isna(v) else (v.strftime("%Y-%m") if r[c + "_precision"] == "month"
                                             else v.strftime("%Y-%m-%d"))
            elif c in ("blocks_offered", "blocks_awarded", "urgency_rank"):
                v = None if pd.isna(v) else int(v)
            elif c == "days_to_deadline":
                v = None if pd.isna(v) or r["status"] not in ("open", "announced") else int(v)
            elif c == "needs_review":
                v = bool(v)
            else:
                v = None if pd.isna(v) else str(v)
            rec[c] = v
        recs.append(rec)
    head = "".join(f'<th data-k="{k}">{html.escape(v)}</th>' for k, v in COLUMNS.items())
    as_of_txt = pd.Timestamp(as_of or pd.Timestamp.today()).strftime("%Y-%m-%d")
    data = json.dumps(recs).replace("</", "<\\/")
    page = (TEMPLATE.replace("__DATA__", data).replace("__COLS__", json.dumps(list(COLUMNS)))
            .replace("__HEAD__", head).replace("__ASOF__", as_of_txt))
    if layers_index:
        page = page.replace("</body></html>", _layers_section(layers_index) + "</body></html>")
    return page
