# energy_price_prediction
CDS1 Balance Energy Price Prediction Challenge

## Management Summary

**Ziel:** Am Vortag um 11:00 (D−1) den Schweizer Ausgleichsenergiepreis für alle 96 Viertelstunden des Liefertags D vorhersagen, mit P10, P50 und P90 als Unsicherheitsmass pro Viertelstunde. Weil seit 01.01.2026 das Einpreissystem gilt, verwenden wir nur Daten ab 2026 ([Domäne](docs/00_domain.md), [Owner-Entscheide](docs/meetings/2026-10-01_owner.md)).

**Vorgehen:**

- **Daten:** Swissgrid-Preise und Systembilanz bis D−2, ECMWF-Wetterprognosen des Laufs D−2 18 UTC, Feiertage nach Kanton und Stauseen. Für jede Quelle ist belegt, was um D−1 11:00 bekannt ist, und Tests verhindern Data Leakage ([`02_data_and_eda.md`](docs/02_data_and_eda.md)). Last- und Day-Ahead-Preise (#37) werden seit Dezember 2026 täglich erhoben. Im Gradient Boosting geprüft, verbessern sie die Prognose nicht ([`04_models.md`](docs/04_models.md#gradient-boosting-mit-day-ahead-preisen), #64)
- **Bewertung:** Hauptmetrik ist der mittlere Pinball-Loss über P10, P50 und P90, dazu MAE von P50, Abdeckung und Bandbreite ([`03_evaluation_and_pipeline.md`](docs/03_evaluation_and_pipeline.md)). Massstab ist eine Referenz aus den Preisen derselben Viertelstunde der letzten 56 Tage
- **Pipeline:** tägliches Walk-forward mit Training bis D−2, Auswahl auf der Validierung April bis August, Test September und Oktober im Code gesperrt und genau einmal ausgewertet ([`03_evaluation_and_pipeline.md`](docs/03_evaluation_and_pipeline.md#3-tägliches-walk-forward))

**Ergebnis** auf der Validierung 01.04. bis 31.08.2026 (152 Tage, ct/kWh, tiefer ist besser, alle Modelle in der [Modellübersicht](docs/04_models.md)):

| Modell | Pinball | gegenüber Referenz [95 %] | MAE P50 | Abdeckung 80 % |
|---|---|---|---|---|
| Referenz (letzte 56 Tage) | 3.301 | Massstab | 9.943 | 76.2 % |
| Baseline B1 (nur Kalender) | 3.309 | +0.3 % (−0.044 bis +0.083) | 9.973 | 77.1 % |
| Quantil-LASSO mit Preisen bis D−2 (`B3`) | 3.264 | −1.1 % (−0.090 bis +0.014) | 9.879 | 78.2 % |
| Quantil-LASSO (`B2`) | 3.256 | −1.4 % (−0.098 bis +0.019) | 9.779 | 76.3 % |
| Regime-Modell short/long | 3.252 | −1.5 % (−0.108 bis +0.025) | 9.817 | 77.8 % |
| Baseline B2 (Kalender und Sonne) | 3.248 | −1.6 % (−0.105 bis +0.003) | 9.793 | 76.9 % |
| Baseline B2, kalibriert | 3.238 | −1.9 % (−0.120 bis −0.006) | 9.793 | 80.5 % |
| Gradient Boosting | 3.202 | −3.0 % (−0.152 bis −0.044) | **9.773** | 76.1 % |
| Gradient Boosting, kalibriert | **3.190** | **−3.3 % (−0.172 bis −0.050)** | **9.773** | 80.3 % |

Prozent: Pinball gegenüber der Referenz, negativ ist besser. In Klammern das 95 %-Intervall der mittleren täglichen Differenz in ct/kWh (Block-Bootstrap, 7-Tage-Blöcke). Schliesst es 0 ein, ist der Unterschied nicht gesichert. Quelle: `reports/compare/validation_scores.csv`, Lauf vom 20.11.2026 auf Commit `90aec86`.

- **Der Mehrwert liegt im Band, nicht im Median:** Der MAE sinkt nur von 9.943 auf 9.773. Die Kalibrierung hebt die Abdeckung des Bands P10 bis P90 von 76.1 % auf 80.3 % und senkt dabei den Pinball-Loss
- **Die Richtung ist am Vortag kaum vorhersagbar:** Der Sprung zwischen Preis A (short) und Preis B (long) treibt den Preis am stärksten, ist um D−1 11:00 aber weitgehend offen. Das Regime-Modell short/long bringt deshalb keinen Vorteil
- **Vergangene Preise helfen nicht:** Preisniveau und Systembilanz bis D−2 verbessern das Quantil-LASSO nicht. Der beste Kandidat mit Preisen (`B3`) erreicht 3.264 (MAE 9.879), der beste mit Preisen und Systembilanz (`B4`) 3.265 (MAE 9.893), ohne beides 3.256 (MAE 9.779). Die Unterschiede sind klein und gegenüber B2 nicht gesichert

**Test** auf September und Oktober 2026, 61 Tage, genau einmal ausgewertet ([Testevaluierung](docs/test_evaluation.md), [Kurzfassung](docs/04_models.md#test-auf-september-und-oktober)):

- **Das finale Modell hält gegenüber der Referenz:** Das kalibrierte Gradient Boosting erreicht 2.913 und ist 4.1 % besser als die Referenz, gesichert (−0.178 bis −0.045). Die Abdeckung liegt bei 77.6 %, im Oktober wegen steigender Preise nur bei 71.4 %
- **Gegenüber B2 ist es gleich gut** (−0.010, −0.024 bis +0.031). Der Vorsprung aus der Validierung hat sich nicht bestätigt
- **Am besten war das Quantil-LASSO mit Preisen bis D−2** (2.814). Das finale Modell war vor dem Test festgelegt und wird nicht gewechselt ([Entscheid 25](docs/05_decision_log.md#5-modelle))

**Grenzen:** Die Validierungszahlen sind leicht optimistisch, weil jedes Modell das beste von bis zu 48 Kandidaten ist. Der Test umfasst nur 61 Tage in einem Herbst mit steigendem Preisniveau. Die Daten decken nur Frühling bis Herbst ab, und seit 04.11.2026 wird der Schweizer Day-Ahead-Markt in Viertelstunden gehandelt.

How models are trained, selected and compared: **[`docs/03_evaluation_and_pipeline.md`](docs/03_evaluation_and_pipeline.md#3-tägliches-walk-forward)**.

## Documentation

The same docs are published as a [wiki](https://github.com/ibidreli/energy_price_prediction/wiki). `docs/` is the source, the wiki is a copy.

| Path | Content |
|---|---|
| [`docs/00_domain.md`](docs/00_domain.md) | Domain knowledge: terms, actors, how balance energy prices are formed, who pays whom |
| [`docs/01_assignment.md`](docs/01_assignment.md) | Assignment: what the module expects, quoted, and how we meet each point |
| [`docs/02_data_and_eda.md`](docs/02_data_and_eda.md) | Data sources, leakage rules, choice of the six weather sites; exploratory analysis (H1 to H12) and feature candidates; notebook [`notebooks/01_exploratory_data_analysis.ipynb`](notebooks/01_exploratory_data_analysis.ipynb) |
| [`docs/03_evaluation_and_pipeline.md`](docs/03_evaluation_and_pipeline.md) | Forecast output (P10, P50, P90), metrics and reference; training pipeline with daily walk-forward, windows, selection and the locked test period |
| [`docs/04_models.md`](docs/04_models.md) | Model structure, how to add a model, and one section per model with hypothesis, results and decision |
| [`docs/05_decision_log.md`](docs/05_decision_log.md) | Decision log: the project decisions with status, data and reasons |
| [`docs/06_reflection.md`](docs/06_reflection.md) | **Reflection:** what we would do differently (domain, structure, realistic goal, common thread, W&B), negative results, limits and lessons after the test run (#69) |
| [`docs/explainability.md`](docs/explainability.md) | Explainability of the final model: permutation importance per quantile and radiation partial dependence on the validation days, compared with H3 and H8 (#65) |
| [`docs/test_evaluation.md`](docs/test_evaluation.md) | Test result: the one test run on September and October 2026 (#53), metrics of all twelve forecasts, the final model and a reflection; raw results in [`docs/results/test_2026-09_10/`](docs/results/test_2026-09_10/README.md) |
| [`docs/archive/`](docs/archive/) | Earlier, more detailed docs: model details, results of the old pipeline, Kanban workflow and W&B tracking |
| [`docs/meetings/`](docs/meetings/) | Meeting notes, one file per meeting (`YYYY-MM-DD_<who>.md`) |

## Setup

The pinned setup uses Python 3.14 and GNU Make. Windows can also use an existing
Python >=3.11 environment as described below.

```bash
make venv        # create .venv with the exact versions from requirements.lock
make data        # build all tables in data/processed/ from the raw files
make fetch       # download new Swissgrid, weather and reservoir data (network)
make test        # run the unit tests
make notebook    # run the EDA notebook and store its outputs (other: NB=notebooks/02_bandit_architektur.ipynb)
make profile     # automated HTML profile per table in reports/ (own .venv-profile)
make tracking-check  # check the W&B login, after the setup in docs/archive/experiment_tracking.md
make help        # list all targets
```

`make data` only rebuilds when a raw file was added, removed or changed.

**Dependencies.** `requirements.lock` pins every package version and records the Python version it was created with. `make venv` installs exactly these versions and stops with a hint if your Python version differs, for example `make venv PYTHON=python3.14`. To add or update a package: change `pyproject.toml`, install it into `.venv`, then run `make lock` and commit the new lock file. The code itself also runs on Python 3.11 with pandas 2.2.

**Profiling.** `fg-data-profiling` (formerly `ydata-profiling`) requires pandas < 3, the project uses pandas 3. `make profile` therefore installs it into a separate `.venv-profile` from `requirements-profile.lock` and never touches `.venv`.

## Training pipeline

The concept, periods and rules are in [`docs/03_evaluation_and_pipeline.md`](docs/03_evaluation_and_pipeline.md#3-tägliches-walk-forward). The commands in order:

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
│   ├── _template/        copy to start a new model (docs/04_models.md)
│   ├── baseline_model/   model.py + README.md
│   └── ...               planned models (README only), see docs/04_models.md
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

See [`docs/02_data_and_eda.md`](docs/02_data_and_eda.md) for what each source means and why it is available at forecast time.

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
in 2026. See [reservoir data and availability](docs/archive/data_eda_detail.md#6-stauseen-bfe).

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
