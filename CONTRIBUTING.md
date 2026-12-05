# Contributing

Corrections and new rounds are the most valuable contribution.

## Adding or updating a round

1. Edit `src/bidrounds/data/rounds.csv` (one row per round or lease sale).
2. Use the regulator's own page as `source_url` and `source_type=official` whenever possible.
   Reputable trade press is acceptable as `secondary`; put a second confirming link in `secondary_url`.
3. Dates are `YYYY-MM-DD`, or `YYYY-MM` when only the month is known. Never guess a day.
4. Leave a field empty rather than estimating it. Explain conflicts between sources in `notes`.
5. Set `last_verified` to the date you checked the source.
6. Run `bidrounds validate` and `pytest -q`; open a pull request describing your sources.

## Code

`pip install -e ".[dev]"`, add tests for new behaviour, keep the core dependency-light
(pandas, NumPy, Matplotlib). GIS extras live behind `.[gis]` and `.[server]`.
