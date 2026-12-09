# 06: monthly refresh and the reverse exception check

SPEC: Follow-up 3 ("A GitHub Actions workflow that downloads, builds, exports and commits the data, with a run summary. Also add a reverse check for the singular test's exception lists... Keep the lists in one place (a macro or seed) so both tests read the same codes").

Branch: `06-monthly-refresh`. Needs specs 01 and 02 merged.

## Goal

The map and docs refresh themselves each month without Kevin's Mac, and a stale rent exception gets flagged instead of hiding a regression.

## Part A: one home for the exception lists

1. A macro `macros/rent_exceptions.sql` returning the two lists now hard-coded in `tests/assert_matched_ntas_have_rent.sql` (`rent_latest`: BX0202, BX1004, BX1104; `rent_12m_median`: BX1001, QN0703, QN1304, BX1004, BX1104), each with a comment saying why it's exempt.
2. `assert_matched_ntas_have_rent.sql` reads the macro. Its result is unchanged (passes now).
3. New test `tests/assert_rent_exceptions_still_needed.sql` with `severity = 'warn'`: returns any exempt NTA that now has the rent it was exempted for. Today it should return 0 rows.

## Part B: the workflow

1. `.github/workflows/monthly-refresh.yml`, on `schedule` (the 3rd of each month, 14:00 UTC) and `workflow_dispatch`.
2. Steps: checkout, Python 3.13, `pip install -r requirements.txt`, `make all` (with `PYTHON` and dbt overridden for the runner), `make docs`, `make chart` if spec 03 is merged.
3. The HPD download reuses finished months from `data/raw/hpd_months/` on a laptop, but a runner starts empty, so it pulls all 25 months each time. That's intended: it also picks up status changes on old violations.
4. `NYC_OPEN_DATA_APP_TOKEN` is read from a repo secret if present. Kevin adds the secret; the workflow works without it.
5. If any step fails, nothing is committed and the run fails.
6. On success, commit only `docs/data/`, `docs/dbt/` and `docs/img/`, with message "Monthly refresh YYYY-MM", as `github-actions[bot]`. If nothing changed, commit nothing. `permissions: contents: write` on the job only.
7. A run summary in `$GITHUB_STEP_SUMMARY`: row counts per raw table, the latest rent month, the HPD window, dbt pass/warn/error counts, and any warn test's rows.
8. GitHub only offers "Run workflow" once the file is on `main`, so the first run happens after Kevin merges: Actions tab, Monthly refresh, Run workflow. The PR says so and lists what to check in that first run. If StreetEasy's or NYC's servers refuse the runner, that becomes a follow-up fix, not a reason to hold the PR.

## Out of scope

- Bumping the PLUTO version (download.py pins 26v3); note it as a yearly manual step.
- Notifications beyond GitHub's own failure email.

## Teaches (for the recap)

CI/CD with GitHub Actions: triggers, cron syntax, runners, secrets, job permissions, step summaries. dbt macros and test severity. Why a warn test guards a hard-coded list.
