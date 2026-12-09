# Tableau Public build checklist

The Tableau Public dashboard is the analysis companion to the map: the map is the renter tool, and the dashboard holds the findings (SPEC, "Tableau dashboard"). Kevin builds it in Tableau; this file lists the data and the steps, one section per chart in the SPEC's chart table, in the same order.

**None of these steps were tested.** Claude Code can't open Tableau, so the click paths come from Tableau's documented menus. Expect to adjust names and menus to your version of Tableau Public.

Written by Claude Code from specs/08-tableau-prep.md (Dec 8, 2026).

## Data

Run `make tableau` after `make build export`. It writes to `data/tableau/`, which is gitignored and rebuilt from the marts each time.

| File | Grain | Used by |
|---|---|---|
| `neighborhood_profile.csv` | one row per 2020 NTA (262): rents, building stock and the HPD condition columns | charts 1, 2, 3, 5 and the scatter |
| `nta.geojson` | one polygon per NTA, property `nta_code` | charts 1, 6, 10 |
| `buildings.csv` | one row per rental building (142,940): class, elevator, units, floors, year built, lat/lng and HPD counts and score | charts 4, 6 |
| `rent_monthly.csv` | one row per StreetEasy area per month (182 areas x 202 months, Jan 2010 to Oct 2026) | charts 7 to 10 |
| `nta_to_streeteasy.csv` | one row per NTA and StreetEasy area it maps to (222) | chart 10 |
| `neighborhood_value.csv` | one row per NTA per building type (786). Written once spec 05 is merged | the scatter section (optional) |

Data source setup, once:

1. **Neighborhoods**: connect to `nta.geojson` (Spatial file), then add `neighborhood_profile.csv` as a relationship on `nta_code` = `nta_code`. If Tableau Public won't read the GeoJSON, use `buildings.csv` latitude/longitude as building points instead (the SPEC's fallback).
2. **Buildings**: connect to `buildings.csv`. Set `bbl` to a dimension (Tableau will guess a measure) and `latitude`/`longitude` to geographic roles.
3. **Rents over time**: connect to `rent_monthly.csv`, then add `nta_to_streeteasy.csv` as a relationship on `area_name` = `streeteasy_area`. Check that `month` is a Date. Filter `area_type` to the level each chart needs: `borough`, `neighborhood` or `city`. Months with no rent are kept as NULL rows, so every area has all 202 months.

## 1. Filled map of NTAs by median rent

- **Concept:** spatial join; dimensions vs. measures.
- **File and fields:** Neighborhoods source. `Geometry`, `nta_code`, `nta_name`, `borough`, `rent_12m_median`, `nta_type`.
- **Click path:** double-click `Geometry`, then drag `nta_code` to Detail so each NTA is one mark (a dimension splits the view; a measure aggregates). Drag `rent_12m_median` to Color and pick a sequential palette. Filter `nta_type` = 0 to gray out parks and airports, or keep them and color NULL light gray. Add `nta_name` and `borough` to the tooltip.

## 2. Rent vs. elevator share, one dot per NTA

- **Concept:** continuous vs. discrete; tooltips.
- **File and fields:** Neighborhoods source. `elevator_share`, `rent_12m_median`, `nta_name`, `borough`, `building_count`.
- **Click path:** `elevator_share` to Columns and `rent_12m_median` to Rows (both green, continuous, so you get axes). Drag `nta_code` to Detail to get one dot per NTA. Then switch `borough` between Color (discrete, blue: one color each) and Rows (discrete: a separate pane each) to see the difference. Edit the tooltip: "<nta_name>: <rent_12m_median> 12-month median, <elevator_share> of <building_count> rental buildings have elevators."

## 3. Rent premium: NTA rent minus borough median

- **Concept:** FIXED LOD.
- **File and fields:** Neighborhoods source. `rent_12m_median`, `borough`, `nta_name`.
- **Calculated fields:**

  ```
  // Borough median rent  (one value per borough, whatever is in the view)
  { FIXED [Borough] : MEDIAN([Rent 12m Median]) }

  // Rent premium
  [Rent 12m Median] - [Borough median rent]
  ```

  This is the median of the NTAs' medians in each borough, not a median over listings. Say so in the tooltip.
