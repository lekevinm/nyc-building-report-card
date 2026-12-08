# 02: dbt docs on GitHub Pages

SPEC: Phase 1, Docs ("Descriptions on every mart model and column; dbt docs published") and the definition of done ("The page and dbt docs are live on GitHub Pages").

Branch: `02-dbt-docs`. Needs spec 01 merged (it adds a `docs` target).

## Goal

A public dbt docs site at `https://lekevinm.github.io/nyc-building-report-card/dbt/`, linked from the README and the map page, so a reviewer can see the lineage graph, every model, its columns and its tests.

## Acceptance criteria

1. Every model in `models/marts/` and `models/intermediate/` has a description on the model and on every column. List any that were missing in the PR and write them from the model's own SQL and header comment. Don't change SQL.
2. Every source table in `sources.yml` has a description. Columns of raw tables don't need one.
3. `models/overview.md` holds a `{% docs __overview__ %}` block: three short paragraphs on the question, the layers, and where the page is. This replaces dbt's default landing text.
4. `models/exposures.yml` declares the map page as an exposure (type `dashboard`, url the Pages URL, owner Kevin, `depends_on` the marts that the export scripts read). The lineage graph then ends at the map.
5. Replace `nyc_building_report_card/README.md` (dbt's starter text) with three lines pointing to the root README.
6. A `docs` target in the Makefile: `dbt docs generate --static` inside the dbt project, then copy `target/static_index.html` to `docs/dbt/index.html`. Print the file's size. If it is over 10 MB, stop and ask.
7. `docs/dbt/index.html` is committed and opens locally with `make serve` at http://localhost:8000/dbt/ showing the lineage graph.
8. The README gets a "Docs" line with the link, and the map page footer gets "Model docs" next to the GitHub link.
9. Check the generated file contains no row data. Column names from raw tables are fine; values are not. Say in the PR how you checked.
10. `dbt build` passes in full.

## Out of scope

- Changing models, tests or the page beyond the footer link.
- dbt Cloud or any hosted docs service.

## Teaches (for the recap)

dbt docs: what `manifest.json` and `catalog.json` hold and why the static file bundles both. Doc blocks and the `__overview__` page. Exposures, and how they put a dashboard into the lineage graph.
