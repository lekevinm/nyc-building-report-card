# 07: building view / shortlist mode

SPEC: Follow-up 4 ("Per-building data on the page: either an address lookup or a pasted shortlist that shows violation history, elevator status and building age"). Two PRs, so each fits in one session.

## Decide before starting

Address lookup or pasted shortlist. Claude Code's default: a shortlist page that takes pasted addresses or BBLs, one per line, and shows a card per building. Addresses turn into BBLs in the browser through NYC Planning Labs GeoSearch (geosearch.planninglabs.nyc, free, no key). Kevin confirms or changes this in the spec.

**Decided by Kevin (Dec 8, 2026): pasted shortlist, the default above.**

## 07a: building card data (branch `07a-building-card`)

1. Add `address` (and `zipcode`) to `stg_pluto__lots` and `dim_building`. Public PLUTO fields; still no owner name.
2. `mart_building_card`: one row per rental building: bbl, address, nta_code, nta_name, has_elevator, bldgclass, unitsres, numfloors, yearbuilt, violation counts by class, open count, violation score, last inspection date, and violations per month for the window (as a list or a separate long table, Claude Code's call, explained in the PR).
3. `scripts/export_buildings.py` writes shards under `docs/data/buildings/`, one file per borough + first two digits of block, keyed by BBL. **Changed by Kevin (Dec 8, 2026): first three digits of the block.** Two digits gave 42 shards of up to 1.9 MB; three give 363 of at most about 260 KB. Report the number of files, the largest file and the total size. Total over 30 MB: stop and ask.
4. Tests: key tests, a relationship to `dim_building`, and counts that reconcile with `int_buildings__violations`.
5. Full `dbt build` passes.

## 07b: shortlist page (branch `07b-shortlist-page`, after 07a merges)

1. `docs/shortlist.html`, linked from the map page. A textarea, a Look up button, and a card per building: address, neighborhood, elevator or walk-up, year built, units, score with a plain-words note, counts by class, open count, and a small monthly bar of violations.
2. Unknown or out-of-scope addresses get a clear line ("Not a rental building in this project's scope" or "Address not found"), never a blank.
3. Wording follows CLAUDE.md: derived from public HPD records, "most cited" not "worst". A link to the method in the README.
4. The list survives a reload (URL hash or localStorage), so Kevin can share a shortlist link.
5. Checked in a browser with five real addresses Kevin picks; results in the PR.

## Out of scope

- Owner names, complaints text, or any listing data.
- A backend. Everything stays static on GitHub Pages.

## Teaches (for the recap)

Grain choices for a building-level mart. Static-site data sharding. Geocoding and BBLs. Calling a public API from the browser.
