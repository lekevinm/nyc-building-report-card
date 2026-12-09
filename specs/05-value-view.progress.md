# 05-value-view progress

Spec: `specs/05-value-view.md`. Branch: `05-value-view`, from `main` at e66321a (specs 00 and 01 merged; 03 is open as PR 8 and isn't needed here).

## Steps

- [x] 1. Write this progress file and commit it.
- [x] 2. Vars `value_min_buildings` and `value_rent_weight` in `dbt_project.yml`; `models/marts/mart_neighborhood_value.sql` and `.yml` with descriptions on every column, and the generic tests (unique and not_null on the key, accepted_values on `building_type`). Check: `dbt build -s +mart_neighborhood_value+` passes, 786 rows.
- [x] 3. Singular tests: all = elevator + walk-up counts; percentiles and index in range when ranked and NULL when not; 'all' rows' `violations_per_10_units` match `mart_neighborhood_condition`. Check: `dbt build -s mart_neighborhood_value+` passes.
- [x] 4. `scripts/export_value.py` writes `docs/data/neighborhood_value.json`, and it's added to the Makefile's `export` target. Check: `make export`, size under 300 KB. Push the branch.
- [x] 5. Page: building-type control (All / Elevator / Walk-up), a "Value index" Color by option, a legend per view, the tooltip lines, and the note under the map. Check: `make serve` in a browser, each view.
- [x] 6. Top 10 and bottom 10 by value index ('all'), full `dbt build`, push, PR.

## Open questions and defaults used

- **Rent by building type.** StreetEasy's rent is neighborhood-wide, so `rent_12m_median` and `rent_percentile` are the same in all three views, and only the condition side changes. Default (the spec's): keep that, and say so on the page and in the model docs. Kevin didn't change it in the spec. One catch: the spec says the rent *percentile* is the same in all three views, but its own percentile default ranks within each building type, and each type ranks a different set of NTAs (171 / 119 / 170). So `rent_percentile` drifts a little between types, while `rent_12m_median` is identical. Default: follow the percentile rule as written and say so in the docs. Ranking rent across the 'all' set for every type would be the other choice.
- **Which building_count gates `is_ranked`.** Default: the count of rental buildings *of that type* in the NTA, so an NTA can be ranked in 'all' and not in 'elevator'. That matches the tooltip text in the spec ("fewer than 20 rental buildings of this type").
- **Ties in `percent_rank()`.** Tied values share the lowest percentile, which is what `percent_rank()` does. No change.
- **`condition_percentile` input.** Default: `violations_per_10_units` (the pooled rate, what the map's HPD view shows), not `median_building_score`. The spec's formula says "condition-score percentile" and the defaults say "fewest violations per 10 units", so the pooled rate it is.
- **Rounding.** `value_index` is a whole number. The percentiles keep 3 decimals in the mart, and the export rounds the rates to 2.
- **What the Building type toggle changes.** Default: only the value index view and the tooltip's value rows. The rent and HPD views keep showing all rental buildings, as before, so they "keep working" unchanged. The control's heading says "(value index)".
- **Not-ranked wording.** The spec's line "Not ranked (fewer than 20 rental buildings of this type)" is used when that's the reason. NTAs with 20+ buildings but no StreetEasy rent say "Not ranked (no StreetEasy rent)", and parks and airports say "Not ranked (not a residential area)", so the tooltip never gives a wrong reason.
- **Map colors for the index.** Default: 5 equal bins of 20 points, with a higher index drawn darker so it matches the other two views (darker = more). The legend says "higher = cheaper and fewer violations".

## Commands

```bash
cd nyc_building_report_card && ../.venv/bin/dbt build -s +mart_neighborhood_value+
make export
make serve    # http://localhost:8000
cd nyc_building_report_card && ../.venv/bin/dbt build
```

## Results

- Step 2: `dbt build -s +mart_neighborhood_value+` PASS=81. 786 rows. Ranked NTAs: all 171, elevator 119, walkup 170. value_index ranges 16 to 84 (all), 24 to 79 (elevator), 16 to 88 (walkup). The index never reaches 0 or 100, because no NTA is both the cheapest and the least cited.
- Step 3: three singular tests (`assert_value_all_equals_elevator_plus_walkup`, `assert_value_index_in_range`, `assert_value_all_matches_condition`) pass. `dbt build -s mart_neighborhood_value+` PASS=13.
- Step 4: `make export` writes `docs/data/neighborhood_value.json`, 150 KB (budget 300). It has 262 NTAs per type, ranked 171 / 119 / 170. The other `docs/data/` files are unchanged. Branch pushed.
- Step 5: checked in the browser against `docs/` on localhost:8000, at 1280 x 900 and at the pane's default size, with no console errors. Rent and HPD legends are unchanged. Value view fill counts match the ranked counts: all 171 (0 to 20: 2, 20 to 40: 38, 40 to 60: 89, 60 to 80: 38, 80 to 100: 4), elevator 119, walkup 170, with 65 non-residential NTAs in every view. Tooltip checks: Financial District-Battery Park City shows index 52 in all (rent 95th, violations 0th) and in elevator (93rd, 3rd), and "Not ranked (fewer than 20 rental buildings of this type)" in walk-up. West Farms shows "Not ranked (no StreetEasy rent)" and Pelham Bay Park "not a residential area". The legend subtitle follows the type. At the pane's small default height the legend overlaps the bottom of the Color by panel, which the taller top-right panel makes more likely. It doesn't at 1280 x 900.
- Step 6: full `dbt build` PASS=96 (1 seed, 8 tables, 4 views, 82 data tests, 1 unit test). Top and bottom 10 are in the PR.
