# Makefile: one command per stage of the pipeline (SPEC Phase 1, Shipping).
# Run from the repo root. `make all` rebuilds everything from a clean clone:
#   make all      download, load, build, export, in that order
#   make help     list the targets (also what a bare `make` does)
# Each target is a one-line call to a step in the README's "How to run".
# Written by Claude Code from specs/01-makefile.md (Dec 8, 2026).

# 1. Tools. The .venv versions by default, so `source .venv/bin/activate`
# isn't needed. Override for another setup, e.g. on a CI runner:
#   make all PYTHON=python DBT=dbt
# DBT is an absolute path because the dbt targets cd into the dbt project.
PYTHON ?= .venv/bin/python
DBT ?= $(CURDIR)/.venv/bin/dbt
DBT_DIR := nyc_building_report_card

# 2. A bare `make` prints the help instead of starting a long download.
.DEFAULT_GOAL := help

.PHONY: help all download load build export docs chart tableau serve clean

# 3. Pipeline targets, in run order.
all: download load build export ## Run the whole pipeline: download, load, build, export

download: ## Fetch PLUTO, StreetEasy, NTAs and HPD violations into data/raw/ (HPD takes ~40 min)
	$(PYTHON) scripts/download.py
	$(PYTHON) scripts/download_hpd.py

load: ## Load data/raw/ into data/nyc.duckdb as all-text raw tables
	$(PYTHON) scripts/load.py

build: ## dbt deps (if packages.yml exists) and dbt build, in nyc_building_report_card/
	cd $(DBT_DIR) && if [ -f packages.yml ]; then $(DBT) deps; fi && $(DBT) build

export: ## Write the map page's data files to docs/data/
	$(PYTHON) scripts/export.py
	$(PYTHON) scripts/export_condition.py
	$(PYTHON) scripts/export_value.py
	$(PYTHON) scripts/export_buildings.py

# 4. Targets added by later specs: docs (02), chart (03), tableau (08).
docs: ## Build the dbt docs site into docs/dbt/index.html (one static file)
	cd $(DBT_DIR) && $(DBT) docs generate --static
	mkdir -p docs/dbt && cp $(DBT_DIR)/target/static_index.html docs/dbt/index.html
	@ls -lh docs/dbt/index.html | awk '{print "docs/dbt/index.html: " $$5}'

chart: ## Draw docs/img/rent_vs_violations.png for the README from the marts
	$(PYTHON) scripts/make_chart.py

tableau: ## Write the Tableau CSVs to data/tableau/ (gitignored); see TABLEAU.md
	$(PYTHON) scripts/export_tableau.py

# 5. Helpers.
serve: ## Serve docs/ at http://localhost:8000
	$(PYTHON) -m http.server -d docs 8000

clean: ## dbt clean (target/, dbt_packages/). Never touches data/
	cd $(DBT_DIR) && $(DBT) clean

help: ## List the targets
	@grep -E '^[a-z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-10s %s\n", $$1, $$2}'
