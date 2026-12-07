# NYC Building Report Card

A dbt + DuckDB project that turns four NYC public datasets into one table per neighborhood: what rentals cost, what the rental buildings are like, and how often HPD inspectors cite them. The output feeds a map of the city's 262 neighborhoods (2020 NTAs).

Every score here is derived from public records. It describes what was inspected and cited, not whether a building is safe.

## The question

For each NYC neighborhood: what do rentals cost, what kind of buildings are they in, and what does HPD's violation record say about their condition?

## Findings

_Filled in from the first full run (December 2026). See `analyses/hpd_match_rate.sql` for the join coverage numbers._

- Rental buildings in scope: 142,940 (PLUTO class C or D, 3+ units, co-ops excluded).
- HPD violations in the 24-month window: TODO
- Share of those violations that land on an in-scope rental building: TODO
- Neighborhoods with the highest weighted violations per 10 units: TODO
- Share of rental buildings with no violations in the window: TODO

## Data

| Source | What it gives | Grain |
|---|---|---|
| PLUTO 26v3 (DCP) | building class, units, floors, year built, location | tax lot (BBL) |
| 2020 NTA boundaries (DCP, Open Data 9nt8-h7nd) | neighborhood polygons | NTA |
| StreetEasy median asking rent | monthly median asking rent | StreetEasy neighborhood x month |
| HPD Housing Maintenance Code Violations (Open Data wvxf-dwi5) | class, dates, status | violation |

## Models

```
raw (data/nyc.duckdb, loaded as text by scripts/load.py)
 └─ staging        stg_pluto__lots, stg_nta__boundaries, stg_streeteasy__rents, stg_hpd__violations
     └─ intermediate   int_lots__nta (spatial join), int_buildings__violations
         └─ marts      dim_building, fct_violations,
                       mart_neighborhood_profile, mart_rent_monthly, mart_neighborhood_condition
```

- **Staging** renames and casts. Raw tables are all text, so a bad value fails loudly at a cast instead of being guessed by the loader.
- **int_lots__nta** places every lot's point in a 2020 NTA polygon (DuckDB spatial).
- **dim_building** is one row per rental building in scope.
- **fct_violations** is one row per HPD violation in the window, with a class weight (A=1, B=3, C=5; class I information orders carry no points and are dropped).
- **int_buildings__violations** is one row per rental building: counts by class, open count, weighted points and a score (points per 10 units).
- **mart_neighborhood_condition** is one row per NTA: weighted violations per 10 units (pooled), the median building score, and the share of buildings with any violation, with a class C violation, and still open.

The weights and window are dbt vars in `dbt_project.yml` (`hpd_class_weights`, `hpd_window_months`), so a different choice is one flag: `dbt build --vars '{hpd_window_months: 12}'`.

## Tests

- Generic tests on every key (unique, not_null, accepted_values, relationships between models).
- Source freshness on the HPD extract (warn after 14 days, error after 45).
- A unit test on `fct_violations` that pins the window edge and the class weights with five hand-made rows.
- `assert_matched_ntas_have_rent`: neighborhoods with 10+ rental buildings must have both rent figures, except a named list.
- `assert_violation_points_reconcile`: points add up the same at violation, building and neighborhood grain, so nothing is lost or double counted between layers.

## How to run

Python 3.13, from the repo root:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/download.py          # PLUTO, StreetEasy, NTAs
python scripts/download_hpd.py      # HPD violations, last 25 months (set NYC_OPEN_DATA_APP_TOKEN to go faster)
python scripts/load.py              # raw tables in data/nyc.duckdb
cd nyc_building_report_card && dbt build && cd ..
python scripts/export.py            # map data
python scripts/export_condition.py  # condition layer for the map
python -m http.server -d docs 8000  # open http://localhost:8000
```

## Limits

- Violations reflect where HPD inspected, which follows tenant complaints. A neighborhood where tenants call 311 more will show more violations for the same conditions.
- The score counts violations, not their severity inside a class or how fast they were fixed.
- Buildings with no violations in the window score 0, which can mean well kept or rarely inspected.
- StreetEasy rents are asking rents for listed units, not what sitting tenants pay.
- No owner or landlord names are kept anywhere in the models.
