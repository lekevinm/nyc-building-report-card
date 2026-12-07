-- One row per HPD violation in the download (violations inspected in the last
-- 25 months). Staging only renames and casts; no filters. Class I rows and
-- rows outside the 24-month window stay here, and fct_violations drops them.
-- Written by Claude for SPEC Follow-up 1 (Dec 7, 2026).

with source as (
    select * from {{ source('raw', 'raw_hpd_violations') }}
),

renamed as (
    select
        cast(violationid as bigint)                       as violation_id,

        -- Most rows carry a BBL. Where HPD left it blank, rebuild it from its
        -- parts: 1 digit of borough, 5 of block, 4 of lot (1 / 585 / 21 ->
        -- 1005850021). try_cast gives NULL rather than a wrong BBL if a part
        -- isn't a number.
        coalesce(
            try_cast(bbl as bigint),
            try_cast(boroid as bigint) * 1000000000
                + try_cast(block as bigint) * 10000
                + try_cast(lot as bigint)
        )                                                 as bbl,
        try_cast(bbl as bigint) is null                   as is_bbl_rebuilt,
        try_cast(bin as bigint)                           as bin,
        cast(boroid as integer)                           as boro_code,

        upper(trim(class))                                as violation_class,   -- A, B, C or I
        ordernumber                                       as order_number,      -- HPD's code for what was cited

        -- Socrata dates arrive as text like 2026-11-22T00:00:00.000.
        cast(try_cast(inspectiondate as timestamp) as date)    as inspection_date,
        cast(try_cast(novissueddate as timestamp) as date)     as nov_issued_date,
        cast(try_cast(currentstatusdate as timestamp) as date) as current_status_date,

        currentstatus                                     as current_status,
        violationstatus = 'Open'                          as is_open,
        rentimpairing = 'Y'                               as is_rent_impairing
    from source
)

select * from renamed
