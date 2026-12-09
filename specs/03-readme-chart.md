# 03: one chart in the README findings

SPEC: Phase 1, Storytelling ("two or three findings and one chart, from the notebook or the mart"). The findings were written Dec 7; the chart wasn't.

Branch: `03-readme-chart`. Needs spec 01 merged (it adds a `chart` target).

## Goal

One chart that shows the README's rent and condition finding at a glance, made by a script from the marts so it updates with the data.

## The chart

A scatter, one dot per NTA: 12-month median rent (`mart_neighborhood_profile.rent_12m_median`) on x, weighted violations per 10 units (`mart_neighborhood_condition.violations_per_10_units`) on y. Only NTAs with 20 or more rental buildings and both numbers, the same filter as the README findings. Dots colored by borough with a legend. A log scale on y, since the range runs from about 1 to about 90; say so in the axis label. Label Belmont and Financial District-Battery Park City, the two ends the README names. Title states the finding in plain words, with the Spearman correlation and n in the subtitle. Footer line: "Derived from public HPD violation records, StreetEasy median asking rents and NYC PLUTO. Asking rents, not signed leases."

## Acceptance criteria

1. `scripts/make_chart.py` reads `data/nyc.duckdb` read-only, prints n and the Spearman correlation it computed, and writes `docs/img/rent_vs_violations.png` (about 1200 x 800 px, readable on GitHub's light and dark themes; a white background is fine).
2. matplotlib is added to `requirements.txt`. That is the one new package this spec allows.
3. A `chart` target in the Makefile.
4. The README Findings section shows the image under the "Rent and condition" bullet, with alt text that states the finding.
5. If the script's n or Spearman differ from the README's (171 neighborhoods, -0.49), stop and tell Kevin the difference before changing README text.
6. No other README text changes.

## Out of scope

- A chart on the map page.
- Interactive charts.

## Teaches (for the recap)

Picking a chart for a relationship between two measures. Spearman (rank) vs Pearson correlation and why rank suits skewed data like these. Log scales. Why a chart made by a script beats a screenshot.
