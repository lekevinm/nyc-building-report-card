# 08-tableau-prep progress

Spec: `specs/08-tableau-prep.md`. Branch: `08-tableau-prep`, from `main` at e66321a. Chart list from the SPEC Google Doc's "Tableau dashboard" section (read Dec 8, 2026).

## Steps

- [x] 1. Write this progress file and commit it.
- [x] 2. `scripts/export_tableau.py` writing CSVs to `data/tableau/`, `data/tableau/` in `.gitignore`, and a `tableau` Makefile target. Check: `make tableau` prints rows and size per file, and `git status` shows nothing under `data/`.
- [x] 3. `TABLEAU.md`: one section per SPEC chart, in order, with file, fields, concept and click path, the FIXED LOD and YoY calcs written out, a "not tested" note, and the rent vs condition scatter marked "after Follow-up 1". Check: every row of the SPEC chart table has a section.
- [x] 4. Write-up outline (headings plus one line each) at the end of `TABLEAU.md`.
- [x] 5. Full `dbt build`, push, PR.

## Open questions and defaults used

- **`data/tableau/` isn't gitignored yet** (only `data/raw/` and `*.duckdb` are). Default: add `data/tableau/` to `.gitignore`, which the spec assumes.
- **`neighborhood_value.csv`.** Spec 05 is PR 9 and not merged. Default: the script exports it only when `models/marts/mart_neighborhood_value.sql` exists in the checkout, so it turns on by itself once 05 merges. The DuckDB table can exist from a branch build, so its presence alone isn't the test.
- **NTA to StreetEasy link for the "NTA on the map shows its StreetEasy neighborhood's rent line" action.** `neighborhood_profile.csv` has `streeteasy_areas` as a comma-separated list, which Tableau can't join on. Default: also write `nta_to_streeteasy.csv` (the seed, one row per NTA and area, 222 rows with an area) as a fifth small file. It isn't in the spec's list, so the PR flags it.
- **`buildings.csv` score.** "dim_building plus the building score". Default: `violation_score`, `violation_count`, the class counts and `open_count` from `int_buildings__violations`, joined on `bbl`. No owner fields exist in either model.
- **CSV format.** DuckDB `COPY ... TO` with a header, as the SPEC says. Booleans come out as true/false, and dates as ISO `YYYY-MM-DD`.

## Commands

```bash
make tableau
git status --short
cd nyc_building_report_card && ../.venv/bin/dbt build
```

## Results

- Step 2: `make tableau` wrote neighborhood_profile.csv (262 rows), buildings.csv (142,940 rows, 11.2 MB), rent_monthly.csv (36,764 rows, 2.5 MB), nta_to_streeteasy.csv (222 rows) and nta.geojson (0.3 MB). neighborhood_value.csv was skipped because spec 05 isn't merged. `.gitignore` had no final newline, so the first append glued `data/tableau/` onto `.user.yml`. That's fixed, and both patterns work: `git status` shows nothing under `data/` and no `.user.yml`.
- Steps 3 and 4 (one commit, since both are in `TABLEAU.md`): one section for each of the 10 rows in the SPEC chart table, in order, plus the "After Follow-up 1" scatter and the write-up outline. The FIXED LOD (chart 3), the YoY LOOKUP calc (chart 8) and the base-month index calc (chart 9) are written out. The untested note is at the top.
- Step 5: full `dbt build` PASS=83. Pushed and PR opened.
