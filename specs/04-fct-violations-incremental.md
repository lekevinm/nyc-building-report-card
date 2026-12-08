# 04: fct_violations as an incremental model

SPEC: Follow-up 1 ("fct_violations is an incremental model built by Kevin"). Kevin builds this one by hand; Claude Code doesn't write it. The guided exercise is in `EXERCISE_04_incremental.md` in the kit (not committed to the repo, so the hints stay out of the PR).

Branch: `04-incremental`

## Goal

fct_violations loads only new and changed violations on a normal run, gives the same result as a full rebuild, and keeps the existing tests passing.

## Acceptance criteria

1. `fct_violations` is `materialized='incremental'` with a `unique_key` and an incremental strategy that dbt-duckdb supports.
2. A normal `dbt build` after a fresh `load.py` processes fewer rows than a `--full-refresh`, and Kevin can show the row count from the dbt log.
3. `dbt build --full-refresh -s fct_violations+` and a normal run on the same data give identical tables. Proof: an analysis query (`analyses/incremental_matches_full.sql` or a note in the PR) comparing row count, sum of `class_weight`, and count of `is_open`.
4. A violation whose status changed (open to closed) after it was first loaded ends up with the new status. Kevin decides how far back the model looks for changes and writes the reason in the model header.
5. The 24-month window still holds downstream: `int_buildings__violations` and `mart_neighborhood_condition` give the same numbers as before. Kevin decides whether the window filter stays in this model or moves downstream, and records why.
6. The unit test still passes, and there is one new unit test for the incremental path (`overrides: macros: is_incremental: true` with a `this` input).
7. `assert_violation_points_reconcile` and the full `dbt build` pass.

## Out of scope

- Changing the download script or the weights.
- Snapshots (SCD type 2). Note in the PR if you'd want one later for status history.

## Teaches (for the recap)

Incremental models: `is_incremental()`, `{{ this }}`, `unique_key`, merge vs delete+insert vs append, late-arriving changes and lookback windows, full refreshes, and how to prove an incremental model matches a full build. A common interview topic.
