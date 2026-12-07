-- How many of the window's violations land on a building in the project, and
-- where the rest go. Compile and run with:
--   dbt compile -s hpd_match_rate
--   then paste target/compiled/.../hpd_match_rate.sql into DuckDB, or run
--   dbt show --inline "$(cat target/compiled/nyc_building_report_card/analyses/hpd_match_rate.sql)"
-- Written by Claude for Follow-up 1 (Dec 7, 2026).

with v as (
    select
        fct_violations.violation_id,
        fct_violations.bbl,
        dim_building.bbl is not null      as in_rentals,
        stg_pluto__lots.bbl is not null   as in_pluto,
        dim_building.nta_code is not null as placed_in_nta
    from {{ ref('fct_violations') }}
    left join {{ ref('dim_building') }}
        on fct_violations.bbl = dim_building.bbl
    left join {{ ref('stg_pluto__lots') }}
        on fct_violations.bbl = stg_pluto__lots.bbl
)

select
    case
        when bbl is null       then '1. no BBL'
        when in_rentals and placed_in_nta then '2. rental building, placed in an NTA'
        when in_rentals        then '3. rental building, no NTA'
        when in_pluto          then '4. other PLUTO lot (co-op, condo, 1-2 family, other class)'
        else                        '5. BBL not in PLUTO 26v3'
    end                                                   as outcome,
    count(*)                                              as violations,
    round(100.0 * count(*) / sum(count(*)) over (), 1)    as pct
from v
group by 1
order by 1
