# export_condition.py: write the HPD condition layer for the map page.
# Reads mart_neighborhood_condition from data/nyc.duckdb and writes
# docs/data/neighborhood_condition.json, one object per NTA keyed by nta_code,
# so the page can join it to nta.geojson the same way as neighborhood_profile.json.
# Run after `dbt build`. Written by Claude for Follow-up 1 (Dec 2026).

# 1. Imports
import json
import logging
from datetime import date
from pathlib import Path

import duckdb

# 2. Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
OUT_PATH = REPO_ROOT / "docs" / "data" / "neighborhood_condition.json"

# 3. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 4. main(): one query, one file
def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    cur = con.execute("select * from mart_neighborhood_condition order by nta_code")
    columns = [d[0] for d in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    con.close()

    # Dates become ISO text; everything else is already a number, text or null.
    out = {
        row["nta_code"]: {k: (v.isoformat() if isinstance(v, date) else v) for k, v in row.items()}
        for row in rows
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    # default=float turns any DECIMAL value into a plain number.
    OUT_PATH.write_text(json.dumps(out, separators=(",", ":"), default=float))
    logging.info("Wrote %s NTAs to %s (%.0f KB)", len(out), OUT_PATH, OUT_PATH.stat().st_size / 1024)


if __name__ == "__main__":
    main()
