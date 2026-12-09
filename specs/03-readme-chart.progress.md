# 03-readme-chart progress

Spec: `specs/03-readme-chart.md`. Branch: `03-readme-chart`, from `main` at e66321a (spec 01 merged).

## Steps

- [x] 1. Write this progress file and commit it.
- [x] 2. `pip install matplotlib` into `.venv` and add `matplotlib` to `requirements.txt`. Check: `.venv/bin/python -c "import matplotlib"`.
- [x] 3. `scripts/make_chart.py`: reads `data/nyc.duckdb` read-only, prints n and Spearman, writes `docs/img/rent_vs_violations.png`. Check: run it and compare n and Spearman with the README (171, -0.49).
- [x] 4. Add a `chart` target to the Makefile. Check: `make help` lists it and `make chart` writes the PNG.
- [x] 5. README Findings: add the image under the "Rent and condition" bullet, with alt text.
- [x] 6. Open the PNG and describe it to Kevin. Run the full `dbt build`, push, and open the PR.

## Open questions and defaults used

- **Spearman: -0.48 computed vs -0.49 in the README.** n = 171 matches. Computed on the same data (HPD window ending 2026-12-05, the same as the README) with average ranks for ties, the standard method, the value is -0.4848. That rounds to -0.48. The README's -0.49 looks like double rounding (-0.4848 to -0.485 to -0.49). DuckDB's `rank()` (ties get the lowest rank) gives -0.4859, which also rounds to -0.49. Default: the chart prints the computed value (-0.48), and the README is left alone until Kevin decides. **Kevin decided (Dec 8): use -0.48. The README bullet now says -0.48.**
- **No scipy.** pandas' `corr(method="spearman")` needs scipy, which isn't installed and isn't allowed by the spec. Default: rank both columns with pandas `rank()` (average ties) and take the Pearson correlation of the ranks. That's the definition of Spearman.
- **Filter.** `mart_neighborhood_profile.building_count >= 20`, `rent_12m_median` not null and `violations_per_10_units` not null. This gives 171 NTAs, all residential (`nta_type` 0): Queens 57, Brooklyn 53, Manhattan 31, Bronx 30, and no Staten Island NTA has StreetEasy rent.
- **Colors.** Default: one fixed color per borough from matplotlib's colorblind-safe `tab10` set, the same in every run.

## Commands

```bash
.venv/bin/pip install matplotlib
.venv/bin/python scripts/make_chart.py
make help
make chart
cd nyc_building_report_card && ../.venv/bin/dbt build
```

## Results

- Step 3: `scripts/make_chart.py` logs `n = 171 neighborhoods, Spearman = -0.4848 (rounds to -0.48)` and writes `docs/img/rent_vs_violations.png`, 1200 x 800 px, 80 KB, white background. n matches the README. Spearman is -0.48 against the README's -0.49 (see open questions).
- Step 4: `make help` lists `chart`. `make chart` rewrote the PNG byte for byte (git shows no change), so reruns are stable. `chart` isn't part of `all`; spec 06 calls it on its own.
- Step 5: README "Rent and condition" bullet changed from Spearman -0.49 to -0.48 (Kevin's call), and the image added under it with alt text. No other README text changed. -0.49 appeared nowhere else in the README or the page.
- Step 6: PNG opened and described to Kevin. Full `dbt build`: PASS=83 WARN=0 ERROR=0.
