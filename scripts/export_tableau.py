# export_tableau.py: write the CSVs the Tableau Public dashboard reads.
# Reads the marts in data/nyc.duckdb and writes to data/tableau/ (gitignored;
# rerun this to rebuild them):
#   neighborhood_profile.csv  mart_neighborhood_profile + mart_neighborhood_condition, one row per NTA
#   buildings.csv             dim_building + the building's HPD numbers, one row per rental building
#   rent_monthly.csv          mart_rent_monthly, one row per StreetEasy area per month
#   nta_to_streeteasy.csv     which StreetEasy area(s) each NTA maps to, for the rent-line dashboard action
#   nta.geojson               copied from docs/data/ (export.py writes it)
#   neighborhood_value.csv    mart_neighborhood_value, only once specs/05 is merged
# Usage, from the repo root after dbt build and export.py:
#   python scripts/export_tableau.py      (or: make tableau)
# Safe to rerun: every file is rewritten. See TABLEAU.md for the charts.
# Written by Claude Code from specs/08-tableau-prep.md (Dec 8, 2026).

# 1. Imports
import logging
import shutil
from pathlib import Path

import duckdb

# 2. Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
OUT_DIR = REPO_ROOT / "data" / "tableau"
GEOJSON = REPO_ROOT / "docs" / "data" / "nta.geojson"
VALUE_MODEL = REPO_ROOT / "nyc_building_report_card" / "models" / "marts" / "mart_neighborhood_value.sql"

# 3. Config: file name -> query. Each is written with COPY ... TO (CSV, header).
QUERIES = {
    "neighborhood_profile.csv": """
        select
            profile.*,
            condition.* exclude (nta_code)
        from mart_neighborhood_profile as profile
        left join mart_neighborhood_condition as condition using (nta_code)
        order by profile.nta_code
    """,
    "buildings.csv": """
        select
            building.*,
            scores.violation_count,
            scores.class_a_count,
            scores.class_b_count,
            scores.class_c_count,
            scores.open_count,
            scores.violation_points,
            scores.violation_score
        from dim_building as building
        left join int_buildings__violations as scores using (bbl)
        order by building.bbl
    """,
    "rent_monthly.csv": """
        select * from mart_rent_monthly
        order by area_name, month
    """,
    "nta_to_streeteasy.csv": """
        select nta_code, nta_name, streeteasy_area
        from nta_to_streeteasy
        where streeteasy_area is not null
        order by nta_code, streeteasy_area
    """,
}
# Spec 05's mart, once its model is in this checkout (a branch build can leave
# the table in the database, so the model file is the test, not the table).
if VALUE_MODEL.exists():
    QUERIES["neighborhood_value.csv"] = """
        select * from mart_neighborhood_value
        order by nta_code, building_type
    """

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. main(): one COPY per file, then the GeoJSON
def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)

    for name, query in QUERIES.items():
        path = OUT_DIR / name
        con.execute(f"copy ({query}) to '{path}' (header, delimiter ',')")
        rows = con.execute(f"select count(*) from ({query})").fetchone()[0]
        logging.info(f"{name}: {rows:,} rows, {path.stat().st_size / 1e6:.1f} MB")
    con.close()

    shutil.copyfile(GEOJSON, OUT_DIR / "nta.geojson")
    logging.info(f"nta.geojson: copied from docs/data/, {GEOJSON.stat().st_size / 1e6:.1f} MB")
    if not VALUE_MODEL.exists():
        logging.info("neighborhood_value.csv: skipped until specs/05 (mart_neighborhood_value) is merged")


if __name__ == "__main__":
    main()
