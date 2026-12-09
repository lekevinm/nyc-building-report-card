# 06-monthly-refresh progress

Spec: `specs/06-monthly-refresh.md`. Branch: `06-monthly-refresh`, from `main` at 6141cc5 (specs 01, 02, 03, 05 and 08 merged). Part A before Part B, per Prompt 6. No secrets added and no repo settings changed.

## Steps

- [x] 1. Write this progress file and commit it.
- [x] 2. Part A: `macros/rent_exceptions.sql`, with each exempt NTA and why.
- [x] 3. Part A: `assert_matched_ntas_have_rent.sql` reads the macro. Check: it still passes.
- [x] 4. Part A: `tests/assert_rent_exceptions_still_needed.sql` with `severity = 'warn'`. Check: it passes with 0 rows today, and warns if an exempt NTA is given a rent (a temporary local check, not committed).
- [x] 5. Part B: `scripts/run_summary.py` writes the run summary as Markdown. Check: run it locally after a dbt build.
- [x] 6. Part B: `.github/workflows/monthly-refresh.yml`. Check: the YAML parses, and the commands it runs work locally with the runner's overrides (`make build export docs chart PYTHON=… DBT=…`).
- [x] 7. Full `dbt build`, push, PR with the first-run checklist and what Kevin sets in GitHub.

## Why each NTA is exempt (from the Dec 8 data; StreetEasy latest month Oct 2026)

| NTA | Name | StreetEasy area | rent_latest | rent_12m_median |
|---|---|---|---|---|
| BX0202 | Longwood | Longwood | no Oct 2026 rent (last Sep 2026) | has one (10 of 12 months) |
| BX1004 | Co-op City | Co-op City | no rent since May 2025 | 0 of 12 months |
| BX1104 | Allerton | Laconia | last rent Jun 2026 | 5 of 12 months |
| BX1001 | Westchester Square | Westchester Village | has one | 8 of 12 months |
| QN0703 | Bay Terrace-Clearview | Clearview | has one | 7 of 12 months |
| QN1304 | Cambria Heights | Cambria Heights | has one | 8 of 12 months |

The 12-month cut is `var('rent_12m_min_months')` = 9.

## Open questions and defaults used

- **Macro shape.** Default: `rent_exceptions()` returns a dict `{'rent_latest': [...], 'rent_12m_median': [...]}`. Both tests loop over it, so a code added in one place reaches both.
- **Warn test scope.** Default: it flags any listed NTA whose column now has a value, whatever its building count. An exemption is stale as soon as the rent is back.
- **Run summary.** The spec asks for a summary but names no script. Default: `scripts/run_summary.py` (plain Python with duckdb, no new package). It reads the database read-only, plus dbt's `target/run_results.json`. For each warn test, it runs that test's compiled SQL to list the rows. It runs even when an earlier step failed, so a failed run still gets a summary, but it never commits.
- **Runner overrides.** `PYTHON=python` and `DBT=dbt`, since `setup-python` puts both on the PATH after `pip install -r requirements.txt`. No `.venv` on the runner.
- **Job timeout.** 120 minutes. The HPD pull took about 40 minutes on Dec 7 on a laptop with cached months, and a runner starts empty.
- **Overlapping runs.** `concurrency: monthly-refresh`, so a manual run and the scheduled one can't both push.
- **Action versions.** `actions/checkout@v4` and `actions/setup-python@v5`, the current major versions as far as I know. Not checked against GitHub today.

## Commands

```bash
cd nyc_building_report_card && ../.venv/bin/dbt build -s assert_matched_ntas_have_rent assert_rent_exceptions_still_needed
.venv/bin/python scripts/run_summary.py
make build export docs chart
cd nyc_building_report_card && ../.venv/bin/dbt build
```

## Results

- Step 2: `macros/rent_exceptions.sql` returns both lists, and `dbt compile --inline` shows BX0202,BX1004,BX1104 and BX1001,QN0703,QN1304,BX1004,BX1104. The reasons are Jinja comments, because SQL `--` comments can't sit inside a Jinja expression.
- Step 3: `assert_matched_ntas_have_rent` reads the macro. The compiled SQL has the same two `not in` lists as before, and the test passes.
- Step 4: `assert_rent_exceptions_still_needed` (warn) passes with 0 rows. Checked that it flags a stale exemption: on a scratch copy of the database in the session scratchpad (deleted after; `data/` untouched), I gave BX0202 a rent_latest and QN0703 a rent_12m_median. The compiled test returned exactly those two rows.
- Step 5: `scripts/run_summary.py` after a full dbt build (PASS=97) prints raw row counts (raw_pluto 858,312, raw_streeteasy 182, raw_nta 262, raw_hpd_violations 2,008,168), the latest rent month Oct 2026, the HPD window 2024-12-06 to 2026-12-05, and dbt status counts. I also fed it a fake `warn` result whose SQL lists the exempt NTAs, and it printed the rows as a table.
- Step 6: `.github/workflows/monthly-refresh.yml` parses (schedule `0 14 3 * *` plus workflow_dispatch, 8 steps). `make -n all docs chart PYTHON=python DBT=dbt` prints the expected runner commands. Running `make build export docs chart` locally with the overrides pointed at .venv passed (dbt PASS=97), and only `docs/dbt/index.html` changed, because this branch adds two tests and a macro. I restored that file so it doesn't collide with PR 12, and the first refresh will regenerate it. The download step and the workflow itself can't run until the file is on main.
- Step 7: full `dbt build` PASS=97, NO-OP=1 (step 6 run). Pushed and PR opened.
