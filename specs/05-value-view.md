# 05: value view (all / elevator / walk-up)

SPEC: Follow-up 2 ("Precompute neighborhood rollups for all, elevator-only and walk-up-only buildings; the value index combines the rent percentile and the condition-score percentile; the page gets a three-way toggle").

Branch: `05-value-view`

## Goal

Let a renter compare neighborhoods on rent and building condition together, for the kind of building they want.

## One thing to settle first

StreetEasy's median asking rent is for the whole neighborhood, not split by elevator or walk-up. So the rent percentile is the same in all three views, and only the condition side changes with the toggle. Claude Code's default: keep that, and say it on the page and in the model docs. Kevin can override in the spec before work starts.

## Model

`mart_neighborhood_value`: one row per NTA per building type, `building_type` in ('all', 'elevator', 'walkup'), so 262 x 3 = 786 rows. Built from `int_buildings__violations` (which has `has_elevator`, `unitsres`, points and score) and `mart_neighborhood_profile` (rent).

Columns: `nta_building_type_id` (key), `nta_code`, `building_type`, `building_count`, `unit_count`, `violations_per_10_units` (pooled within the type, same formula as `mart_neighborhood_condition`), `median_building_score`, `rent_12m_median`, `is_ranked`, `rent_percentile`, `condition_percentile`, `value_index`.

Defaults (Kevin can change any before work starts; each is a var in `dbt_project.yml`):

- `is_ranked`: residential NTA (`nta_type` 0), `rent_12m_median` not null, and `building_count` >= `value_min_buildings` (20, the same cut as the README findings).
- Percentiles use `percent_rank()` among ranked NTAs of the same building type, citywide. `rent_percentile` 0 = cheapest; `condition_percentile` 0 = fewest violations per 10 units. NULL when not ranked.
- `value_index` = round(100 x (1 - (w x rent_percentile + (1 - w) x condition_percentile))), with `w` = var `value_rent_weight` 0.5. 100 = cheapest and least cited among ranked NTAs.

## Acceptance criteria

1. The model, its `.yml` (descriptions on every column, including what the index means and doesn't), and tests:
   - `unique` and `not_null` on `nta_building_type_id`; `accepted_values` on `building_type`.
   - A singular test: for every NTA, the 'all' row's `building_count` and `unit_count` equal elevator plus walk-up.
   - A singular test: `value_index` and both percentiles are between 0 and 100 (or 0 and 1) when ranked, and NULL when not.
   - The 'all' rows' `violations_per_10_units` match `mart_neighborhood_condition`.
2. `scripts/export_value.py` writes `docs/data/neighborhood_value.json` as `{"all": {nta_code: {...}}, "elevator": {...}, "walkup": {...}}`, rounded, and added to the Makefile's `export` target. Print the file size; keep it under 300 KB.
3. The page gets a building-type control (All / Elevator / Walk-up) and a third Color by option, "Value index", each with its own legend. The tooltip shows the value index and both percentiles for the selected type, or "Not ranked (fewer than 20 rental buildings of this type)". Existing rent and HPD views keep working.
4. A note on the page under the map: the index is relative to other neighborhoods, rent is the neighborhood median asking rent for all listings, and condition is derived from public HPD records.
5. Checked in a browser with `make serve`. Screenshots or a short description of each view in the PR.
6. The PR lists the top 10 and bottom 10 NTAs by value index in the 'all' view, for Kevin to sanity-check against what he knows of the city.
7. Full `dbt build` passes.

## Out of scope

- Splitting rent by building type (no source for it).
- Changing the HPD weights or window.
- README findings; Kevin decides later whether the index earns a bullet.

## Teaches (for the recap)

Window functions (`percent_rank`, partitions). Grain design: long format (NTA x type) vs three wide column sets. Composite indexes, what they hide, and why to keep the parts visible. Reconcile tests across grains.
