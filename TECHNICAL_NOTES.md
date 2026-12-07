# Technical notes

How the dataset is kept auditable, how round status is computed, and what to watch for when screening acreage or digitising block outlines. Each section points to the code. Corrections are welcome as issues or pull requests.

To try the tools: `pip install -e ".[gis,excel]"`, then `python examples/exploration_company.py`. The dataset in `src/bidrounds/data/rounds.csv` is updated over time; counts quoted below are a snapshot from December 2026, when it held 138 rounds.

---

## 1. Data rules

*Code:* `load_rounds()` and `validate()` in [`data_io.py`](src/bidrounds/data_io.py); `diff()` in [`changes.py`](src/bidrounds/changes.py); [CONTRIBUTING.md](CONTRIBUTING.md).

- **Every row has a source,** its type (official regulator or ministry, or secondary such as trade press) and the date it was last checked.
- **Missing stays missing.** An empty bid deadline means no source confirmed one; nothing is estimated or back-filled.
- **Precision is explicit.** A date known only to the month is stored as `YYYY-MM`, never shown as a day, and excluded from day-count indicators.
- **Disagreements between sources** are recorded in `notes`, not silently resolved.
- **Every change can be reviewed:** `validate()` runs on load and in the tests, and `bidrounds diff` produces a field-by-field change log between two versions.

### What this means for indicators

In the December 2026 snapshot:

- 66 of 138 rounds had no bid deadline;
- 3 deadlines were known only to the month;
- 76 rows came from official sources and 62 from secondary ones;
- the median award rate rested on 29 rounds with both blocks offered and awarded (lease sales excluded), and the median days open on 49 rounds with day-precise launch and deadline.

Any summary statistic describes the subset where the data exist. Quote the number of rounds behind it, and filter on `source_type == "official"` where it matters.

---

## 2. Status from dates

*Code:* `status_as_of()`, `with_status()`, `urgency()`, `upcoming_deadlines()` and `to_ics()` in [`status.py`](src/bidrounds/status.py).

A stored "open" or "closed" goes stale as soon as a deadline passes, so status is derived from the dates for any reference day:

- *announced* before launch, *open* until the deadline, *closed* after it, *awarded* once results are public;
- a month-precision deadline ("December") counts to the last day of the month, so a round due in December is not shown as closed on 2 December;
- a round that ended with zero blocks awarded is *closed*, never *awarded*;
- results reported without a date stay *awarded*;
- a cancelled round stays *cancelled*;
- where the deciding date is missing, the reported status is kept rather than overridden.

When the computed status is newer than the last reported one, or a round has been "open" for over a year without a deadline, the row is flagged `needs_review` with a `review_reason`. Re-check those before relying on them.

For the snapshot, `with_status(df, as_of=...)` gives 32 open and 38 announced on 1 June 2026, against 28 open and 15 announced on 6 December 2026.

---

## 3. Screening acreage

*Code:* `score()` and `weight_sensitivity()` in [`screening.py`](src/bidrounds/screening.py); `shortlist()` in [`smallco.py`](src/bidrounds/smallco.py).

`score()` rescales each criterion to 0-1 across the candidates (min-max), flips those where lower is better (government take, water depth, distance, competition, risk), multiplies by the weights and sums. Nothing is pre-scored: prospectivity, fiscal take and country risk are the company's own inputs.

### Four things to watch

1. **The weights decide the ranking.** `weight_sensitivity()` draws random weightings around yours (Dirichlet; `concentration` 20 keeps them close, 5 lets them move a lot) and reports how often each candidate stays in the top k. Present that share alongside the rank.
2. **Min-max scaling depends on the other candidates.** Adding or removing one candidate changes every other candidate's score and can swap two of them. For decisions over time, fix the scales in advance (for example 0-100% government take) instead of using the current minimum and maximum.
3. **Missing values count as the worst value.** That is a deliberate, conservative choice; fill the gaps or filter those candidates out first.
4. **A weighted sum compensates.** A strong score on one criterion can cancel a fatal weakness on another. Apply deal-breakers (sanctions, water depth beyond your capability) as filters before scoring.

### Example

```python
import pandas as pd
from bidrounds.screening import score, weight_sensitivity

blocks = pd.DataFrame({
    "prospectivity":          [0.8, 0.7, 0.5, 0.9, 0.4],
    "government_take_pct":    [70, 60, 55, 80, 50],
    "water_depth_m":          [1200, 300, 50, 2000, 20],
    "dist_infrastructure_km": [150, 40, 20, 250, 10],
    "competition":            [5, 3, 2, 6, 1],
    "political_risk":         [0.3, 0.4, 0.6, 0.2, 0.7],
}, index=list("ABCDE"))
print(score(blocks)[["score", "rank"]].round(3))
print(weight_sensitivity(blocks, top_k=2).round(2))
```

- With the example weights (prospectivity 0.35), B ranks first and D, the most prospective block, ranks last. B is in the top two under 94% of nearby weightings, D under 6%.
- With prospectivity at 0.7 (the others 0.1, 0.05, 0.05, 0.05, 0.05), D ranks first and A second. The right weights depend on the company: a small onshore operator and a deep-water major should not get the same list.
- Removing D, with the original weights, lowers A's score from 0.550 to 0.450 although nothing about A changed, because D set the scale for several criteria.

### Shortlist for small companies

`bidrounds shortlist` ranks open and announced rounds on practical grounds only: time to prepare (30 points), onshore acreage (20), open-door or rolling format (15), official source (15), outlines on the map (10) and entry terms recorded (10). `--min-prep-days` and `--any-terrain` change the first two. The points table is in the README; adjust it in `smallco.py` if your constraints differ.

---

## 4. Block outlines

*Code:* [`pdfblocks.py`](src/bidrounds/pdfblocks.py), [`graticular.py`](src/bidrounds/graticular.py), [`availability.py`](src/bidrounds/availability.py), `data/block_feeds.json`; [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md).

- **Sources.** Official GIS layers and shapefiles are loaded as published. Where a regulator publishes corner coordinates in a PDF or web page, `pdfblocks` parses them (degrees-minutes-seconds or decimal, latitude-longitude or the reverse, different decimal and thousands separators). Graticular block systems are rebuilt from sheet and block numbers in `graticular.py`.
- **What can go wrong:** swapped latitude and longitude, missing hemisphere signs, a different datum, vertices out of order, typos in the source, and page breaks splitting a table.
- **Quality gate.** `quality_gate()` rejects a parsed block if it has too few corners, is not a valid polygon, has a corner outside the feed's bounding box, or differs from the area published in the document by more than the feed's tolerance (2% by default).
- **Labelling.** Every outline carries a `geometry_source`. Outlines the app builds itself are labelled as such: `pdf_coordinates` when parsed from an official document, and `map_digitised` when traced from an official map image with no coordinates ([`mapdigitise.py`](src/bidrounds/mapdigitise.py)). Traced outlines carry an estimated position error (`error_km`) and an `accuracy_note`, use a looser area tolerance, and are drawn dotted on the web map. App-generated outlines are never silently repaired.
- **When outlines are not public.** `availability.py` and `data/block_availability.csv` record, for every round, why outlines are missing (paid data package, registration portal, map image only, not yet published) and list the open sources found. The round still appears; its outline is added when an open source is found.

Outlines from this repository are for screening and orientation. The regulator's official coordinates are the only legal reference.

---

## Further reading

The sources for each round are in `rounds.csv`. The README's [Responsible use](README.md#responsible-use) section explains how to cite and re-check the data. For screening methods, any introduction to multi-criteria decision analysis covers normalisation, compensation and rank reversal.
