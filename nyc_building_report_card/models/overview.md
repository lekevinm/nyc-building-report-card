{% docs __overview__ %}
# NYC Building Report Card

For each NYC neighborhood (the 262 2020 NTAs), this project asks what rentals cost, what kind of buildings they're in, and what HPD's violation record says about their condition. It joins four public datasets: PLUTO tax lots, the 2020 NTA boundaries, StreetEasy median asking rents and HPD Housing Maintenance Code violations. Scores are derived from public HPD records. They describe what inspectors cited, not whether a building is safe.

The models run in three layers on DuckDB. Staging views (`stg_`) only rename and cast the all-text raw tables. Intermediate tables (`int_`) do the joins: lots to neighborhoods, and violations to rental buildings. Marts (`dim_`, `fct_`, `mart_`) are what the map and the analyses read. Click the lineage icon at the bottom right to see the graph, which ends at the map page.

The map is at [lekevinm.github.io/nyc-building-report-card](https://lekevinm.github.io/nyc-building-report-card/), and the code, findings and how to run it are in the [GitHub README](https://github.com/lekevinm/nyc-building-report-card).
{% enddocs %}
