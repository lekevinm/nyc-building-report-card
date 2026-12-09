-- One row per 2020 NTA per building type (262 x 3 = 786): 'all' rental
-- buildings, 'elevator' only (PLUTO class D) and 'walkup' only (class C).
-- Each row has the type's condition numbers, the NTA's rent, and a value
-- index that combines a rent percentile and a condition percentile.
--
-- Rent is neighborhood-wide: StreetEasy's median asking rent isn't split by
-- building type, so rent_12m_median is the same in all three rows of an NTA.
-- rent_percentile can still differ a little between types, because each type
-- ranks a different set of NTAs (only those with 20+ buildings of the type).
--
-- Percentiles are percent_rank() among ranked NTAs of the same type,
-- citywide: 0 = cheapest / fewest violations per 10 units, 1 = the most.
-- value_index = round(100 * (1 - (w * rent_percentile + (1 - w) * condition_percentile)))
-- with w = var('value_rent_weight'). 100 = cheapest and least cited among
-- ranked NTAs. It's relative to other neighborhoods, not an absolute grade.
-- Written by Claude Code from specs/05-value-view.md (Dec 8, 2026).

with building_types as (
    select * from (values ('all'), ('elevator'), ('walkup')) as t (building_type)
),

ntas as (
    select
        nta_code,
        nta_type,
        rent_12m_median
    from {{ ref('mart_neighborhood_profile') }}
),

-- Each building counts in 'all' and in its own type.
buildings as (
    select nta_code, 'all' as building_type, unitsres, violation_points, violation_score
    from {{ ref('int_buildings__violations') }}
    where nta_code is not null

    union all

    select
        nta_code,
        case when has_elevator then 'elevator' else 'walkup' end as building_type,
        unitsres,
        violation_points,
        violation_score
    from {{ ref('int_buildings__violations') }}
    where nta_code is not null
),

per_type as (
    select
        nta_code,
        building_type,
        count(*)                as building_count,
        sum(unitsres)           as unit_count,
        sum(violation_points)   as violation_points,
        median(violation_score) as median_building_score
    from buildings
    group by nta_code, building_type
),

-- Every NTA gets all three rows, with zeros where it has no buildings of a type.
nta_by_type as (
    select
        ntas.nta_code,
        building_types.building_type,
        ntas.nta_type,
        ntas.rent_12m_median,
        coalesce(per_type.building_count, 0)                            as building_count,
        coalesce(per_type.unit_count, 0)                                as unit_count,
        -- Pooled within the type, the same formula as mart_neighborhood_condition.
        round(per_type.violation_points * 10.0 / per_type.unit_count, 2) as violations_per_10_units,
        round(per_type.median_building_score, 2)                        as median_building_score
    from ntas
    cross join building_types
    left join per_type
        on ntas.nta_code = per_type.nta_code
        and building_types.building_type = per_type.building_type
),

flagged as (
    select
        *,
        nta_type = 0
            and rent_12m_median is not null
            and building_count >= {{ var('value_min_buildings') }} as is_ranked
    from nta_by_type
),

-- percent_rank() over ranked rows only. Unranked rows get NULL below.
ranked as (
    select
        nta_code,
        building_type,
        percent_rank() over (partition by building_type order by rent_12m_median)         as rent_percentile,
        percent_rank() over (partition by building_type order by violations_per_10_units) as condition_percentile
    from flagged
    where is_ranked
),

final as (
    select
        flagged.nta_code || '-' || flagged.building_type    as nta_building_type_id,
        flagged.nta_code,
        flagged.building_type,
        flagged.building_count,
        flagged.unit_count,
        flagged.violations_per_10_units,
        flagged.median_building_score,
        flagged.rent_12m_median,
        flagged.is_ranked,
        round(ranked.rent_percentile, 3)                    as rent_percentile,
        round(ranked.condition_percentile, 3)               as condition_percentile,
        cast(round(100 * (1 - (
            {{ var('value_rent_weight') }} * ranked.rent_percentile
            + (1 - {{ var('value_rent_weight') }}) * ranked.condition_percentile
        ))) as integer)                                     as value_index
    from flagged
    left join ranked
        on flagged.nta_code = ranked.nta_code
        and flagged.building_type = ranked.building_type
)

select * from final
