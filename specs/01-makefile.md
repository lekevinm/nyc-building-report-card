# 01: Makefile and the clean-clone check

SPEC: Phase 1, Shipping ("Makefile (download, build, export, serve)") and the definition of done ("make all runs from a clean clone"). The repo has no Makefile yet (checked Dec 8, 2026 on main at 8338d36).

Branch: `01-makefile`

## Goal

One command for each stage of the pipeline, so Kevin and the monthly refresh run the same steps, and anyone can rebuild the project from a clone.

## Acceptance criteria

1. A `Makefile` at the repo root with these targets, each a one-line call to what the README's "How to run" already does:
   - `download`: `scripts/download.py` and `scripts/download_hpd.py`
   - `load`: `scripts/load.py`
   - `build`: `dbt deps` (only if a `packages.yml` exists) then `dbt build`, run inside `nyc_building_report_card/`
   - `export`: `scripts/export.py` and `scripts/export_condition.py`
   - `serve`: `python -m http.server -d docs 8000`
   - `all`: download, load, build, export, in that order
   - `clean`: `dbt clean` only. It must not touch `data/`.
2. Targets use the `.venv` Python (`PYTHON ?= .venv/bin/python`, and dbt from `.venv/bin/dbt`), so they work without `source .venv/bin/activate`. Both can be overridden, which the GitHub Actions workflow in spec 06 will need.
3. All targets are `.PHONY`. Each has a `##` comment, and `make help` prints the list.
4. Later specs add their own targets (`docs`, `chart`, `tableau`); leave room for them.
5. The README's "How to run" section shows `make all` first and keeps the step-by-step commands under it.
6. `make build export` runs on Kevin's existing `data/nyc.duckdb`. The PR says whether any file in `docs/data/` changed; on the same data none should.
7. The clean-clone check is written up, not run, in the PR: the exact commands to clone into a temp folder, make the venv, and run `make all`, plus a note of how long the HPD download took on Dec 7 if the logs say. Kevin runs it later; it re-downloads about 2 million HPD rows.

## Out of scope

- Changing any script or model.
- Running the full download.

## Teaches (for the recap)

Make basics: targets, dependencies, `.PHONY`, variables with `?=`. Why "runs from a clean clone" is the test of a reproducible project.
