.DEFAULT_GOAL := help

VENV    := .venv
ifeq ($(OS),Windows_NT)
PYTHON  ?= python
PY      := $(VENV)/Scripts/python.exe
GIT_BASH ?= $(subst \,/,$(ProgramFiles))/Git/bin/bash.exe
SHELL   := $(GIT_BASH)
.SHELLFLAGS := -c
export PATH := $(subst /bin/bash.exe,/usr/bin,$(GIT_BASH));$(PATH)
ENV_READY := check-venv
else
PYTHON  ?= python3
PY      := $(VENV)/bin/python
ENV_READY := $(VENV)/.installed
endif
LOCK    := requirements.lock
RAW_DIR := data/ausgleichpreis
OUT_DIR := data/processed
DATASET := $(OUT_DIR)/balance_prices.parquet

RAW_STAMP := $(OUT_DIR)/.raw_checksums
SOURCES   := $(shell find src -name '*.py' 2>/dev/null)

# Additional sources (see docs/02_data_and_eda.md)
CAB_DIR      := data/control_area_balance/snapshots
WEATHER_DIR  := data/weather/ecmwf_ifs
WEATHER_FROM := 2026-01-01
META_DIR     := data/meta
SITES        := $(META_DIR)/weather_sites.csv
HOLIDAYS     := $(META_DIR)/holidays_ch.csv
REGISTER     := data/external/bfe_anlagen.zip
REGISTER_URL := https://data.geo.admin.ch/ch.bfe.elektrizitaetsproduktionsanlagen/csv/2056/ch.bfe.elektrizitaetsproduktionsanlagen.zip
CAB_DATA     := $(OUT_DIR)/control_area_balance.parquet
WEATHER_DATA := $(OUT_DIR)/weather_forecasts.parquet
RESERVOIR_DIR := data/reservoirs/snapshots
RESERVOIR_YEARS ?=
RESERVOIR_DATA := $(OUT_DIR)/reservoir_filling.parquet
# Issue #37 data, one folder per source (energy_charts without key, entsoe_api with token), each with
# the live snapshots of the scheduled job in snapshots/ and the one-time history in backfill/
ENTSOE_DIR   := data/entsoe
ENTSOE_FROM  ?= 2026-01-01
ENTSOE_DATA  := $(OUT_DIR)/entsoe.parquet
# Python version the lock file was created with, read from its first line "# python X.Y".
LOCK_PY   := $(shell sed -n '1s/^\# python //p' $(LOCK) 2>/dev/null)


.PHONY: help venv check-venv lock data fetch fetch-cab fetch-weather fetch-reservoirs fetch-energy-charts fetch-energy-charts-history fetch-entsoe-api fetch-entsoe-api-history entsoe-availability sites holidays figures figures-reservoirs profile notebook test test-all tracking-check select compare final-test-preflight final-test explain bandit-exploration clean-data FORCE



help: ## Show available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-14s %s\n", $$1, $$2}'

venv: $(VENV)/.installed ## Create .venv with the exact versions from requirements.lock

# Windows run targets use the existing supported Python environment.
# The explicit `make venv` target retains the Python 3.14 lock workflow.
check-venv:
	@test -x $(PY) || { echo "no $(VENV), create it as described in README.md"; exit 1; }
	@$(PY) -c 'import energy_price, pandas, pyarrow, holidays'

# requirements.lock pins exact versions as constraints. Packages it does not list,
# e.g. platform-specific ones or a dependency newly added to pyproject.toml, are resolved normally.
$(VENV)/.installed: pyproject.toml $(wildcard $(LOCK))
	test -d $(VENV) || $(PYTHON) -m venv $(VENV)
	@$(PY) -c 'import sys; have = "%d.%d" % sys.version_info[:2]; want = "$(LOCK_PY)"; \
		sys.exit(f"$(VENV) uses Python {have}, but $(LOCK) was created with Python {want}.\nDelete $(VENV) and run: make venv PYTHON=python{want}") if want and have != want else None'
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install $(if $(wildcard $(LOCK)),-c $(LOCK)) -e ".[notebooks,dev,tracking]"
	touch $@

