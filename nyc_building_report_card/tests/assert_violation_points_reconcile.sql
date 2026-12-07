-- Points shouldn't appear or vanish between layers. For rental buildings,
-- the points in fct_violations, in int_buildings__violations and (for
-- buildings placed in an NTA) in mart_neighborhood_condition must agree.
-- Returns a row only if a total differs; zero rows means the test passes.
-- Written by Claude for Follow-up 1 (Dec 7, 2026).

with fct as (
    select coalesce(sum(class_weight), 0) as points
    from {{ ref('fct_violations') }}
    where bbl in (select bbl from {{ ref('dim_building') }})
),

buildings as (
    select
        coalesce(sum(violation_points), 0)                                   as points,
        coalesce(sum(violation_count) filter (where nta_code is not null), 0) as placed_violations
    from {{ ref('int_buildings__violations') }}
),

mart as (
    select coalesce(sum(violation_count), 0) as placed_violations
    from {{ ref('mart_neighborhood_condition') }}
)

select
    fct.points                    as fct_points,
    buildings.points              as building_points,
    buildings.placed_violations   as building_placed_violations,
    mart.placed_violations        as mart_violations
from fct, buildings, mart
where fct.points != buildings.points
   or buildings.placed_violations != mart.placed_violations
