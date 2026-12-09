# 02-dbt-docs progress

Spec: `specs/02-dbt-docs-pages.md`. Branch: `02-dbt-docs`, from `main` at e66321a (spec 01 merged).

## Steps

- [x] 1. Write this progress file and commit it.
- [x] 2. Fill the missing descriptions in `models/marts/` and `models/intermediate/` from each model's SQL and header comment. No SQL changes. Check: a script over `manifest.json` and `catalog.json` finds no model or column without a description.
- [x] 3. `models/overview.md` with the `__overview__` doc block, and `models/exposures.yml` for the map page. Check: `dbt parse` passes and the exposure lists its marts.
- [x] 4. Replace `nyc_building_report_card/README.md` with three lines pointing to the root README.
- [x] 5. `docs` target in the Makefile; generate `docs/dbt/index.html` and print its size (stop if over 10 MB). Check: opens at http://localhost:8000/dbt/ with the lineage graph, and has no row data.
- [x] 6. README "Docs" line and the "Model docs" footer link on the map page.
- [x] 7. Full `dbt build`, push, PR.

## Already missing on main (found in step 1)

Sources: all four have descriptions. Models: all have model descriptions. Columns without one:

- `fct_violations`: inspection_date, nov_issued_date, current_status, is_open, is_rent_impairing
- `int_buildings__violations`: has_elevator, unitsres, class_a_count, class_b_count

## Open questions and defaults used

- **Exposure `depends_on`.** The export scripts read `mart_neighborhood_profile`, `mart_neighborhood_condition` and `stg_nta__boundaries` (for the polygons). Default: list all three, since the spec says "the marts that the export scripts read" and the polygons come from staging. `mart_neighborhood_value` (spec 05, PR 9) isn't on main yet. Add it to the exposure when 05 merges.
- **Owner.** `owner: name: Kevin Le`. No email, so nothing personal goes on the public page.
- **Where the Pages site comes from.** GitHub Pages serves `docs/` from `main`, so the site goes live only after merge.
- **Row-data check.** Default: search the generated file for sample values that exist only in the data (an address, a violation ID, a rent figure) and confirm `catalog.json` holds column names and types only. dbt's catalog has no row values, and `docs generate` doesn't run `--empty-catalog`.

## Commands

```bash
cd nyc_building_report_card && ../.venv/bin/dbt docs generate --static
make docs
ls -lh docs/dbt/index.html
cd nyc_building_report_card && ../.venv/bin/dbt build
```

## Results

- Step 2: added the 9 column descriptions listed above. Rechecked against the manifest and catalog: 0 marts or intermediate models are missing a model or column description.
- Step 3: `models/overview.md` (3 paragraphs) and `models/exposures.yml` (`neighborhood_map`, type dashboard, depends on mart_neighborhood_profile, mart_neighborhood_condition and stg_nta__boundaries). `dbt parse` finds 1 exposure, and `dbt ls -s +exposure:neighborhood_map` reaches the models upstream of it.
- Step 4: `nyc_building_report_card/README.md` now has a title and two lines pointing to the root README, `make build` and the docs site, in place of dbt's starter text.
- Step 5: `make docs` writes `docs/dbt/index.html`, 2.7 MB (limit 10 MB). It opens at http://localhost:8000/dbt/ with the overview text, and the lineage graph runs from the four raw sources through staging and intermediate to the marts, ending at the "NYC Building Report Card map" exposure. Row-data check: five random PLUTO addresses, five HPD violation IDs, five StreetEasy area names (raw and seed) and four NTA names from the mart were each searched for in the file, and none were found. `catalog.json` has no table stats. The file holds column names, types, descriptions and SQL only. The browser console shows two 404s for `{{ getIcon(...) }}` image URLs. Those come from dbt's own docs template, not from this project, and the icons still render.
- Step 6: README "Models" section opens with a **Docs:** line linking the Pages URL. The map footer has "Model docs" next to the GitHub link, linking `dbt/` (relative, so it works locally and on Pages). Checked on localhost.
- Step 7: full `dbt build` PASS=83, NO-OP=1 (the exposure). Pushed and PR opened.
