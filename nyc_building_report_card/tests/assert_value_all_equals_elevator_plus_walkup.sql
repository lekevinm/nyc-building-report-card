-- For every NTA in mart_neighborhood_value, the 'all' row's building_count
-- and unit_count equal the elevator row's plus the walk-up row's.
-- Returns one row per NTA that doesn't add up; zero rows means it passes.
-- Written by Claude Code from specs/05-value-view.md (Dec 8, 2026).

with pivoted as (

    select
        nta_code,
        sum(building_count) filter (where building_type = 'all')     as all_buildings,
        sum(building_count) filter (where building_type <> 'all')    as typed_buildings,
        sum(unit_count) filter (where building_type = 'all')         as all_units,
        sum(unit_count) filter (where building_type <> 'all')        as typed_units
    from {{ ref('mart_neighborhood_value') }}
    group by nta_code

)

select *
from pivoted
where all_buildings <> typed_buildings
   or all_units <> typed_units
