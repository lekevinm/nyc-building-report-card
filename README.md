# NYC Building Report Card

A dbt + DuckDB project that turns four NYC public datasets into one table per neighborhood: what rentals cost, what the rental buildings are like, and how often HPD inspectors cite them. The output feeds a map of the city's 262 neighborhoods (2020 NTAs).

Every score here is derived from public records. It describes what was inspected and cited, not whether a building is safe.

## The question

For each NYC neighborhood: what do rentals cost, what kind of buildings are they in, and what does HPD's violation record say about their condition?

## Findings

From the first full run, with violations inspected from 2024-12-06 to 2026-12-05. `analyses/hpd_match_rate.sql` has the join coverage numbers.

- **Scope:** 142,940 rental buildings (PLUTO class C or D, 3+ units, co-ops excluded).
- **Violations:** 1,732,125 class A, B and C violations in the window. 1,461,491 of them (84.4%) land on an in-scope rental building placed in a neighborhood. The rest fall on buildings outside the scope (condos, co-ops, 1 to 2 family homes) or on lots that couldn't be placed.
- **No violations:** 39.6% of rental buildings had none in the window.
- **Spread:** among the 192 neighborhoods with 20+ rental buildings, the median has 16.4 weighted violations per 10 units, and the range runs from 1.0 (Financial District-Battery Park City) to 90.7 (Belmont).
- **Most cited:** 8 of the 10 neighborhoods with the most weighted violations per 10 units (20+ rental buildings) are in the Bronx: Belmont, Fordham Heights, West Farms, Tremont, Highbridge, Mount Hope, University Heights (North)-Fordham and Mount Eden-Claremont (West). The other two are Flatbush in Brooklyn and Rosebank-Shore Acres-Park Hill on Staten Island.
- **By borough:** the median Bronx neighborhood (20+ rental buildings) scores 43.1, then Brooklyn 20.0, Staten Island 14.9, Queens 11.2 and Manhattan 5.6.
- **Rent and condition:** across 171 neighborhoods with both numbers, rent and violations move in opposite directions (Spearman -0.48). The split is at the top: the cheapest and middle thirds by rent both sit near 19 to 20 per 10 units, the priciest third ($3,200+) at 8.6.

  ![Scatter of 171 neighborhoods: neighborhoods with higher 12-month median asking rents have fewer weighted HPD violations per 10 units (Spearman -0.48). Bronx neighborhoods cluster at low rents and high violation rates; Manhattan neighborhoods at high rents and low rates.](docs/img/rent_vs_violations.png)
- **Why two numbers:** in Rosebank-Shore Acres-Park Hill, three large complexes on one Park Hill block hold 82% of the neighborhood's points. Its median building scores 0 while its pooled rate is 79. The map shows the pooled rate and the tooltip carries the shares, so one complex can't hide behind a median or stand in for a whole area.

## Data

| Source | What it gives | Grain |
|---|---|---|
| PLUTO 26v3 (DCP) | building class, units, floors, year built, location | tax lot (BBL) |
| 2020 NTA boundaries (DCP, Open Data 9nt8-h7nd) | neighborhood polygons | NTA |
| StreetEasy median asking rent | monthly median asking rent | StreetEasy neighborhood x month |
| HPD Housing Maintenance Code Violations (Open Data wvxf-dwi5) | class, dates, status | violation |

## Models

**Docs:** every model, column and test, with the lineage graph from raw tables to the map, at [lekevinm.github.io/nyc-building-report-card/dbt](https://lekevinm.github.io/nyc-building-report-card/dbt/). Rebuild it with `make docs`.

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
python -m venv .venv && .venv/bin/pip install -r requirements.txt
make all     # download, load, build, export (the HPD download takes about 40 minutes)
make serve   # open http://localhost:8000
```

`make help` lists every target. Each one runs a step below, with the `.venv` tools, so there's no need to activate the venv. Step by step:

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
- Some of the highest building scores are 3-unit walk-ups with 250 to 540 violations each. PLUTO's unit count is probably wrong for those lots, or several buildings share one lot. That inflates the building score, but barely moves a neighborhood's rate, which pools points over all its units.
- StreetEasy rents are asking rents for listed units, not what sitting tenants pay.
- No owner or landlord names are kept anywhere in the models.
