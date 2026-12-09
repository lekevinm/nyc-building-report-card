-- One row per rental building in dim_building (142,940), with what the
-- shortlist page's building card shows: address, neighborhood, building
-- facts from PLUTO, and its HPD violations over the 24-month window.
--
-- monthly_violation_counts is a list with one count per calendar month, from
-- the window's start month to its end month, oldest first. The window starts
-- and ends mid-month, so it covers 25 calendar months and the first and last
-- are partial. window_start_month says which month the list starts at.
-- A list column (not a long bbl x month table) keeps the mart at one row per
-- building, and the export writes it straight into the card's bar chart.
--
-- Public PLUTO and HPD fields only: no owner or management names.
-- Written by Claude Code from specs/07-building-shortlist.md, part 07a (Dec 8, 2026).

with buildings as (
    select
        bbl,
        address,
        zipcode,
        nta_code,
        has_elevator,
        bldgclass,
        unitsres,
        numfloors,
        yearbuilt
    from {{ ref('dim_building') }}
),

scores as (
    select
        bbl,
        violation_count,
        class_a_count,
        class_b_count,
        class_c_count,
        open_count,
        violation_points,
        violation_score
    from {{ ref('int_buildings__violations') }}
),

nta_names as (
    select nta_code, nta_name
    from {{ ref('mart_neighborhood_profile') }}
),

-- The same window as fct_violations and mart_neighborhood_condition.
window_months as (
    select
        date_trunc('month', max(window_end_date) - interval ({{ var('hpd_window_months') }}) month + interval 1 day) as start_month,
        date_trunc('month', max(window_end_date))                                                                  as end_month
    from {{ ref('fct_violations') }}
),

months as (
    select cast(month as date) as month
    from window_months,
        generate_series(window_months.start_month, window_months.end_month, interval 1 month) as t (month)
),

violation_months as (
    select
        bbl,
        cast(date_trunc('month', inspection_date) as date) as month,
        count(*)                                           as violations
    from {{ ref('fct_violations') }}
    where bbl in (select bbl from buildings)
    group by 1, 2
),

last_inspection as (
    select
        bbl,
        max(inspection_date) as last_inspection_date
    from {{ ref('fct_violations') }}
    group by bbl
),

-- Every building x every month, with 0 where it had no violations, then one
-- list per building in month order.
monthly as (
    select
        buildings.bbl,
        list(coalesce(violation_months.violations, 0) order by months.month) as monthly_violation_counts
    from buildings
    cross join months
    left join violation_months
        on buildings.bbl = violation_months.bbl
        and months.month = violation_months.month
    group by buildings.bbl
),

final as (
    select
        buildings.bbl,
        buildings.address,
        buildings.zipcode,
        buildings.nta_code,
        nta_names.nta_name,
        buildings.has_elevator,
        buildings.bldgclass,
        buildings.unitsres,
        buildings.numfloors,
        buildings.yearbuilt,
        scores.violation_count,
        scores.class_a_count,
        scores.class_b_count,
        scores.class_c_count,
        scores.open_count,
        scores.violation_points,
        scores.violation_score,
        last_inspection.last_inspection_date,
        cast(window_months.start_month as date) as window_start_month,
        monthly.monthly_violation_counts
    from buildings
    join scores
        on buildings.bbl = scores.bbl
    left join nta_names
        on buildings.nta_code = nta_names.nta_code
    left join last_inspection
        on buildings.bbl = last_inspection.bbl
    join monthly
        on buildings.bbl = monthly.bbl
    cross join window_months
)

select * from final
