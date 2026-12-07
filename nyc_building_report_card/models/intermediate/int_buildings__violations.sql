-- One row per rental building in dim_building (142,940), with its HPD
-- violations in the 24-month window and a condition score:
--   violation_score = weighted violation points per 10 residential units.
-- A building with no violations in the window stays in with zeros, so the
-- neighborhood rollups count it.
-- Violations at BBLs outside dim_building (co-ops, condos, 1- and 2-family
-- houses and others) drop out here; analyses/hpd_match_rate.sql counts them.
-- Written by Claude for SPEC Follow-up 1 (Dec 7, 2026).

with buildings as (
    select
        bbl,
        nta_code,
        has_elevator,
        unitsres
    from {{ ref('dim_building') }}
),

per_building as (
    select
        bbl,
        count(*)                                        as violation_count,
        count(*) filter (where violation_class = 'A')   as class_a_count,
        count(*) filter (where violation_class = 'B')   as class_b_count,
        count(*) filter (where violation_class = 'C')   as class_c_count,
        count(*) filter (where is_open)                 as open_count,
        sum(class_weight)                               as violation_points
    from {{ ref('fct_violations') }}
    group by bbl
),

joined as (
    select
        buildings.bbl,
        buildings.nta_code,
        buildings.has_elevator,
        buildings.unitsres,
        coalesce(per_building.violation_count, 0)   as violation_count,
        coalesce(per_building.class_a_count, 0)     as class_a_count,
        coalesce(per_building.class_b_count, 0)     as class_b_count,
        coalesce(per_building.class_c_count, 0)     as class_c_count,
        coalesce(per_building.open_count, 0)        as open_count,
        coalesce(per_building.violation_points, 0)  as violation_points,
        -- unitsres is 3 or more in dim_building, so no divide by zero.
        round(coalesce(per_building.violation_points, 0) * 10.0 / buildings.unitsres, 2) as violation_score
    from buildings
    left join per_building
        on buildings.bbl = per_building.bbl
)

select * from joined
