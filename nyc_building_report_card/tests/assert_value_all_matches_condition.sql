-- The 'all' rows of mart_neighborhood_value use the same pooled formula as
-- mart_neighborhood_condition, so violations_per_10_units must match it
-- for every NTA (both NULL counts as a match).
-- Returns the NTAs that differ; zero rows means it passes.
-- Written by Claude Code from specs/05-value-view.md (Dec 8, 2026).

select
    value.nta_code,
    value.violations_per_10_units     as value_rate,
    condition.violations_per_10_units as condition_rate
from {{ ref('mart_neighborhood_value') }} as value
join {{ ref('mart_neighborhood_condition') }} as condition
    on value.nta_code = condition.nta_code
where value.building_type = 'all'
  and value.violations_per_10_units is distinct from condition.violations_per_10_units
