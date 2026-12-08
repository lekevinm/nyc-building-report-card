# Specs

One file per follow-up. Kevin writes or approves each before Claude Code starts (SPEC section 4). Claude Code keeps `NN-name.progress.md` next to the spec while it works, so a new session can pick up where the last one stopped.

| File | What | SPEC item | Who builds | Branch |
|---|---|---|---|---|
| 01-makefile.md | Makefile and the clean-clone check | Phase 1, Shipping | Claude Code | `01-makefile` |
| 02-dbt-docs-pages.md | dbt docs on GitHub Pages, exposure for the map | Phase 1, Docs | Claude Code | `02-dbt-docs` |
| 03-readme-chart.md | One chart in the README findings | Phase 1, Storytelling | Claude Code | `03-readme-chart` |
| 04-fct-violations-incremental.md | fct_violations as an incremental model | Follow-up 1 | Kevin, by hand | `04-incremental` |
| 05-value-view.md | Value index and the all / elevator / walk-up toggle | Follow-up 2 | Claude Code | `05-value-view` |
| 06-monthly-refresh.md | GitHub Actions refresh and the reverse exception check | Follow-up 3 | Claude Code | `06-monthly-refresh` |
| 07-building-shortlist.md | Building view / shortlist mode, in two PRs | Follow-up 4 | Claude Code | `07a-building-card`, `07b-shortlist-page` |
| 08-tableau-prep.md | CSV exports and a build checklist for Tableau Public | Phase 1, Tableau | Claude Code for the files, Kevin in Tableau | `08-tableau-prep` |

Not specced yet: the optional BigQuery profile and the dbt v2 trial (SPEC follow-ups 5 and 6).
