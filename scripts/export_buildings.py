# export_buildings.py: write the building card data for the shortlist page.
# Reads mart_building_card from data/nyc.duckdb and writes small JSON shards to
# docs/data/buildings/, so the page fetches only the shards its BBLs need:
#   docs/data/buildings/index.json   column order, window months, counts
#   docs/data/buildings/1-000.json   borough 1, blocks 00000-00099, keyed by BBL
# A shard's name is the borough digit and the first three digits of the 5-digit
# block (BBL = 1 borough digit + 5 block digits + 4 lot digits). Three digits,
# not the spec's original two, keeps every shard under about 260 KB (Kevin,
# Dec 8, 2026); with two, most blocks share "00" to "09" and shards reach 1.9 MB.
# Each shard is
#   {"buildings": {"1000050010": [value, value, ...], ...}}
# with the values in index.json's column order, so names aren't repeated.
# Run after dbt build (or: make export). Safe to rerun: the folder is rebuilt.
# Written by Claude Code from specs/07-building-shortlist.md, part 07a (Dec 8, 2026).

# 1. Imports
import json
import logging
import shutil
from datetime import date
from pathlib import Path

import duckdb

# 2. Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
OUT_DIR = REPO_ROOT / "docs" / "data" / "buildings"

# 3. Config
MAX_TOTAL_MB = 30  # the spec's budget; over it, stop and ask Kevin
BLOCK_DIGITS = 3   # leading block digits in a shard name (see the header)
# Card fields, in the order each building's list holds them. nta_name isn't
# here: the page reads it from neighborhood_profile.json by nta_code.
COLUMNS = [
    "address", "zipcode", "nta_code", "has_elevator", "bldgclass", "unitsres",
    "numfloors", "yearbuilt", "violation_count", "class_a_count", "class_b_count",
    "class_c_count", "open_count", "violation_score", "last_inspection_date",
    "monthly_violation_counts",
]

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. shard_name(bbl): borough digit + first BLOCK_DIGITS block digits,
# e.g. 1000050010 -> "1-000"
def shard_name(bbl):
    text = f"{bbl:010d}"
    return f"{text[0]}-{text[1:1 + BLOCK_DIGITS]}"


# 6. compact(value): JSON-friendly and short. Dates to ISO text, whole floats to
# ints, booleans to 1/0, and an all-zero monthly list to null.
def compact(name, value):
    if value is None:
        return None
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, float) and value.is_integer() and name != "violation_score":
        return int(value)
    if name == "monthly_violation_counts":
        return value if any(value) else None
    return value


# 7. main(): one query, then one file per shard
def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    rows = con.execute(f"select bbl, {', '.join(COLUMNS)} from mart_building_card order by bbl").fetchall()
    start_month = con.execute("select min(window_start_month) from mart_building_card").fetchone()[0]
    window_end = con.execute("select max(window_end_date) from fct_violations").fetchone()[0]
    con.close()

    shards = {}
    for bbl, *values in rows:
        record = [compact(name, value) for name, value in zip(COLUMNS, values)]
        shards.setdefault(shard_name(bbl), {})[str(bbl)] = record

    # Rebuild the folder so a shard that no longer has buildings disappears.
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    for name, buildings in shards.items():
        (OUT_DIR / f"{name}.json").write_text(json.dumps({"buildings": buildings}, separators=(",", ":")))

    n_months = len(rows[0][-1]) if rows else 0
    months = [f"{start_month.year + (start_month.month - 1 + i) // 12}-{(start_month.month - 1 + i) % 12 + 1:02d}"
              for i in range(n_months)]
    index = {"columns": COLUMNS, "months": months, "window_end": window_end.isoformat(),
             "buildings": len(rows), "shards": sorted(shards)}
    (OUT_DIR / "index.json").write_text(json.dumps(index, separators=(",", ":")))

    sizes = sorted((p.stat().st_size, p.name) for p in OUT_DIR.glob("*.json"))
    total_mb = sum(s for s, _ in sizes) / 1e6
    logging.info(f"{len(rows):,} buildings in {len(shards)} shards (+ index.json) in {OUT_DIR.relative_to(REPO_ROOT)}")
    logging.info(f"Largest: {sizes[-1][1]} ({sizes[-1][0] / 1e3:.0f} KB). Total: {total_mb:.1f} MB")
    if total_mb > MAX_TOTAL_MB:
        logging.warning(f"Over the {MAX_TOTAL_MB} MB budget in specs/07-building-shortlist.md: stop and ask Kevin")


if __name__ == "__main__":
    main()
