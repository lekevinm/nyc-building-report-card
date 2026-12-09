# 07a-building-card progress

Spec: `specs/07-building-shortlist.md`, part 07a. Branch: `07a-building-card`, from `main` at 6141cc5. Decision: pasted shortlist (Kevin, Dec 8, 2026), recorded in the spec in this branch's first commit.

## Steps

- [x] 1. Record the decision in the spec, write this progress file, commit.
- [x] 2. Add `address` and `zipcode` to `stg_pluto__lots` and `dim_building`, with yml descriptions. Check: `dbt build -s stg_pluto__lots+` passes.
- [x] 3. `mart_building_card` and its yml, with key tests, a relationship to `dim_building`, and singular tests that reconcile counts with `int_buildings__violations`. Check: `dbt build -s +mart_building_card+` passes.
- [x] 4. `scripts/export_buildings.py` writes shards to `docs/data/buildings/`, and it's added to `make export`. Check: number of files, largest file, total size. Over 30 MB: stop and ask.
- [x] 5. Full `dbt build`, push, PR.

## Open questions and defaults used

- **Monthly violations: a list column, not a separate long table.** Default: `monthly_violation_counts`, a list of integers, one per calendar month from the window's start month to its end month, oldest first. That's 25 entries for Dec 2024 to Dec 2026, because the 24-month window starts and ends mid-month, so the first and last months are partial. One row per building keeps the mart at the grain the spec asks for, and the export writes the list straight into the card's bar. A long table (bbl x month) would be about 3.6 million rows, mostly zeros.
- **Zipcode stays text** (VARCHAR, as PLUTO has it). It's an identifier, not a number. 75 rental buildings have no zipcode, and none lack an address.
- **Shard format.** To stay well under the 30 MB budget, each shard is `{"columns": [...], "buildings": {bbl: [values...]}}`. The column names are written once per file, not once per building. Shard names follow the spec, borough digit plus the first two digits of the 5-digit block, e.g. `1-00.json`. An `index.json` lists the window's month labels and the column order.
- **`nta_name` on the card.** The mart has `nta_name` (from `mart_neighborhood_profile`). The shards carry only `nta_code`, and the page looks the name up in `neighborhood_profile.json`, which it already loads.
- **Last inspection date.** Latest `inspection_date` among the building's violations in the window. NULL for a building with none. HPD inspections that found nothing aren't in the data.

## Commands

```bash
cd nyc_building_report_card && ../.venv/bin/dbt build -s stg_pluto__lots+
cd nyc_building_report_card && ../.venv/bin/dbt build -s +mart_building_card+
make export
du -sh docs/data/buildings && ls docs/data/buildings | wc -l
cd nyc_building_report_card && ../.venv/bin/dbt build
```

## Results

- Step 2: `address` and `zipcode` added to `stg_pluto__lots` and `dim_building`, with descriptions and `not_null` on `dim_building.address`. `dbt build -s stg_pluto__lots+` PASS=51. Side effect: `make tableau`'s buildings.csv now has the two columns too, since it selects `dim_building.*`. Both are public PLUTO fields.
- Step 3: `mart_building_card` has 142,940 rows. `window_start_month` is 2024-12-01, each monthly list has 25 entries, and 56,648 buildings have no violations in the window, so no last inspection date. Tests: unique, not_null and a relationship to `dim_building` on `bbl`, plus `assert_building_card_reconciles`, which checks every building against `int_buildings__violations` (counts, open count, score) and that each list sums to `violation_count` with one entry per window month. `dbt build -s +mart_building_card+` PASS=83. My first version of the test cross-joined the card with `fct_violations` and took 22 seconds. It now takes 0.04.
- Step 4: `scripts/export_buildings.py`, run in `make export`, writes 142,940 buildings to 42 shards plus `index.json` in `docs/data/buildings/`. The largest shard is `3-01.json` (1,904 KB), and the total is 18.2 MB, under the 30 MB budget. Using the first two block digits gives few, large shards, because most blocks are under 10000, so their first two digits are 00 to 09. Records are lists in index.json's column order. Booleans are 1/0, and a building with no violations has a null monthly list. Example: 4019860017, 104-44 42 AVENUE, 28 violations, score 195.
- Step 5: full `dbt build` PASS=107, NO-OP=1. A second `make export` left `docs/data/buildings/` unchanged, so the export is stable. No owner or management columns in the mart. Pushed and PR opened.
- Change after review (Kevin, Dec 8): shards use the first three block digits, not two. The export now writes 363 shards plus `index.json`. The largest is `3-016.json` at 261 KB, and the total is still 18.2 MB. The spec file records the change, and a second run gives identical files.
