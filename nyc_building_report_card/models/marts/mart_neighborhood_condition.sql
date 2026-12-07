-- One row per 2020 NTA (all 262), with the HPD violation picture of its
-- rental buildings over the 24-month window. Joins to
-- mart_neighborhood_profile on nta_code.
--   violations_per_10_units: all the NTA's weighted points over all its
--     units, times 10. Big buildings count in proportion to their size.
--   median_building_score: the middle building's violation_score. Small
--     walk-ups count as much as towers.
-- The SPEC asked for the median; the pooled rate is added because many
-- buildings have no violations at all, which can pull the median to 0.
-- Written by Claude for SPEC Follow-up 1 (Dec 7, 2026).

with ntas as (
    select nta_code
    from {{ ref('stg_nta__boundaries') }}
),

window_dates as (
    select
        max(window_end_date)                                              as window_end_date,
        max(window_end_date) - interval ({{ var('hpd_window_months') }}) month + interval 1 day as window_start_date
    from {{ ref('fct_violations') }}
),

buildings as (
    select
        nta_code,
        count(*)                                        as building_count,
        sum(unitsres)                                   as unit_count,
        sum(violation_count)                            as violation_count,
        sum(class_c_count)                              as class_c_count,
        sum(open_count)                                 as open_count,
        sum(violation_points)                           as violation_points,
        count(*) filter (where violation_count > 0)     as buildings_with_violations,
        count(*) filter (where class_c_count > 0)       as buildings_with_class_c,
        median(violation_score)                         as median_building_score
    from {{ ref('int_buildings__violations') }}
    where nta_code is not null
    group by nta_code
),

final as (
    select
        ntas.nta_code,
        cast(window_dates.window_start_date as date)               as condition_window_start,
        window_dates.window_end_date                               as condition_window_end,
        coalesce(buildings.violation_count, 0)                     as violation_count,
        coalesce(buildings.class_c_count, 0)                       as class_c_count,
        coalesce(buildings.open_count, 0)                          as open_count,
        round(buildings.violation_points * 10.0 / buildings.unit_count, 2) as violations_per_10_units,
        round(buildings.median_building_score, 2)                  as median_building_score,
        round(buildings.buildings_with_violations / buildings.building_count, 3) as share_buildings_with_violations,
        round(buildings.buildings_with_class_c / buildings.building_count, 3)    as share_buildings_with_class_c,
        round(buildings.open_count / nullif(buildings.violation_count, 0), 3)    as share_still_open
    from ntas
    cross join window_dates
    left join buildings
        on ntas.nta_code = buildings.nta_code
)

select * from final
