# CLAUDE.md

Conventions for Claude Code in this repo. The plan of record is Kevin's SPEC (Google Doc `nyc_building_report_card_SPEC`). Section 4 of it sets the Phase 2 rules this file puts into practice. If this file and the SPEC disagree, stop and ask Kevin.

## What this repo is

A dbt Core 1.x + DuckDB project on NYC public data (PLUTO, 2020 NTA boundaries, StreetEasy rents, HPD violations). It builds one table per neighborhood and feeds a Leaflet map in `docs/`, served by GitHub Pages from `main`.

Kevin is learning analytics engineering with this project. He is strong in SQL and new to Python, Git and the terminal. When you ask him to run something, give one command at a time and say what it does.

## Layout

- `scripts/`: Python. `download.py` and `download_hpd.py` fetch raw files into `data/raw/`; `load.py` loads them into `data/nyc.duckdb` as all-text tables; `export*.py` write the page's JSON into `docs/data/`.
- `nyc_building_report_card/`: the dbt project. Run dbt from this folder; `profiles.yml` is here and points at `../data/nyc.duckdb` with the spatial extension.
- `docs/`: the GitHub Pages site. `docs/data/` is committed on purpose.
- `notebooks/01_profile.ipynb`: Kevin's profiling notebook. Don't edit it.
- `specs/`: one spec per follow-up, `NN-name.md`, plus a `NN-name.progress.md` you keep while working.

## Never

- Never edit or delete anything in `data/raw/`, and never commit `data/` or any `*.duckdb` file.
- Never push to `main`, merge a PR, force-push, or rewrite history. Kevin reviews and merges.
- Never change a decision recorded in the SPEC or a spec file. If the work needs one changed, stop and ask, and say what you'd change and why.
- Never add owner, landlord or management names to any model, export or page.
- Never call a building or neighborhood unsafe, worst or bad. Say "most cited" or "more violations per 10 units", and say scores are derived from public HPD records.
- Never scrape listing sites.
- Don't install anything that isn't in the spec you're working on. If you need a package the spec doesn't name, ask.

## dbt conventions

- Layers: staging models are views that only rename and cast, with no filters (`stg_<source>__<entity>`). Intermediate models are tables that do joins (`int_<entity>__<what>`). Marts are tables that reporting reads (`dim_`, `fct_`, `mart_`).
- Raw tables are all VARCHAR. Types are set in staging, so a bad value fails at a cast.
- Every new model gets a `.yml` with a description on the model and on every column, and at least one test. Keys get `unique` and `not_null`.
- Numbers someone might want to change (thresholds, weights, windows) go in `vars:` in `dbt_project.yml` with a comment saying what they mean.
- Each model starts with a comment block: the grain (one row per what), anything non-obvious, and who wrote it, for example `-- Written by Claude Code from specs/05-value-view.md (Dec 8, 2026).`
- Take "latest month" and window ends from the data, not today's date, the way `mart_neighborhood_profile` and `fct_violations` already do.
- Before a PR: a full `dbt build` from `nyc_building_report_card/` must pass. While iterating, build just what you touched: `dbt build -s +model_name+`.

## Python conventions

Match the existing scripts: a header comment saying what the script does and how to run it, numbered section comments, `REPO_ROOT = Path(__file__).resolve().parent.parent`, `logging` instead of print, safe to rerun. Keep it plain; Kevin reads every line.

## How a spec gets built

1. Read `CLAUDE.md`, the spec, and only the files the spec names. Don't open `docs/data/*.json`, `docs/data/nta.geojson` or the notebook in full; they are large. Use `head`, `jq` or a short DuckDB query.
2. If `specs/NN-name.progress.md` exists, a session already started. Read it, check out its branch, and continue from the first unchecked step.
3. Otherwise create the branch named in the spec from an up-to-date `main`, and write `specs/NN-name.progress.md`: the steps as a checklist, the open questions with the default you'll use, and the commands you'll run. Commit it first.
4. Work one step at a time. After each step: run the check for that step, tick it in the progress file, and commit with a message that says what the step did. A usage cutoff should never lose more than one step.
5. When every acceptance criterion passes: run the full `dbt build`, push the branch, and open a PR. Use `gh pr create` if `gh` is installed and logged in; otherwise print the compare URL and the PR text for Kevin to paste.
6. Stop at the open PR. Tell Kevin what to look at first and the one or two commands to check it locally.

## PR description

Use these headings:

- **Spec:** the file name.
- **What Claude did:** files and models added or changed, one line each.
- **Checks:** the commands run and their results (for example "dbt build: 92 of 92 passed").
- **Numbers:** any counts or figures the change produced, so the SPEC and README can be updated from them.
- **Open questions and defaults used:** from the progress file.
- **What Kevin changed in review:** leave as "(Kevin fills in)".
- **Surprises:** anything that didn't go as the spec expected.

## Writing

Plain sentences. No filler openers, no recap endings, few em dashes and colons, no lists padded to three. In the README and on the page, state findings with the number and where it came from.
