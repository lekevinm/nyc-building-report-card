# 08: Tableau Public prep

SPEC: Phase 1, "Tableau dashboard" section and the definition of done. Tableau Desktop/Public is a GUI tool, so Claude Code makes the data files and a build checklist; Kevin builds the dashboard and writes the 800 words (SPEC budget 8 to 10 hours).

Branch: `08-tableau-prep`

## Acceptance criteria

1. `scripts/export_tableau.py` writes CSVs to `data/tableau/` (gitignored; they rebuild from the marts): `neighborhood_profile.csv` (with the condition columns joined on `nta_code`), `buildings.csv` (from `dim_building` plus the building score), `rent_monthly.csv` (from `mart_rent_monthly`), and `nta.geojson` copied from `docs/data/`. Plus `neighborhood_value.csv` if spec 05 is merged. Prints rows and size per file.
2. A `tableau` Makefile target.
3. `TABLEAU.md` at the repo root: one section per chart in the SPEC's chart table, in order, each with the file and fields it uses, the Tableau concept it teaches, and the click path in a few lines. Include the rent premium FIXED LOD calculation and the year-over-year table calculation written out. Note which steps weren't tested (all of them; Claude Code can't open Tableau). Mark the rent vs condition scatter as the "after Follow-up 1" chart.
4. A write-up outline for the 800 words: the question, three or four charts, findings with the numbers they come from, limits. Headings only plus one line each; Kevin writes it.

## Out of scope

- Building the dashboard or writing the essay.

## Teaches (for the recap)

Dimensions vs measures, LOD expressions, table calculations, parameters, dashboard actions (the SPEC's chart table lists each).
