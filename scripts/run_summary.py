# run_summary.py: write a Markdown summary of a pipeline run, for the monthly
# GitHub Actions refresh. It covers row counts per raw table, the latest rent
# month, the HPD window, dbt's pass/warn/error counts, and the rows behind any
# test that warned.
# Reads data/nyc.duckdb read-only and nyc_building_report_card/target/run_results.json.
# Writes to $GITHUB_STEP_SUMMARY when set (on a runner), else to the terminal.
#
# Usage, from the repo root after dbt build:
#   python scripts/run_summary.py
# Safe to rerun, and safe after a failed run: missing pieces are reported as missing.
# Written by Claude Code from specs/06-monthly-refresh.md (Dec 8, 2026).

# 1. Imports
import json
import logging
import os
import sys
from collections import Counter
from pathlib import Path

import duckdb

# 2. Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
RUN_RESULTS = REPO_ROOT / "nyc_building_report_card" / "target" / "run_results.json"

# 3. Config
RAW_TABLES = ["raw_pluto", "raw_streeteasy", "raw_nta", "raw_hpd_violations"]
MAX_WARN_ROWS = 20  # rows shown per warning test

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. table(headers, rows): a small Markdown table
def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join("" if v is None else str(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


# 6. data_section(con): raw row counts, latest rent month, HPD window
def data_section(con):
    out = ["## Data"]
    rows = []
    for name in RAW_TABLES:
        try:
            rows.append((name, f"{con.execute(f'select count(*) from {name}').fetchone()[0]:,}"))
        except duckdb.Error:
            rows.append((name, "missing"))
    out.append(table(["Raw table", "Rows"], rows))
    try:
        month = con.execute("select max(rent_latest_month) from mart_neighborhood_profile").fetchone()[0]
        start, end = con.execute(
            "select min(condition_window_start), max(condition_window_end) from mart_neighborhood_condition"
        ).fetchone()
        out.append(f"Latest StreetEasy rent month: **{month:%b %Y}**. "
                   f"HPD window: inspections **{start} to {end}**.")
    except (duckdb.Error, TypeError):
        out.append("Marts missing, so no rent month or HPD window (did dbt build run?).")
    return out


# 7. dbt_section(con): status counts, and the rows behind each warning
def dbt_section(con):
    out = ["## dbt build"]
    if not RUN_RESULTS.exists():
        return out + ["No run_results.json, so dbt didn't finish a run."]
    results = json.loads(RUN_RESULTS.read_text())["results"]
    counts = Counter(r["status"] for r in results)
    out.append(table(["Status", "Count"], sorted(counts.items())))

    for r in results:
        if r["status"] != "warn":
            continue
        name = r["unique_id"].split(".")[-1]
        out.append(f"### Warning: `{name}` ({r.get('failures')} rows)")
        try:
            cur = con.execute(r["compiled_code"])
            headers = [d[0] for d in cur.description]
            out.append(table(headers, cur.fetchmany(MAX_WARN_ROWS)))
        except (duckdb.Error, KeyError, TypeError) as e:
            out.append(f"Couldn't list the rows: {e}")
    return out


# 8. main(): build the Markdown and write it out
def main():
    parts = ["# Monthly refresh summary"]
    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
        parts += data_section(con) + dbt_section(con)
        con.close()
    else:
        parts.append(f"No database at {DB_PATH.relative_to(REPO_ROOT)}, so load.py didn't run.")
    text = "\n\n".join(parts) + "\n"

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a") as f:
            f.write(text)
        logging.info(f"Wrote the run summary to $GITHUB_STEP_SUMMARY ({len(text)} characters)")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
