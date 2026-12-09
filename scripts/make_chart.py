# make_chart.py: draw the README's rent and condition chart from data/nyc.duckdb.
# One dot per 2020 NTA: 12-month median asking rent (mart_neighborhood_profile)
# against weighted HPD violations per 10 units (mart_neighborhood_condition),
# for NTAs with 20+ rental buildings and both numbers, the README's filter.
# Writes docs/img/rent_vs_violations.png and logs n and the Spearman correlation.
#
# Usage, from the repo root after dbt build:
#   python scripts/make_chart.py      (or: make chart)
# Safe to rerun: the PNG is rewritten each time. Reads the database read-only.
# Written by Claude Code from specs/03-readme-chart.md (Dec 8, 2026).

# 1. Imports
import logging
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")  # draw to a file, no window
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# 2. Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "data" / "nyc.duckdb"
OUT_PATH = REPO_ROOT / "docs" / "img" / "rent_vs_violations.png"

# 3. Config
MIN_BUILDINGS = 20  # same cut as the README findings
LABELS = ["Belmont", "Financial District-Battery Park City"]  # the two ends the README names
# One fixed color per borough (matplotlib's colorblind-safe tab10), so reruns match.
BOROUGH_COLORS = {
    "Bronx": "#d62728",
    "Brooklyn": "#1f77b4",
    "Manhattan": "#9467bd",
    "Queens": "#2ca02c",
    "Staten Island": "#ff7f0e",
}
FOOTER = ("Derived from public HPD violation records, StreetEasy median asking rents "
          "and NYC PLUTO. Asking rents, not signed leases.")

QUERY = """
    select
        profile.nta_name,
        profile.borough,
        profile.rent_12m_median,
        condition.violations_per_10_units,
        condition.condition_window_start,
        condition.condition_window_end
    from mart_neighborhood_profile as profile
    join mart_neighborhood_condition as condition using (nta_code)
    where profile.building_count >= ?
      and profile.rent_12m_median is not null
      and condition.violations_per_10_units is not null
"""

# 4. Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# 5. spearman(x, y): rank both columns (ties share their average rank), then
# take the ordinary (Pearson) correlation of the ranks. That's the definition;
# pandas' own method="spearman" needs scipy, which this project doesn't install.
def spearman(x, y):
    return x.rank().corr(y.rank())


# 6. draw(df, rho): the scatter, saved as a PNG
def draw(df, rho):
    fig, ax = plt.subplots(figsize=(12, 8), dpi=100)
    fig.patch.set_facecolor("white")

    for borough, color in BOROUGH_COLORS.items():
        rows = df[df["borough"] == borough]
        if rows.empty:
            continue  # Staten Island has no StreetEasy rents
        ax.scatter(rows["rent_12m_median"], rows["violations_per_10_units"],
                   s=40, color=color, alpha=0.8, edgecolor="white", linewidth=0.5,
                   label=f"{borough} ({len(rows)})")

    # Label the two ends the README names.
    for _, row in df[df["nta_name"].isin(LABELS)].iterrows():
        ax.annotate(row["nta_name"], (row["rent_12m_median"], row["violations_per_10_units"]),
                    xytext=(8, 4), textcoords="offset points", fontsize=11)

    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.set_xlabel("12-month median asking rent", fontsize=12)
    ax.set_ylabel("Weighted HPD violations per 10 units (log scale)", fontsize=12)
    ax.grid(True, which="major", color="#dddddd", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(title="Borough (neighborhoods)", frameon=False, fontsize=10, title_fontsize=10)

    start = df["condition_window_start"].min()
    end = df["condition_window_end"].max()
    fig.suptitle("Neighborhoods with higher rents have fewer HPD violations per 10 units",
                 x=0.06, y=0.975, ha="left", fontsize=16, fontweight="bold")
    ax.set_title(f"Spearman rank correlation {rho:.2f}, n = {len(df)} neighborhoods with "
                 f"{MIN_BUILDINGS}+ rental buildings. Violations inspected {start:%b %-d, %Y} "
                 f"to {end:%b %-d, %Y}.", loc="left", fontsize=11, color="#444444")
    fig.text(0.06, 0.02, FOOTER, fontsize=9, color="#666666")

    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, facecolor="white")
    plt.close(fig)


# 7. main(): query, check, draw
def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(QUERY, [MIN_BUILDINGS]).df()
    con.close()

    rho = spearman(df["rent_12m_median"], df["violations_per_10_units"])
    logging.info(f"n = {len(df)} neighborhoods, Spearman = {rho:.4f} (rounds to {rho:.2f})")

    missing = [name for name in LABELS if name not in set(df["nta_name"])]
    if missing:
        logging.warning(f"Not in the filtered data, so not labeled: {missing}")

    draw(df, rho)
    logging.info(f"Wrote {OUT_PATH.relative_to(REPO_ROOT)} ({OUT_PATH.stat().st_size / 1e3:.0f} KB)")


if __name__ == "__main__":
    main()
