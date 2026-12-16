# energy_price_prediction
CDS1 Balance Energy Price Prediction Challenge

How models are trained, selected and compared: **[`docs/training_pipeline.md`](docs/training_pipeline.md)**.

## Documentation

| Path | Content |
|---|---|
| [`docs/overview.md`](docs/overview.md) | Domain wiki: actors, how balance energy prices are formed, open questions |
| [`docs/data.md`](docs/data.md) | Data sources, leakage rules, choice of the six weather sites, figures |
| [`docs/eda.md`](docs/eda.md) | Exploratory analysis in two rounds (H1 to H12), feature candidates, questions for the owner; notebook [`notebooks/01_exploratory_data_analysis.ipynb`](notebooks/01_exploratory_data_analysis.ipynb) |
| [`docs/training_pipeline.md`](docs/training_pipeline.md) | **Training pipeline:** daily walk-forward, windows, selection on the validation months, comparison, locked test period, commands |
| [`docs/test_evaluation.md`](docs/test_evaluation.md) | **Test result:** the one test run on September and October 2026 (#53), metrics of all twelve forecasts, the final model and a reflection; raw results in [`docs/results/test_2026-09_10/`](docs/results/test_2026-09_10/README.md) |
| [`docs/06_reflection.md`](docs/06_reflection.md) | **Reflection:** what we would do differently (domain, structure, realistic goal, common thread, W&B), negative results, limits and lessons after the test run (#69) |
| [`docs/evaluation.md`](docs/evaluation.md) | Forecast output (P10, P50, P90), metrics (mean pinball loss, MAE, coverage, width), reference and backtest, with reasons derived from the data (notebook chapter 1.4); code in `src/energy_price/metrics.py` |
| [`docs/explainability.md`](docs/explainability.md) | Explainability of the final model: permutation importance per quantile and radiation partial dependence on the validation days, compared with H3 and H8 (#65) |
| [`docs/metric.md`](docs/metric.md) | Replaced by `docs/evaluation.md`, kept as a pointer |
| [`docs/project_management.md`](docs/project_management.md) | Kanban workflow, WIP limits, Definition of Ready/Done, labels, rituals |
| [`docs/models/README.md`](docs/models/README.md) | Model structure: one folder per model, shared backtest, how to start a new model from the template |
| [`docs/models/baseline_model.md`](docs/models/baseline_model.md) | Baseline: linear quantile regression against a historical reference, backtest and results |
| [`docs/exploration/bandit/README.md`](docs/exploration/bandit/README.md) | Explorative architecture check of a bandit over the models, not a model candidate; notebook [`notebooks/03_bandit_architektur.ipynb`](notebooks/03_bandit_architektur.ipynb) |
| [`docs/experiment_tracking.md`](docs/experiment_tracking.md) | W&B setup per person, run conventions, what never goes online |
| [`docs/meetings/`](docs/meetings/) | Meeting notes, one file per meeting (`YYYY-MM-DD_<who>.md`) |

## Setup

The pinned setup uses Python 3.14 and GNU Make. Windows can also use an existing
Python >=3.11 environment as described below.

```bash
make venv        # create .venv with the exact versions from requirements.lock
make data        # build all tables in data/processed/ from the raw files
make fetch       # download new Swissgrid, weather and reservoir data (network)
make test        # run the unit tests
make notebook    # run the EDA notebook and store its outputs (other: NB=notebooks/03_bandit_architektur.ipynb)
make profile     # automated HTML profile per table in reports/ (own .venv-profile)
make tracking-check  # check the W&B login, after the setup in docs/experiment_tracking.md
make help        # list all targets
```

`make data` only rebuilds when a raw file was added, removed or changed.

**Dependencies.** `requirements.lock` pins every package version and records the Python version it was created with. `make venv` installs exactly these versions and stops with a hint if your Python version differs, for example `make venv PYTHON=python3.14`. To add or update a package: change `pyproject.toml`, install it into `.venv`, then run `make lock` and commit the new lock file. The code itself also runs on Python 3.11 with pandas 2.2.

**Profiling.** `fg-data-profiling` (formerly `ydata-profiling`) requires pandas < 3, the project uses pandas 3. `make profile` therefore installs it into a separate `.venv-profile` from `requirements-profile.lock` and never touches `.venv`.

## Training pipeline

The concept, periods and rules are in [`docs/training_pipeline.md`](docs/training_pipeline.md). The commands in order:

```bash
make select MODEL=gbm_quantile    # every GRID setting x window on all validation days, reports/gbm_quantile/select_*
make compare                      # CHOSEN of every model, reference and B2 on the same quarter hours, reports/compare/
make final-test-preflight         # every check of the test run, writes and scores nothing (repeatable)
make final-test UNLOCK_TEST=1     # once, after the freeze (#53); writes docs/test_protocol.json before scoring
make bandit-exploration STEP=fit-spans|evaluate-spans   # rejected bandit check (#21), validation days only
```

Options: `JOBS=<n>` parallel folds (default all cores), `TRACK=1` logs to W&B, `REFIT=<k>` refits every k days in `select` (default: the model's `REFIT_EVERY`, usually 1). Runs are started by the team, there is no scheduler.

## Code

```text
src/energy_price/
├── paths.py           repository paths, defined once
├── availability.py    what is known at the issue time D-1 11:00 (leakage rules)
├── data/              1. download and read the raw data, build data/processed/ and the data figures
│                         (make fetch, make data, make figures)
├── features/          2. model input table and feature sets (B1 to B6; B5 adds the day-ahead prices, B6 the load, #37)
├── models/            3. one folder per model
│   ├── shared/           code all models use: base.py, linear.py, reference.py
│   ├── _template/        copy to start a new model (docs/models/README.md)
│   ├── baseline_model/   model.py + README.md
│   └── ...               planned models (README only), see docs/models/README.md
└── evaluation/        4. backtest, scores, experiment runner, figures, W&B tracking
```

The folders follow the order of the work: provide the data, form features, train models, evaluate.
Python package names cannot start with a digit, so the numbers are only shown here.

Tests are in `tests/`: `test_<package>_<module>.py` for the shared parts, `test_<model>.py` for a model.

## Data

| Folder | Content |
|---|---|
| `data/ausgleichpreis/<year>/` | Raw Swissgrid balance energy prices, monthly XML and XLSX, unchanged as downloaded |
| `data/control_area_balance/snapshots/` | Swissgrid control area balance, every downloaded version plus `manifest.csv` (`make fetch-cab`) |
| `data/weather/ecmwf_ifs/` | Archived ECMWF weather forecasts for six sites, one JSON per model run (`make fetch-weather`) |
| `data/reservoirs/snapshots/` | Swiss reservoir filling levels directly from the BFE CSV, versioned JSON snapshots with `manifest.csv` and `fetch_log.csv` (`make fetch-reservoirs`) |
| `data/entsoe/<source>/snapshots/` | Load and generation forecasts and day-ahead prices (#37) from Energy-Charts (`energy_charts`, no key) and, with a token, the ENTSO-E API (`entsoe_api`): every changed response with `manifest.csv` and `fetch_log.csv`, committed by the scheduled job [`.github/workflows/fetch-entsoe.yml`](.github/workflows/fetch-entsoe.yml) |
| `data/entsoe/<source>/backfill/` | The same from 2026-01-01, downloaded once (`make fetch-energy-charts-history` or "Run workflow") |
| `data/meta/` | Weather sites, PV capacity per canton, cantonal holidays (`make sites`, `make holidays`) |
| `data/external/` | Large third-party downloads (BFE plant register), not in git |
| `data/processed/` | Generated, not in git. Rebuild with `make data` |

See [`docs/data.md`](docs/data.md) for what each source means and why it is available at forecast time.

`balance_prices.parquet` has one row per quarter hour:

| Column | Meaning |
|---|---|
| `timestamp_utc`, `timestamp_local` | Start of the quarter hour, UTC and Europe/Zurich |
| `aep_ct_kwh` | Single balance energy price `BG-AEP` in ct/kWh. Valid since 2026, published in parallel from 2025-07 |
| `long_ct_kwh`, `short_ct_kwh` | Two-price system `BG-long` / `BG-short` until 2025-12-31 |
| `regime` | `two_price` before 2026-01-01, `single_price` from then on |

`reservoir_filling.parquet` contains weekly energy content (`stored_twh`), capacity
(`capacity_twh`) and filling level (`filling_pct`) for four Swiss regions and the
Swiss total, retaining every snapshot version. Use `latest_reservoir_report` to select
the latest report actually observed by D-1 11:00. Historical publication times
are unknown; a snapshot downloaded today cannot establish availability earlier
in 2026. See [reservoir data and availability](docs/data.md#6-stauseen-bfe).

```bash
make fetch-reservoirs                  # fetch BFE weekly reports for the current year (network)
make data                              # rebuild all four processed tables
# Optional: explicitly choose years
make fetch-reservoirs RESERVOIR_YEARS="2025 2026"
```

### Windows / PowerShell

Install Git for Windows (its Bash shell supplies the Unix tools used by Make).
Set up the environment and install GNU Make once:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[dev]" gnumake "matplotlib>=3.9"
```

Activate the environment in each new terminal, then use the same Make targets:

```powershell
.venv/Scripts/Activate.ps1
make fetch-reservoirs
make data
make figures-reservoirs
make test-all
```

Run from the repository root. Windows run targets check the existing Python
>=3.11 environment. The explicit `make venv` command retains the pinned Python
3.14 workflow. Git Bash is expected at `C:/Program Files/Git/bin/bash.exe`;
use `GIT_BASH="<path>"` if Git is installed elsewhere.

The reservoir download defaults to the current calendar year in Europe/Zurich
and `data/reservoirs/snapshots/`. Override with
`make fetch-reservoirs RESERVOIR_YEARS="2025 2026"` when needed.
The direct Python command remains `python -m energy_price.data.reservoir`, with
optional `--years` and `--out` arguments.

The download reads the official BFE CSV directly and compares its weekly values
with the last snapshot. Output distinguishes new weeks, revisions and unchanged
values, and reports the age of the latest reference Sunday. Historical
Energy-Charts snapshots remain readable. Raw BFE CSV text is stored inside the
JSON envelope with `source_format="bfe_csv"`; the CSV covers all years, while
processing selects the requested year. Failed or invalid downloads do not
replace existing snapshots.
