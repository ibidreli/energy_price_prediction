# Rohergebnisse des Testlaufs September/Oktober 2026 (#53)

Unveränderte Kopien aus `reports/compare/` (nicht versioniert) des einen Laufs `make final-test UNLOCK_TEST=1 TRACK=1` vom 13.12.2026, 23:00:48 bis 14.12.2026, 00:16:45 auf dem Freeze-Commit `90dd77a`. Das Protokoll dazu ist [`docs/test_protocol.json`](../../test_protocol.json), die Auswertung und Reflexion steht in [`docs/05_test_evaluation.md`](../../05_test_evaluation.md).

| Datei | Inhalt |
|---|---|
| `test_model_scores.csv` | eine Zeile je Modell: Pinball (gesamt, P10, P50, P90, Tagesmittel), MAE P50, Abdeckung 80 %, Bandbreite, Skill zur Referenz |
| `test_scores.csv` | Vergleich je Modell mit Referenz und B2: mittlere tägliche Differenz mit 95-%-Block-Bootstrap (7 Tage, 5000 Wiederholungen) |
| `test_block_scores.csv` | dieselben Kennzahlen je Monat (2026-09, 2026-10, `all`) mit Rang |
| `test_breakdowns.csv` | Aufschlüsselung nach Uhrzeit, Monat, Tagtyp und Richtung |
| `test_daily_pinball.csv` | mittlerer Pinball je Liefertag und Modell, Grundlage der Intervalle |
| `test_runtime.csv` | Sekunden je Fit |
| `test_run_info.json` | Commit, Paketversionen, Design, `dropped_days` (leer) |
| `test_wandb_urls.json` | die 12 W&B-Runs (Projekt `fhnw-cds1/energy-price-prediction`) |
| `test_forecasts.parquet` | alle P10, P50 und P90 je Viertelstunde und Modell mit Preis und Merkmalen (70'320 Zeilen, 2.2 MB, SHA-256 `2c026f5b…6f44`). Versioniert, weil der Test nicht wiederholt werden darf und jede spätere Analyse nur von diesen Prognosen ausgehen kann |
| `run.log` | vollständiges Log des Startskripts inklusive Preflight; die Zeilen `findfont: Font family 'Segoe UI' not found.` sind harmlose Warnungen von matplotlib |

Die Grafiken liegen in [`docs/figures/test/`](../../figures/test/).
