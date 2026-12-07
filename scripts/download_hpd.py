# download_hpd.py: pull HPD Housing Maintenance Code Violations (NYC Open Data
# dataset wvxf-dwi5) for the condition layer, into data/raw/hpd_violations.csv.
# Same rules as download.py: skips if the file exists unless --force, writes to
# a .part file and renames it only when the whole pull finished.
#
# Unlike the other three sources, this one isn't a single file to download.
# The full dataset is millions of rows back to the 1990s, so the script asks
# the Open Data API (Socrata) for just the window, 50,000 rows per request.
#
# Usage, from the repo root with .venv active:
#   python scripts/download_hpd.py              # 25 months back from today
#   python scripts/download_hpd.py --months 30
#   python scripts/download_hpd.py --force      # re-download
#
# Optional: a free Socrata app token raises the rate limit. Put it in the
# environment as NYC_OPEN_DATA_APP_TOKEN; the script works without one.
# Written by Claude (Dec 7, 2026) for SPEC Follow-up 1.

# 1. Imports
import argparse
import csv
import datetime as dt
import io
import logging
import os
import time
from pathlib import Path

import requests

# 2. Paths: same pattern as download.py
REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"
OUT_PATH = RAW_DIR / "hpd_violations.csv"

# 3. Config
DATASET_URL = "https://data.cityofnewyork.us/resource/wvxf-dwi5.csv"
PAGE_SIZE = 50_000

# Listed on purpose, so the raw table always has the same shape. Left out:
# street address, apartment and story (with the BBL they point at a tenant's
# home, and no model needs them), and the long violation text.
COLUMNS = [
    "violationid",
    "boroid",
    "block",
    "lot",
    "bbl",
    "bin",
    "class",
    "inspectiondate",
    "novissueddate",
    "ordernumber",
    "currentstatus",
    "currentstatusdate",
    "violationstatus",
    "rentimpairing",
]

# Retry on the errors Open Data returns when it's busy, waiting longer each time.
RETRY_STATUS = {429, 500, 502, 503, 504}
RETRY_WAITS = [10, 30, 60, 120, 240]  # seconds

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. window_start(today, months): first day of the month `months` back.
# 25 by default: the 24-month window the models use, plus a month of margin,
# because the models count back from the newest inspection in the data,
# which can trail today by a few weeks.
def window_start(today, months):
    year, month = today.year, today.month - months
    while month <= 0:
        month += 12
        year -= 1
    return dt.date(year, month, 1)


# 6. fetch_page(session, where, offset): one page of rows as dicts
def fetch_page(session, where, offset):
    params = {
        "$select": ",".join(COLUMNS),
        "$where": where,
        # Paging with $offset is only safe with a fixed order. :id is
        # Socrata's internal row id, the cheapest order for it to serve.
        "$order": ":id",
        "$limit": PAGE_SIZE,
        "$offset": offset,
    }
    for attempt, wait in enumerate(RETRY_WAITS + [None], start=1):
        resp = session.get(DATASET_URL, params=params, timeout=300)
        if resp.status_code == 200:
            return list(csv.DictReader(io.StringIO(resp.text)))
        if resp.status_code not in RETRY_STATUS or wait is None:
            resp.raise_for_status()
        logging.warning(f"HTTP {resp.status_code} at offset {offset:,} (try {attempt}); waiting {wait}s")
        time.sleep(wait)
    raise RuntimeError("unreachable")


# 7. main(): page through the window and write one CSV
def main():
    parser = argparse.ArgumentParser(description="Download HPD violations into data/raw.")
    parser.add_argument("--months", type=int, default=25, help="months back from today (default 25)")
    parser.add_argument("--force", action="store_true", help="re-download even if the file exists")
    args = parser.parse_args()

    if OUT_PATH.exists() and not args.force:
        logging.info(f"File {OUT_PATH} already exists. Skipping download.")
        return

    start = window_start(dt.date.today(), args.months).isoformat()
    where = f"inspectiondate >= '{start}T00:00:00'"
    logging.info(f"HPD violations where {where}")

    session = requests.Session()
    token = os.environ.get("NYC_OPEN_DATA_APP_TOKEN")
    if token:
        session.headers["X-App-Token"] = token

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = OUT_PATH.with_suffix(".csv.part")
    total = 0
    with open(temp_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        offset = 0
        while True:
            rows = fetch_page(session, where, offset)
            writer.writerows(rows)
            total += len(rows)
            logging.info(f"offset {offset:,}: {len(rows):,} rows (total {total:,})")
            if len(rows) < PAGE_SIZE:  # a short page is the last page
                break
            offset += PAGE_SIZE

    temp_path.replace(OUT_PATH)
    logging.info(f"HPD violations: {total:,} data rows in {OUT_PATH.name} ({OUT_PATH.stat().st_size / 1e6:.0f} MB)")


# 8. Run main() when the file is executed directly
if __name__ == "__main__":
    main()
