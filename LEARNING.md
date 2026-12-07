# Learning with licensing-rounds-tracker

These are the questions and exercises I use when teaching with this repo. They are meant for students, but anyone learning how to build an auditable dataset from public sources, or how exploration companies screen acreage, is welcome to use them. Each question points to the code where the idea lives. The answer sketches are short and deliberately incomplete: try first, then open them. If you find a better answer or a mistake, please open an issue or a pull request.

**Before you start:** `pip install -e ".[gis,excel]"`, then run `python examples/exploration_company.py`.

The dataset in `src/bidrounds/data/rounds.csv` is updated over time, so your counts will differ from the ones quoted below. Those are a snapshot from December 2026, when it had 138 rounds.

**Levels:** ● foundations · ●● working with the code · ●●● open-ended

---

## 1. Building a dataset people can check

### 1.1 ● What makes a dataset built from press releases and regulators' websites trustworthy?

*Look at:* the rules in the [README](README.md#what-is-in-the-dataset), `load_rounds()` and `validate()` in [`data_io.py`](src/bidrounds/data_io.py), and [CONTRIBUTING.md](CONTRIBUTING.md).

<details><summary>Answer sketch</summary>

- **A source for every row**, with its type (official regulator or ministry, or secondary such as trade press) and the date it was last checked.
- **Missing stays missing.** An empty bid deadline means no source confirmed one. A guessed date would look as reliable as a real one.
- **Explicit precision.** A date known only to the month is stored as `2025-03` and excluded from day counts, so it cannot create false precision.
- **Disagreements are recorded**, not silently resolved (for example, two different block counts from two sources).
- **Validation in code** (`validate()`), and a change log between versions (`changes.diff`), so every edit can be reviewed.

The trade-off: a smaller, slower dataset that anyone can audit, instead of a larger one no one can check.
</details>

### 1.2 ●● How complete is it?

Load the data with `load_rounds()` and count:

1. the rounds with no bid deadline;
2. the deadlines known only to the month;
3. the share of rows from official sources.

In the December 2026 snapshot: 66 of 138 rounds had no deadline, 3 were month-only, and 76 had official sources. Then compute `indicators()` and look at how many rounds actually contribute to the median award rate (29 in the snapshot) and to the median days open (49). What does that do to any "global average" you might be tempted to publish?

---

## 2. Status is computed, not copied

### 2.1 ● Why derive a round's status from its dates instead of storing "open" or "closed"?

*Look at:* `status_as_of()` and `with_status()` in [`status.py`](src/bidrounds/status.py).

<details><summary>Answer sketch</summary>

- **Stored statuses go stale.** A round reported "open" in March is closed in October whether or not anyone updated the record. Computing status from launch, deadline and award dates gives the right answer for *any* reference day, including past ones (useful for analysis) and future ones (useful for planning).
- **The edge cases are where the logic lives:**
  - A month-precision deadline ("December") counts to the last day of the month.
  - A round with zero blocks awarded is closed, not awarded.
  - A round with results reported but no award date stays awarded.
  - A cancelled round stays cancelled.
- **When the computed status disagrees with the last reported one**, the row is flagged for re-verification rather than silently changed.
</details>

### 2.2 ●● Same data, different days

Run `with_status(df, as_of=...)` for 1 June 2026 and for today, and compare the counts by status. Then find a round whose deadline is stored to the month only, and check its status on the 2nd and on the last day of that month. Read the code and explain each result.

---

## 3. Screening acreage for a company

### 3.1 ● How does weighted multi-criteria screening work, and what are its traps?

*Look at:* `score()` and `weight_sensitivity()` in [`screening.py`](src/bidrounds/screening.py).

<details><summary>Answer sketch</summary>

- **How it works.** Each criterion is rescaled to 0-1 across the candidates (min-max), flipped where lower is better (government take, water depth, risk), multiplied by its weight and summed.
- **Trap 1: the weights decide.** They are a company's judgement, not data. Small changes can reorder the shortlist, which is why `weight_sensitivity` draws random weightings around yours and reports how often each candidate stays in the top k.
- **Trap 2: min-max scaling depends on the other candidates.** Adding or removing one block changes every other block's score, and can swap two of them.
- **Trap 3: missing values.** They count as the worst value here. That is a choice, and it should be visible.
- **Trap 4: compensation.** A weighted sum lets a strength cancel a fatal weakness (a superb block in a sanctioned country). Some criteria should be hard filters, not weights.
</details>

### 3.2 ●● Five made-up blocks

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

With the example weights, B ranks first and D, the most prospective block, ranks last. B is in the top two under 94% of nearby weightings, and D under 6%.

1. Raise the prospectivity weight to 0.7 (the others to 0.1, 0.05, 0.05, 0.05, 0.05). D now ranks first. Which ranking would a small onshore company choose, and which would a deep-water major choose?
2. Remove block D and rerun with the original weights. Block A's score drops from 0.550 to 0.450, although nothing about A changed. Explain why, and suggest a fix (fixed scales set in advance, for example).
3. Set `concentration=5` in `weight_sensitivity`. What happens to the probabilities, and how would you present them to a bid committee?

### 3.3 ●● Shortlisting for a small company

*Look at:* `shortlist()` in [`smallco.py`](src/bidrounds/smallco.py) and the points table in the README.

Run `bidrounds shortlist` and `bidrounds shortlist --any-terrain --min-prep-days 60`. Which rounds move, and why? Which of the six criteria would you change for a company with no offshore experience but a strong technical team?

---

## 4. Block outlines

### 4.1 ●●● From a gazette to a map

*Look at:* [`pdfblocks.py`](src/bidrounds/pdfblocks.py) (coordinate parsing and `quality_gate`), [`graticular.py`](src/bidrounds/graticular.py), and [docs/BLOCK_OUTLINES.md](docs/BLOCK_OUTLINES.md).

Many regulators publish block corners as coordinate tables in PDFs, sometimes in degrees-minutes-seconds and with different decimal separators.

1. List what can go wrong between the PDF and the polygon: order of latitude and longitude, hemisphere signs, datum, vertices out of order, typos in the source.
2. Explain how `quality_gate` catches some of these by checking vertex count, bounding box and area against the published figure.
3. Why are outlines the app generates itself labelled differently from official ones?

---

## 5. Going further

- ●●● **Add a round.** Pick a round announced in the last month. Add it following CONTRIBUTING.md, with sources, precision and notes, and run the validation and the change log.
- ●●● **Paywalls.** Some regulators sell block data. Using `availability.py` and `data/block_availability.csv`, discuss what an open tracker can honestly say about a round whose outlines are behind a paywall.
- ●●● **Policy.** Using `countries.csv`, compare countries that award by licensing rounds with those using open door or direct negotiation. What can and can't this dataset say about transparency?

## Further reading

The sources for each round are in `rounds.csv` itself. For the screening method, any introduction to multi-criteria decision analysis covers weighted sums, normalisation and rank reversal. The README's [Responsible use](README.md#responsible-use) section explains how to cite and re-check the data.
