-- The reverse of assert_matched_ntas_have_rent: every NTA exempted in
-- macros/rent_exceptions.sql should still be missing the rent it was
-- exempted for. Returns one row per exempt NTA that now has that rent, so a
-- stale exemption gets flagged instead of hiding a later regression.
-- A warning, not an error: a rent coming back is good news, but the code
-- should then come off the list in the macro.
-- Written by Claude Code from specs/06-monthly-refresh.md (Dec 8, 2026).

{{ config(severity = 'warn') }}

{%- set exceptions = rent_exceptions() %}

with profile as (

    select
        nta_code,
        nta_name,
        rent_latest,
        rent_12m_median
    from {{ ref('mart_neighborhood_profile') }}

),

stale as (

    select nta_code, nta_name, 'rent_latest' as exempt_column, rent_latest as rent_now
    from profile
    where nta_code in ('{{ exceptions['rent_latest'] | join("', '") }}')
      and rent_latest is not null

    union all

    select nta_code, nta_name, 'rent_12m_median' as exempt_column, rent_12m_median as rent_now
    from profile
    where nta_code in ('{{ exceptions['rent_12m_median'] | join("', '") }}')
      and rent_12m_median is not null

)

select * from stale
