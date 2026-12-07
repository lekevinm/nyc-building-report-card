# export.py: write the map page's two data files from data/nyc.duckdb.
#   docs/data/nta.geojson                one simplified polygon per NTA (all 262)
#   docs/data/neighborhood_profile.json  mart_neighborhood_profile, keyed by nta_code
# Run after dbt build. Safe to rerun: both files are rewritten each time.

# 1. Imports
import json
import logging
from pathlib import Path

import duckdb

# 2. Paths: same pattern as download.py and load.py
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
OUT_DIR = REPO_ROOT / "docs" / "data"   # GitHub Pages serves docs/

# 3. Config
EXPECTED_NTAS = 262      # 2020 NTAs (SPEC section 3); the script stops if a file doesn't have all of them
DECIMALS = 5             # coordinate decimals; 5 is about 1 meter in NYC
SIMPLIFY_TOLERANCE = 0.0001  # in degrees (about 10 m): drops points closer than this to the shape's line

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. round_coords(value): round every number in a nested coordinate list
# GeoJSON coordinates are lists inside lists ([[[lng, lat], ...]] for a polygon,
# one level deeper for a multipolygon). The function calls itself on each inner
# list until it reaches a number, so it works at any depth.
def round_coords(value):
    if isinstance(value, list):
        return [round_coords(v) for v in value]
    return round(value, DECIMALS)


# 6. write_json(path, data): write compact JSON and log the file size
def write_json(path, data):
    # separators without spaces keep the file small; the page doesn't need it readable
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    kb = path.stat().st_size / 1024
    logging.info(f"Wrote {path.relative_to(REPO_ROOT)}: {kb:,.0f} KB")


# 7. export_geojson(con): NTA polygons -> docs/data/nta.geojson
def export_geojson(con):
    # ST_SimplifyPreserveTopology removes points but never lets a shape cross itself.
    # ST_AsGeoJSON returns the geometry part of a feature as a JSON string.
    rows = con.execute(
        """
        select
            nta_code,
            ST_AsGeoJSON(ST_SimplifyPreserveTopology(geom, ?)) as geometry
        from stg_nta__boundaries
        order by nta_code
        """,
        [SIMPLIFY_TOLERANCE],
    ).fetchall()

    features = []
    for nta_code, geometry in rows:
        shape = json.loads(geometry)  # JSON string -> Python dict
        shape["coordinates"] = round_coords(shape["coordinates"])
        features.append({
            "type": "Feature",
            "properties": {"nta_code": nta_code},  # the page looks up everything else in the profile
            "geometry": shape,
        })

    check_count("nta.geojson", len(features))
    write_json(OUT_DIR / "nta.geojson", {"type": "FeatureCollection", "features": features})
    return {f["properties"]["nta_code"] for f in features}


# 8. export_profile(con): mart_neighborhood_profile -> docs/data/neighborhood_profile.json
def export_profile(con):
    result = con.execute(
        """
        select
            nta_code,
            nta_name,
            borough,
            nta_type,
            streeteasy_areas,
            strftime(rent_latest_month, '%Y-%m') as rent_latest_month,
            rent_latest,
            rent_12m_median,
            building_count,
            elevator_share,
            median_yearbuilt,
            median_unitsres
        from mart_neighborhood_profile
        order by nta_code
        """
    )
    columns = [c[0] for c in result.description]  # column names from the query
    rows = [dict(zip(columns, row)) for row in result.fetchall()]  # one dict per NTA

    # rent_latest_month is the same for every NTA, so it goes once at the top.
    months = {r.pop("rent_latest_month") for r in rows}
    if len(months) != 1:
        raise ValueError(f"Expected one rent_latest_month, got {months}")

    # Keyed by nta_code: the page finds a neighborhood with profile[code]
    # instead of searching a list. None becomes null in JSON.
    neighborhoods = {r.pop("nta_code"): r for r in rows}

    check_count("neighborhood_profile.json", len(neighborhoods))
    write_json(OUT_DIR / "neighborhood_profile.json", {
        "rent_latest_month": months.pop(),
        "neighborhoods": neighborhoods,
    })
    return set(neighborhoods)


# 9. check_count(name, n): stop if a file doesn't have every NTA
def check_count(name, n):
    if n != EXPECTED_NTAS:
        raise ValueError(f"{name}: expected {EXPECTED_NTAS} NTAs, got {n}")
    logging.info(f"{name}: {n} NTAs")


# 10. main(): open the database read-only, export both files, check the keys match
def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)  # creates docs/data the first time
    # read_only: the export never changes the database. It still fails if another
    # process (a notebook kernel, a running dbt) holds the write lock.
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        con.execute("LOAD spatial")  # installed by load.py
        shape_codes = export_geojson(con)
        profile_codes = export_profile(con)
    finally:
        con.close()

    # Every polygon needs a profile and every profile a polygon, or the map has gaps.
    if shape_codes != profile_codes:
        raise ValueError(
            f"NTA codes differ: only in geojson {sorted(shape_codes - profile_codes)}, "
            f"only in profile {sorted(profile_codes - shape_codes)}"
        )
    logging.info("Both files have the same NTA codes")


# 11. Run main() when the file is executed directly
if __name__ == "__main__":
    main()
