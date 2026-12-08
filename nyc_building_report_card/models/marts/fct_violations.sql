-- One row per HPD violation of class A, B or C inspected in the 24 months
-- ending at the newest inspection in the data, with its class weight.
-- Class I (information orders) drops out here.
--
-- Built as a plain table so the condition layer is ready now. SPEC Follow-up 1
-- makes this model incremental, hand-built by Kevin; that stays the exercise.
-- Written by Claude (Dec 7, 2026).

with violations as (
    select * from {{ ref('stg_hpd__violations') }}
),

-- Taken from the data rather than today's date, the same way the rent marts
-- take their latest month, so a late publish by the city doesn't empty the
-- newest weeks of the window.
window_end as (
    select max(inspection_date) as end_date
    from violations
),

-- The weights live in dbt_project.yml (var hpd_class_weights). This loop
-- writes one "when" line per class, so changing the var changes the SQL.
-- Look in target/compiled/ after a build to see the result.
weighted as (
    select
        violations.violation_id,
        violations.bbl,
        violations.violation_class,
        case violations.violation_class
            {%- for class, weight in var('hpd_class_weights').items() %}
            when '{{ class }}' then {{ weight }}
            {%- endfor %}
        end                                  as class_weight,
        violations.inspection_date,
        violations.nov_issued_date,
        violations.current_status,
        violations.is_open,
        violations.is_rent_impairing,
        window_end.end_date                  as window_end_date
    from violations
    cross join window_end
    where violations.violation_class in (
            {%- for class in var('hpd_class_weights') %}'{{ class }}'{% if not loop.last %}, {% endif %}{% endfor -%}
        )
      -- 24 months back from the end date, exclusive at the start:
      -- end 2026-11-30 keeps 2024-12-01 and drops 2024-11-30.
      and violations.inspection_date > window_end.end_date - interval ({{ var('hpd_window_months') }}) month
)

select * from weighted