lock: ## Write the package versions installed in .venv to requirements.lock
	@test -x $(PY) || { echo "no $(VENV), run make venv first"; exit 1; }
	@$(PY) -c 'import sys; print("# python %d.%d" % sys.version_info[:2])' > $(LOCK).tmp
	$(PY) -m pip freeze --exclude-editable >> $(LOCK).tmp
	@mv $(LOCK).tmp $(LOCK)

data: $(DATASET) $(CAB_DATA) $(WEATHER_DATA) $(RESERVOIR_DATA) $(ENTSOE_DATA) ## Build all processed tables (only if inputs changed)

fetch: fetch-cab fetch-weather fetch-reservoirs ## Download new Swissgrid, weather and reservoir data (network)

fetch-reservoirs: $(ENV_READY) ## Fetch official BFE reservoir data and report new weeks or revisions
	$(PY) -m energy_price.data.reservoir --out $(RESERVOIR_DIR) $(if $(strip $(RESERVOIR_YEARS)),--years $(RESERVOIR_YEARS))

fetch-cab: $(ENV_READY) ## Store a new Swissgrid control area balance snapshot if it changed
	$(PY) -m energy_price.data.fetch_swissgrid --out $(CAB_DIR)

fetch-weather: $(ENV_READY) ## Download weather forecast runs that are not stored yet
	$(PY) -m energy_price.data.fetch_weather --sites $(SITES) --out $(WEATHER_DIR) --start $(WEATHER_FROM)

# The live series is written by the scheduled GitHub Actions job (.github/workflows/fetch-entsoe.yml).
# A local live fetch is for testing: committing its log would conflict with the job's commits.
fetch-energy-charts: $(ENV_READY) ## Fetch load, generation forecasts and day-ahead prices once from Energy-Charts (no key)
	$(PY) -m energy_price.data.fetch_energy_charts --out $(ENTSOE_DIR)/energy_charts/snapshots

fetch-energy-charts-history: $(ENV_READY) ## Download the Energy-Charts history from ENTSOE_FROM (default 2026-01-01)
	$(PY) -m energy_price.data.fetch_energy_charts --out $(ENTSOE_DIR)/energy_charts/backfill --history-from $(ENTSOE_FROM)

fetch-entsoe-api: $(ENV_READY) ## Fetch the same data once from the ENTSO-E API (needs ENTSOE_API_TOKEN)
	$(PY) -m energy_price.data.fetch_entsoe --out $(ENTSOE_DIR)/entsoe_api/snapshots

fetch-entsoe-api-history: $(ENV_READY) ## Download the ENTSO-E API history from ENTSOE_FROM (needs ENTSOE_API_TOKEN)
	$(PY) -m energy_price.data.fetch_entsoe --out $(ENTSOE_DIR)/entsoe_api/backfill --history-from $(ENTSOE_FROM)

