# export_value.py: write the value view for the map page.
# Reads mart_neighborhood_value from data/nyc.duckdb and writes
# docs/data/neighborhood_value.json, grouped by building type, then keyed by
# nta_code, so the page can join it to nta.geojson like the other files:
#   {"all": {"BX0101": {...}, ...}, "elevator": {...}, "walkup": {...}}
# Run after dbt build (or: make export). Safe to rerun: the file is rewritten.
# Written by Claude Code from specs/05-value-view.md (Dec 8, 2026).

# 1. Imports
import json
import logging
from pathlib import Path

import duckdb

# 2. Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
OUT_PATH = REPO_ROOT / "docs" / "data" / "neighborhood_value.json"

# 3. Config
BUILDING_TYPES = ["all", "elevator", "walkup"]
MAX_KB = 300  # the spec's size budget for this file
# Columns the page uses. nta_code becomes the key; the rest go in the object.
COLUMNS = [
    "building_count", "unit_count", "violations_per_10_units", "median_building_score",
    "is_ranked", "rent_percentile", "condition_percentile", "value_index",
]

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. main(): one query, one file
def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    cur = con.execute(f"""
        select nta_code, building_type, {", ".join(COLUMNS)}
        from mart_neighborhood_value
        order by building_type, nta_code
    """)
    rows = cur.fetchall()
    con.close()

    out = {building_type: {} for building_type in BUILDING_TYPES}
    for nta_code, building_type, *values in rows:
        record = dict(zip(COLUMNS, values))
        # Rates to 2 decimals, percentiles to 3; the mart already rounds, this
        # just keeps float noise out of the file.
        for key in ("violations_per_10_units", "median_building_score"):
            if record[key] is not None:
                record[key] = round(float(record[key]), 2)
        for key in ("rent_percentile", "condition_percentile"):
            if record[key] is not None:
                record[key] = round(float(record[key]), 3)
        out[building_type][nta_code] = record

    for building_type, ntas in out.items():
        ranked = sum(1 for r in ntas.values() if r["is_ranked"])
        logging.info(f"{building_type}: {len(ntas)} NTAs, {ranked} ranked")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out, separators=(",", ":")))
    size_kb = OUT_PATH.stat().st_size / 1024
    logging.info(f"Wrote {OUT_PATH.relative_to(REPO_ROOT)} ({size_kb:.0f} KB)")
    if size_kb > MAX_KB:
        logging.warning(f"Over the {MAX_KB} KB budget in specs/05-value-view.md")


if __name__ == "__main__":
    main()
