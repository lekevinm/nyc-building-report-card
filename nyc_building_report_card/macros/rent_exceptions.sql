{#
  rent_exceptions(): the NTAs allowed to be missing a rent, per column, in one
  place. Two tests read it:
    tests/assert_matched_ntas_have_rent.sql       (error) skips these NTAs
    tests/assert_rent_exceptions_still_needed.sql (warn)  flags any that has its rent back
  Reasons are from the Dec 8, 2026 data (StreetEasy's latest month is Oct 2026).
  To add or drop an NTA, change the list here and its reason line.
  Written by Claude Code from specs/06-monthly-refresh.md (Dec 8, 2026).
#}

{% macro rent_exceptions() %}

    {#
      rent_latest: the NTA's StreetEasy area has no rent in the latest month.
        BX0202 Longwood            "Longwood" has none for Oct 2026 (last Sep 2026)
        BX1004 Co-op City          "Co-op City" has none since May 2025
        BX1104 Allerton            "Laconia" has none since Jun 2026
    #}
    {% set rent_latest = ['BX0202', 'BX1004', 'BX1104'] %}

    {#
      rent_12m_median: fewer than var('rent_12m_min_months') (9) of the
      trailing 12 months have a rent.
        BX1001 Westchester Square     "Westchester Village" has 8 of 12
        QN0703 Bay Terrace-Clearview  "Clearview" has 7 of 12
        QN1304 Cambria Heights        "Cambria Heights" has 8 of 12
        BX1004 Co-op City             "Co-op City" has 0 of 12
        BX1104 Allerton               "Laconia" has 5 of 12
    #}
    {% set rent_12m_median = ['BX1001', 'QN0703', 'QN1304', 'BX1004', 'BX1104'] %}

    {{ return({'rent_latest': rent_latest, 'rent_12m_median': rent_12m_median}) }}

{% endmacro %}