- **Click path:** `nta_name` to Rows, `Rent premium` (SUM) to Columns, sort descending, `borough` to Color. Add a reference line at 0. A plain `MEDIAN([Rent 12m Median])` would change with the view's filters and level of detail; the FIXED one doesn't, and comparing the two is the lesson.

## 4. Building age histogram, walk-up vs. elevator

- **Concept:** calculated fields (era buckets); bins.
- **File and fields:** Buildings source. `yearbuilt`, `has_elevator`, `bbl`.
- **Calculated fields:**

  ```
  // Era
  IF [Yearbuilt] = 0 OR ISNULL([Yearbuilt]) THEN "Unknown"
  ELSEIF [Yearbuilt] < 1900 THEN "Before 1900"
  ELSEIF [Yearbuilt] < 1930 THEN "1900–1929"
  ELSEIF [Yearbuilt] < 1950 THEN "1930–1949"
  ELSEIF [Yearbuilt] < 1980 THEN "1950–1979"
  ELSEIF [Yearbuilt] < 2000 THEN "1980–1999"
  ELSE "2000 and later" END

  // Building type
  IF [Has Elevator] THEN "Elevator" ELSE "Walk-up" END
  ```

  59 buildings have no year built (0 in PLUTO), and the rest run from 1800 to 2026.
- **Click path:** right-click `yearbuilt` > Create > Bins, size 10. Bins to Columns, `CNT(bbl)` to Rows, `Building type` to Color. Then make a second sheet with `Era` on Columns in place of the bins and compare the two: bins are even widths, buckets are your own cut points.

## 5. Borough filter and a minimum-elevator-share control

- **Concept:** filters and parameters.
- **File and fields:** Neighborhoods source. `borough`, `elevator_share`.
- **Parameter and field:**

  ```
  // Parameter: Min elevator share. Float, range 0 to 1, step 0.05, current value 0.

  // Elevator share passes
  [Elevator Share] >= [Min elevator share]
  ```

- **Click path:** right-click `borough` > Show Filter, on the map and the scatter (apply to worksheets > selected). Right-click the parameter > Show Parameter. Drag `Elevator share passes` to Filters and keep True. A filter limits what's there; a parameter is a value you set and then use in a calc, which is why the elevator control needs both.

## 6. Clicking an NTA on the map filters the histogram

- **Concept:** dashboard actions.
- **Fields:** `nta_code` on the map (chart 1) and in Buildings (chart 4).
- **Click path:** put charts 1 and 4 on one dashboard. Dashboard > Actions > Add Action > Filter. Source sheet: the map. Run action on: Select. Target sheet: the histogram. Target filters: selected fields, `nta_code` (source) to `nta_code` (target), since the two sheets use different data sources. Clearing the selection: show all values.

## 7. Line chart: median asking rent by borough, monthly

- **Concept:** date parts vs. date values; continuous time axis.
- **File and fields:** Rents over time source. `month`, `median_asking_rent`, `area_name`, `area_type`.
- **Click path:** filter `area_type` = `borough`. Drag `month` to Columns, then use its menu to pick the green "Month" under the second list (date value, continuous), not the blue one in the first list (date part, discrete). `AVG(median_asking_rent)` to Rows, and `area_name` to Color. Try the blue MONTH(month) once to see why it folds every year onto twelve points. Rents for the five boroughs start in Jan 2010. Neighborhood histories start later and vary, so begin neighborhood charts where coverage is solid.

## 8. Line chart: year-over-year % change by borough

- **Concept:** table calculations (percent difference).
- **File and fields:** same as chart 7.
- **Calculated field (written out, in place of the quick table calc):**

  ```
  // YoY % change
  (SUM([Median Asking Rent]) - LOOKUP(SUM([Median Asking Rent]), -12))
    / ABS(LOOKUP(SUM([Median Asking Rent]), -12))
  ```

  Edit Table Calculation > Compute Using > Specific Dimensions > `month` only (so it restarts for each borough). The `-12` is a year back only because the mart keeps every month as a row, NULL rents included. Format as a percentage. The first 12 months of each line are NULL, which is expected.