entsoe-availability: $(ENV_READY) ## Evaluate the fetch logs of both sources against the availability criterion (docs/02_data_and_eda.md, section 7)
	$(PY) -m energy_price.data.entsoe --log $(wildcard $(ENTSOE_DIR)/*/snapshots/fetch_log.csv) --out $(ENTSOE_DIR)/availability.csv

$(REGISTER):
	mkdir -p $(dir $@)
	curl -sSfL -o $@.tmp $(REGISTER_URL) && mv $@.tmp $@

sites: $(REGISTER) $(ENV_READY) ## Choose the weather sites from the BFE photovoltaic register
	$(PY) -m energy_price.data.pv_sites --register $(REGISTER) --out $(META_DIR)

holidays: $(ENV_READY) ## Write the legal holidays of all cantons
	$(PY) -m energy_price.data.holidays_ch --years 2026 2027 --out $(HOLIDAYS)

# Checksum stamps as for the prices: rebuild when a file is added, removed or its content changes.
# A changed stamp also deletes the derived table: make 3.81 compares whole seconds, so a change in
# the same second as the last build would otherwise go unnoticed and leave the table stale for good.
CAB_STAMP     := $(OUT_DIR)/.cab_checksums
WEATHER_STAMP := $(OUT_DIR)/.weather_checksums
RESERVOIR_STAMP := $(OUT_DIR)/.reservoir_checksums
ENTSOE_STAMP  := $(OUT_DIR)/.entsoe_checksums

$(ENTSOE_STAMP): FORCE | $(ENV_READY)
	@mkdir -p $(OUT_DIR)
	@$(PY) -m energy_price.data.checksums $(ENTSOE_DIR) --pattern '*Z.*' > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; rm -f $(ENTSOE_DATA); fi

$(ENTSOE_DATA): $(ENTSOE_STAMP) $(SOURCES) | $(ENV_READY)
	$(PY) -m energy_price.data.build_sources entsoe --src $(ENTSOE_DIR) --out $@

$(RESERVOIR_STAMP): FORCE | $(ENV_READY)
	@mkdir -p $(OUT_DIR)
	@$(PY) -m energy_price.data.checksums $(RESERVOIR_DIR) --pattern 'reservoirs-*.json' > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; rm -f $(RESERVOIR_DATA); fi

$(RESERVOIR_DATA): $(RESERVOIR_STAMP) $(SOURCES) | $(ENV_READY)
	$(PY) -m energy_price.data.build_sources reservoirs --src $(RESERVOIR_DIR) --out $@

$(CAB_STAMP): FORCE | $(ENV_READY)
	@mkdir -p $(OUT_DIR)
	@$(PY) -m energy_price.data.checksums $(CAB_DIR) --pattern 'control-area-balance-*.csv' > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; rm -f $(CAB_DATA); fi

$(WEATHER_STAMP): FORCE | $(ENV_READY)
	@mkdir -p $(OUT_DIR)
	@$(PY) -m energy_price.data.checksums $(WEATHER_DIR) --pattern 'run_*.json' > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; rm -f $(WEATHER_DATA); fi

$(CAB_DATA): $(CAB_STAMP) $(SOURCES) | $(ENV_READY)
	$(PY) -m energy_price.data.build_sources cab --src $(CAB_DIR) --out $@

$(WEATHER_DATA): $(WEATHER_STAMP) $(SOURCES) | $(ENV_READY)
	$(PY) -m energy_price.data.build_sources weather --src $(WEATHER_DIR) --out $@

figures: data $(REGISTER) ## Render the figures of docs/02_data_and_eda.md
	$(PY) -m energy_price.data.figures_data --out docs/figures

figures-reservoirs: $(RESERVOIR_DATA) ## Render only the reservoir figures
	$(PY) -m energy_price.data.figures_data --out docs/figures --only-reservoirs

# Checksums of all raw files. Rewritten only when a file is added, removed or its content
# changes, so a rebuild never depends on file modification times (cp -p, unzip, git checkout).
$(RAW_STAMP): FORCE | $(ENV_READY)
	@mkdir -p $(OUT_DIR)
	@$(PY) -m energy_price.data.checksums $(RAW_DIR) > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; rm -f $(DATASET); fi

$(DATASET): $(RAW_STAMP) $(SOURCES) | $(ENV_READY)
	$(PY) -m energy_price.data.build_dataset --raw $(RAW_DIR) --out $@

# fg-data-profiling requires pandas < 3, the project pins pandas 3. The profile therefore runs in its own
# environment, pinned by requirements-profile.lock (same first-line format as requirements.lock).
PROFILE_VENV := .venv-profile
PROFILE_PY   := $(PROFILE_VENV)/bin/python
PROFILE_LOCK := requirements-profile.lock

PROFILE_LOCK_PY := $(shell sed -n '1s/^\# python //p' $(PROFILE_LOCK) 2>/dev/null)

$(PROFILE_VENV)/.installed: $(PROFILE_LOCK)
	test -d $(PROFILE_VENV) || $(PYTHON) -m venv $(PROFILE_VENV)
	@$(PROFILE_PY) -c 'import sys; have = "%d.%d" % sys.version_info[:2]; want = "$(PROFILE_LOCK_PY)"; \
		sys.exit(f"$(PROFILE_VENV) uses Python {have}, but $(PROFILE_LOCK) was created with Python {want}.\nDelete $(PROFILE_VENV) and run: make profile PYTHON=python{want}") if want and have != want else None'
	$(PROFILE_PY) -m pip install --upgrade pip
	$(PROFILE_PY) -m pip install -r $(PROFILE_LOCK)
	touch $@

profile: data $(PROFILE_VENV)/.installed ## Automated HTML profile per table in reports/ (fg-data-profiling)
	PYTHONPATH=src $(PROFILE_PY) -m energy_price.profile_data --out reports

# The default kernel starts a bare `python`; .venv/bin comes first on PATH so that it is the one from .venv.
# JUPYTER_CONFIG_DIR skips the personal ~/.jupyter, so the run is the same on every machine.
# NB selects the notebooks, e.g. `make notebook NB=notebooks/03_bandit_architektur.ipynb`. Outputs depend on the newest
# control area balance snapshot, so re-running an older notebook can change its stored numbers.
NB ?= notebooks/01_exploratory_data_analysis.ipynb

notebook: data ## Run the EDA notebook (or NB=...) top to bottom and store the outputs in place
	PATH="$(abspath $(VENV))/bin:$$PATH" JUPYTER_CONFIG_DIR="$(abspath $(VENV))/etc/jupyter" $(PY) -m jupyter nbconvert --to notebook --execute --inplace $(NB)

test: $(ENV_READY) ## Run unit tests
	$(PY) -m pytest -m "not realdata"

test-all: $(ENV_READY) ## Run unit tests and checks against the real data
	$(PY) -m pytest

tracking-check: $(ENV_READY) ## Check the W&B login and team entity (network, see docs/archive/experiment_tracking.md)
	$(PY) -m energy_price.evaluation.tracking

# Walk-forward backtest (docs/03_evaluation_and_pipeline.md). MODEL is a folder in src/energy_price/models/.
# JOBS parallel folds (-1: all cores), TRACK=1 logs to W&B, REFIT=k refits every k days (default: model).
MODEL ?= baseline_model
JOBS  ?= -1
select: data ## Every GRID setting x window of MODEL on all validation days (Apr to Aug), reports/MODEL/select_*
	$(PY) -m energy_price.evaluation.experiment $(MODEL) select --jobs $(JOBS) $(if $(TRACK),--track) $(if $(REFIT),--refit-every $(REFIT))

compare: data ## CHOSEN of every model, reference and B2 on the same validation days, reports/compare/
	$(PY) -m energy_price.evaluation.experiment compare --jobs $(JOBS) $(if $(TRACK),--track)

final-test-preflight: data ## Every check of final-test (data, CHOSEN, clean tree), writes no protocol and scores nothing (#53)
	$(PY) -m energy_price.evaluation.experiment final-test --preflight

final-test: data ## The one run on the locked test period (Sep, Oct) after the freeze; needs UNLOCK_TEST=1 (issue #53)
	$(PY) -m energy_price.evaluation.experiment final-test --jobs $(JOBS) $(if $(TRACK),--track) $(if $(UNLOCK_TEST),--unlock-test)

# EXPLAIN=<model folder>:<CHOSEN variant> overrides the final model (default in evaluation/explain.py).
explain: data ## Importance per quantile and radiation PDP of the final model on the validation days (#65), reports/explain/
	$(PY) -m energy_price.evaluation.explain --jobs $(JOBS) $(if $(EXPLAIN),--model $(EXPLAIN))

# The bandit check (#21, tested and rejected) splits the validation period itself: fit-spans on April
# and May, evaluate-spans on June to August. It never uses test days.
STEP  ?= evaluate-spans
bandit-exploration: data ## Rejected bandit check (#21), STEP fit-spans or evaluate-spans (docs/04_models.md)
	$(PY) -m energy_price.exploration.bandit.run $(STEP) --jobs $(JOBS)

clean-data: ## Delete the processed data (raw data stays untouched)
	rm -rf $(OUT_DIR)

FORCE:
