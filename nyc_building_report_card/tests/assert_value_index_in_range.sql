-- In mart_neighborhood_value, ranked rows have both percentiles between 0
-- and 1 and value_index between 0 and 100; unranked rows have all three NULL.
-- Returns the rows that break this; zero rows means it passes.
-- Written by Claude Code from specs/05-value-view.md (Dec 8, 2026).

select
    nta_building_type_id,
    is_ranked,
    rent_percentile,
    condition_percentile,
    value_index
from {{ ref('mart_neighborhood_value') }}
where
    (is_ranked and not (
        rent_percentile between 0 and 1
        and condition_percentile between 0 and 1
        and value_index between 0 and 100
    ))
    or (is_ranked and (rent_percentile is null or condition_percentile is null or value_index is null))
    or (not is_ranked and (rent_percentile is not null or condition_percentile is not null or value_index is not null))