- **Click path:** duplicate chart 7, swap the rent pill for `YoY % change`, and add a reference line at 0%. Compare it with Quick Table Calculation > Year over Year Growth, which should give the same line.

## 9. Line chart: rent growth indexed to 100 at a base month, for picked neighborhoods

- **Concept:** table calculations (index); parameters to choose the base month.
- **File and fields:** Rents over time source. `month`, `median_asking_rent`, `area_name`, filtered to `area_type` = `neighborhood`.
- **Parameter and field:**

  ```
  // Parameter: Base month. Date, allowable values: list from field `month`, current value Jan 2020.

  // Rent index (base = 100)
  100 * SUM([Median Asking Rent])
    / WINDOW_MAX(IF ATTR([Month]) = [Base month] THEN SUM([Median Asking Rent]) END)
  ```

  Compute Using: `month`. WINDOW_MAX picks the one non-NULL value (the base month's rent) across each line, so every line passes through 100 at the base month. A line whose area has no rent in the base month comes out blank, which is right.
- **Click path:** `month` (continuous Month) to Columns, `Rent index` to Rows, `area_name` to Color. Right-click `area_name` > Show Filter > Multiple values (dropdown) to pick neighborhoods. Show the Base month parameter.

## 10. Clicking an NTA on the map shows its StreetEasy neighborhood's rent line

- **Concept:** dashboard actions (second use).
- **Fields:** `nta_code` on the map, and `nta_code` from `nta_to_streeteasy.csv` in the Rents over time source.
- **Click path:** put the map and a neighborhood rent line (chart 7 filtered to `area_type` = `neighborhood`) on one dashboard. Add a Filter action. Source: the map, on Select. Target: the rent line. Selected fields: `nta_code` to `nta_code`. An NTA mapped to two StreetEasy areas shows two lines. One with no StreetEasy area (all of Staten Island, some Bronx areas) shows nothing; add a caption saying so.

## After Follow-up 1: rent vs. condition-score scatter (the "best value" chart)

Follow-up 1 is done, so the data is already in `neighborhood_profile.csv`.

- **Concept:** a relationship between two measures, the Tableau version of the README chart.
- **File and fields:** Neighborhoods source. `rent_12m_median`, `violations_per_10_units`, `building_count`, `borough`, `nta_name`.
- **Click path:** filter `building_count` >= 20 and both fields non-NULL (171 NTAs, the README filter). `rent_12m_median` to Columns, `violations_per_10_units` to Rows, then right-click its axis > Edit Axis > Logarithmic. `nta_code` to Detail and `borough` to Color. Analytics pane > Trend Line is optional; the README chart (spec 03, `make chart`) reports a Spearman rank correlation of -0.48. Tableau doesn't compute Spearman, so quote that number from there. Caption: "Derived from public HPD violation records, StreetEasy median asking rents and NYC PLUTO. Asking rents, not signed leases."
- **With spec 05 merged:** connect `neighborhood_value.csv` and color the map by `value_index` with a `building_type` filter (single value), as on the web map.

## Write-up outline (about 800 words; Kevin writes it)

- **The question:** for each NYC neighborhood, what do rentals cost, what kind of buildings are they in, and what does HPD's record say about their condition?
- **The data:** four public sources (PLUTO 26v3, 2020 NTAs, StreetEasy asking rents, 24 months of HPD violations) and the 142,940 rental buildings in scope.
- **Chart: the rent map:** where rent is high and low, with the borough premium from the FIXED LOD (chart 3).
- **Chart: rent over time:** borough lines and YoY change, and what the indexed lines show for a few neighborhoods since your base month (charts 7 to 9).
- **Chart: the building stock:** walk-up vs. elevator and building age, and how the elevator-share filter changes the map (charts 2, 4, 5).
- **Chart: rent and condition:** the scatter, with n = 171 and Spearman -0.48 from `make chart`, and Belmont vs. Financial District-Battery Park City as the ends.
- **Findings:** two or three sentences, each with its number and the query or chart it came from.
- **Limits:** asking rents, not leases. Violations follow complaints. Co-ops, condos and small homes are out of scope. StreetEasy covers no Staten Island neighborhood. Scores describe citations, not safety.
