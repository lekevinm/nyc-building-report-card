# 01-makefile progress

Spec: `specs/01-makefile.md`. Branch: `01-makefile`, from `main` at 8dd1974.

## Steps

- [x] 1. Write this progress file and commit it.
- [x] 2. Add `Makefile` at the repo root: `download`, `load`, `build`, `export`, `serve`, `all`, `clean`, `help`. Check: `make help` lists every target, and `make -n all` prints the expected commands in order.
- [x] 3. Update the README's "How to run": `make all` first, step-by-step commands kept under it. Check: read the section back.
- [ ] 4. Run `make build export` on the existing `data/nyc.duckdb`. Check: dbt build passes, and `git status docs/data/` shows whether any file changed.
- [ ] 5. Write up the clean-clone check (commands only, not run) for the PR, with the Dec 7 HPD download time.
- [ ] 6. Push and open the PR.

## Open questions and defaults used

- **Where dbt runs from.** The `build` and `clean` recipes `cd` into `nyc_building_report_card/`, so the default dbt path has to be absolute. Default: `DBT ?= $(CURDIR)/.venv/bin/dbt`. `PYTHON ?= .venv/bin/python` stays relative, since the Python scripts run from the repo root. The GitHub Actions workflow in spec 06 can pass `PYTHON=python DBT=dbt`.
- **`all` ordering.** Default: `all: download load build export` as prerequisites. Make runs them left to right unless someone passes `-j`. That's fine for a one-person project, so no extra ordering rules.
- **`make help`.** Default: a `grep`/`awk` one-liner over `##` comments, the common pattern. `help` is the default goal, so a bare `make` prints the list and doesn't start a download.
- **Dec 7 HPD download time.** `download_hpd.py` logs to the terminal only, and no log file was kept. Default: estimate it from the timestamps of the files in `data/raw/hpd_months/`. The first month finished at 11:44:21 and the combined CSV at 12:21:51, so the run took about 40 minutes (37.5 minutes after the first month, plus that month's own pull).

## Commands

```bash
make help
make -n all
make build export
git status --short docs/data/
```
