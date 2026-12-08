# download_hpd.py: pull HPD Housing Maintenance Code Violations (NYC Open Data
# dataset wvxf-dwi5) for the condition layer, into data/raw/hpd_violations.csv.
# Same rules as download.py: skips if the file exists unless --force, writes to
# a .part file and renames it only when the whole pull finished.
#
# Unlike the other three sources, this one isn't a single file to download.
# The full dataset is millions of rows back to the 1990s, so the script asks
# the Open Data API (Socrata) for just the window: one calendar month at a
# time, 50,000 rows per request, paging by violation ID ("keyset" paging).
# $offset paging timed out on the real API (Dec 7): each deeper page made
# Socrata scan and skip every row before it. Keyset pages take ~12 s each.
#
# Each finished month is kept in data/raw/hpd_months/, so a rerun after a
# failure picks up where it stopped. The current month is always re-pulled.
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
MONTHS_DIR = RAW_DIR / "hpd_months"  # one finished CSV per month, for resuming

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


def next_month(d):
    return dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


# 6. get_with_retry(session, params): one API request, retried when Open Data
# is busy (HTTP 429/5xx) or doesn't answer in time.
def get_with_retry(session, params):
    for attempt, wait in enumerate(RETRY_WAITS + [None], start=1):
        try:
            resp = session.get(DATASET_URL, params=params, timeout=300)
        except (requests.Timeout, requests.ConnectionError, requests.exceptions.ChunkedEncodingError) as e:
            if wait is None:
                raise
            logging.warning(f"{type(e).__name__} (try {attempt}); waiting {wait}s")
        else:
            if resp.status_code == 200:
                return resp
            if resp.status_code not in RETRY_STATUS or wait is None:
                resp.raise_for_status()
            logging.warning(f"HTTP {resp.status_code} (try {attempt}); waiting {wait}s")
        time.sleep(wait)
    raise RuntimeError("unreachable")


# 7. fetch_month(session, month_start): every row inspected in one calendar
# month, paged by violation ID: each request asks for the next 50,000 rows
# with an ID above the last one seen.
def fetch_month(session, month_start):
    month_end = min(next_month(month_start), dt.date.today() + dt.timedelta(days=1))
    rows, last_id = [], 0
    while True:
        params = {
            "$select": ",".join(COLUMNS),
            "$where": (
                f"inspectiondate >= '{month_start.isoformat()}T00:00:00'"
                f" and inspectiondate < '{month_end.isoformat()}T00:00:00'"
                f" and violationid > {last_id}"
            ),
            "$order": "violationid",
            "$limit": PAGE_SIZE,
        }
        page = list(csv.DictReader(io.StringIO(get_with_retry(session, params).text)))
        rows.extend(page)
        if len(page) < PAGE_SIZE:  # a short page is the last page
            return rows
        last_id = int(page[-1]["violationid"])


# 8. main(): pull each month (or reuse a finished one), then write one CSV
def main():
    parser = argparse.ArgumentParser(description="Download HPD violations into data/raw.")
    parser.add_argument("--months", type=int, default=25, help="months back from today (default 25)")
    parser.add_argument("--force", action="store_true", help="re-download even if the file exists")
    args = parser.parse_args()

    if OUT_PATH.exists() and not args.force:
        logging.info(f"File {OUT_PATH} already exists. Skipping download.")
        return

    today = dt.date.today()
    month = window_start(today, args.months)
    logging.info(f"HPD violations inspected {month.isoformat()} through {today.isoformat()}")

    session = requests.Session()
    token = os.environ.get("NYC_OPEN_DATA_APP_TOKEN")
    if token:
        session.headers["X-App-Token"] = token

    MONTHS_DIR.mkdir(parents=True, exist_ok=True)
    month_files = []
    while month <= today:
        path = MONTHS_DIR / f"{month:%Y-%m}.csv"
        is_current = next_month(month) > today  # still filling in; always re-pull
        if path.exists() and not args.force and not is_current:
            logging.info(f"{month:%Y-%m}: already downloaded")
        else:
            rows = fetch_month(session, month)
            part = path.with_suffix(".csv.part")
            with open(part, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
            part.replace(path)
            logging.info(f"{month:%Y-%m}: {len(rows):,} rows")
        month_files.append(path)
        month = next_month(month)

    # Stitch the months into one file, header once. Write to .part and
    # rename only at the end, same as download.py.
    temp_path = OUT_PATH.with_suffix(".csv.part")
    total = 0
    with open(temp_path, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=COLUMNS)
        writer.writeheader()
        for path in month_files:
            with open(path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    writer.writerow(row)
                    total += 1

    temp_path.replace(OUT_PATH)
    logging.info(f"HPD violations: {total:,} data rows in {OUT_PATH.name} ({OUT_PATH.stat().st_size / 1e6:.0f} MB)")


# 9. Run main() when the file is executed directly
if __name__ == "__main__":
    main()
