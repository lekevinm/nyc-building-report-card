-- mart_building_card must match int_buildings__violations building for
-- building: the same buildings, the same counts and score, and a monthly
-- list that sums to violation_count with one entry per window month.
-- Returns the buildings that differ; zero rows means it passes.
-- Written by Claude Code from specs/07-building-shortlist.md, part 07a (Dec 8, 2026).

with card as (
    select * from {{ ref('mart_building_card') }}
),

scores as (
    select * from {{ ref('int_buildings__violations') }}
),

-- Calendar months from the card's start month to the month the window ends.
expected_months as (
    select date_diff(
        'month',
        (select min(window_start_month) from card),
        (select max(window_end_date) from {{ ref('fct_violations') }})
    ) + 1 as n
)

select
    coalesce(card.bbl, scores.bbl) as bbl,
    card.violation_count            as card_count,
    scores.violation_count          as int_count,
    list_sum(card.monthly_violation_counts) as monthly_sum,
    len(card.monthly_violation_counts)      as months_in_list
from card
full outer join scores
    on card.bbl = scores.bbl
cross join expected_months
where card.bbl is null
   or scores.bbl is null
   or card.violation_count  <> scores.violation_count
   or card.class_a_count    <> scores.class_a_count
   or card.class_b_count    <> scores.class_b_count
   or card.class_c_count    <> scores.class_c_count
   or card.open_count       <> scores.open_count
   or card.violation_score  <> scores.violation_score
   or coalesce(list_sum(card.monthly_violation_counts), 0) <> card.violation_count
   or len(card.monthly_violation_counts) <> expected_months.n
