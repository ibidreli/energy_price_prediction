# Gradient Boosting mit Day-Ahead-Preisen im Detail

Ausführliche Doku des Modells aus #64. Die gültige Kurzfassung steht in [`04_models.md`](../04_models.md#gradient-boosting-mit-day-ahead-preisen).

**Status:** abgeschlossen, Hypothese nicht bestätigt, verworfen (#64); im Test (#53) nur zur Information mitgerechnet, siehe [Entscheid](#5-entscheid) · **Verantwortlich:** Elias Pulver · **Issue:** #64 · **Stand der Zahlen:** 13.12.2026 · **Ablauf:** [`03_evaluation_and_pipeline.md`](../03_evaluation_and_pipeline.md)

## 1. Hypothese

Die Day-Ahead-Preise von D−1 geben dem Boosting das aktuelle Preisniveau, das den B2-Merkmalen fehlt. Das Modell hat deshalb einen kleineren Pinball-Loss als `gbm_quantile`. Geschrieben vor dem Auswahllauf.

## 2. Herleitung

- **Ausgangspunkt:** Ohne Abruf von aFRR und mFRR gilt der Swissix-Day-Ahead-Preis als Ausgleichspreis ([`00_domain.md`](../00_domain.md)). Der Preis von D ist um 11:00 noch nicht bekannt, der von D−1 schon. Er ist einen Tag jünger als alle Swissgrid-Daten
- **Erwarteter Vorteil:** B2 kennt nur Kalender und Sonne. Das Preisniveau lernt `gbm_quantile` bisher nur indirekt über das Trainingsfenster
- **Vorwissen:** In einem Probelauf vom 10.12.2026 auf denselben Validierungstagen war B5 (B4 + Day-Ahead-Preise) schlechter als B2: 3.229 gegenüber 3.202. B4 allein lag bei 3.237. Das deutet darauf hin, dass die Daten bis D−2 aus B4 schaden. Deshalb prüft dieses Modell die Day-Ahead-Preise ohne diese Daten

## 3. Vorgehen

- **Modell:** `GradientBoostingQuantileModel` wie in [`gbm_quantile`](../04_models.md#gradient-boosting), je ein Modell für P10, P50 und P90
- **Features:** `B2_DA` = B2 + Block `day_ahead_prices` ([`data_eda_detail.md`, Abschnitt 7](data_eda_detail.md#merkmale)): CH-Preis von D−1 zur gleichen Uhrzeit, CH-Tagesmittel von D−1 und dessen Abstand zu DE-LU, FR, IT-Nord und AT. Quelle: Energy-Charts. Das Training beginnt am 02.01. statt am 01.01., weil der Preis von D−1 am ersten Tag fehlt
- **Auswahl:** dieselben vier Konfigurationen und Fenster wie `gbm_quantile`, also 4 × 3 + 4 `window_mean` = 16 Kandidaten. Der Vergleich der beiden Modelle zeigt damit nur den Effekt der Day-Ahead-Preise. Gewählt wird der kleinste mittlere tägliche Pinball-Loss über alle Validierungstage
- **Neutraining:** täglich
- **Gewählt:** `window_mean`, Lernrate 0.05, 7 Blätter, mindestens 50 Werte pro Blatt, Rang 1 von 16. Dieselbe Konfiguration wie bei `gbm_quantile`

## 4. Ergebnisse

> Validierung 01.04. bis 31.08.2026, 152 Tage (der 24.06. fehlt, weil die Strahlungsprognose fehlt), tägliches Neutraining. `select` auf Commit `5081082` (`reports/gbm_day_ahead/select_scores.csv`). Die Werte von `gbm_quantile` stammen aus dessen gewählter Konfiguration auf denselben Tagen. Mittlerer täglicher Pinball-Loss in ct/kWh, tiefer ist besser. `compare` lief auf Commit `3c6f1cb` nur mit `gbm_quantile`, `gbm_day_ahead`, B2 und der Referenz (`reports/compare_issue64/`) und ergab dieselben Werte; der Vergleich aller Modelle ist nicht neu gerechnet.

| Modell | 2026-04 | 2026-05 | 2026-06 | 2026-07 | 2026-08 | alle | MAE P50 | Abdeckung |
|---|---|---|---|---|---|---|---|---|
| Referenz | 3.911 | 3.001 | 3.086 | 3.198 | 3.314 | 3.301 | 9.943 | 76.2 % |
| Baseline B2 | 3.704 | 2.972 | 3.064 | 3.167 | 3.337 | 3.248 | 9.793 | 76.9 % |
| `gbm_quantile` | 3.671 | 2.949 | 2.993 | 3.149 | 3.248 | **3.202** | **9.773** | 76.1 % |
| `gbm_day_ahead` | 3.670 | 3.067 | 2.991 | 3.203 | 3.250 | 3.237 | 9.934 | 75.4 % |

**Die Day-Ahead-Preise verbessern das Boosting nicht**
- Gegenüber `gbm_quantile` +0.035 (95 %: −0.029 bis +0.101), an 41 % der Tage besser. Das Intervall enthält die Null, ein klarer Nachteil ist also auch nicht belegt
- Gegenüber der Referenz −0.064 (−0.153 bis +0.022), gegenüber B2 −0.011 (−0.075 bis +0.057). Beide Intervalle enthalten die Null. Bei `gbm_quantile` liegen beide ganz darunter: −0.099 (−0.153 bis −0.044) und −0.046 (−0.069 bis −0.023)
- Bei gleichen Hyperparametern ist `B2_DA` in jedem Fenster schlechter als B2: `expanding` +0.022, `rolling_56d` +0.070 (+0.007 bis +0.145), `rolling_90d` +0.025, `window_mean` +0.035
- Der Rückstand liegt beim P50 (Pinball 4.967 gegenüber 4.887) und beim P10 (2.712 gegenüber 2.679). Beim P90 ist das Modell minimal besser (2.031 gegenüber 2.040)

**Der Rückstand entsteht im Mai und im Juli**
- April, Juni und August sind praktisch gleich wie bei `gbm_quantile`
- Der 3. und 4. Mai machen zusammen die Hälfte des gesamten Rückstands aus. Am 2. Mai fiel der CH-Preis bis auf −464 EUR/MWh. Dass der Preis des Vortags nach solchen Tagen in die Irre führt, ist eine nachträgliche **Vermutung**, nicht geprüft

**Auch alle Daten aus #37 zusammen helfen nicht (Obergrenze)**

> `python -m energy_price.exploration.entsoe_upper_bound`, dieselben Tage und Hyperparameter. Der Lauf nimmt an, dass Last-, Solar- und Windprognose um 11:00 bekannt sind. Das ist nicht belegt ([`data_eda_detail.md`, Abschnitt 7](data_eda_detail.md#7-last-erzeugung-und-day-ahead-preise-energy-charts-und-entso-e)), er ist deshalb kein Modellkandidat.

| Merkmale | Pinball | Differenz zu B2 [95 %] |
|---|---|---|
| B2 | **3.202** | – |
| B2 + Day-Ahead-Preise (`B2_DA`) | 3.237 | +0.035 [−0.029, +0.101] |
| B2 + Day-Ahead-Preise, Last, Solar und Wind (`B2_ENTSOE`) | 3.232 | +0.030 [−0.041, +0.107] |

- Last, Solar und Wind ändern gegenüber `B2_DA` nur −0.005 (−0.026 bis +0.019)
- Nicht geprüft: die Last ohne die Day-Ahead-Preise, und andere Modelle als das Boosting

## 5. Entscheid

**Vorschlag: nicht übernehmen**, weil `gbm_quantile` mit weniger Daten mindestens gleich gut ist. Den Entscheid trifft das Team in #64. Solange der Ordner besteht, rechnen `make compare` und `make final-test` das Modell mit.

**Test (#53), nur zur Information:** Im einmaligen Testlauf lief das Modell als „verworfen in #64“ mit. Pinball 2.842, Rang 2 von 10 Prognosen, gegenüber der Referenz −0.194 (95 %: −0.363 bis −0.039), gegenüber B2 −0.081 (−0.199 bis +0.030). Im Oktober, als das Preisniveau stark stieg, war es mit 3.006 deutlich besser als `gbm_quantile` (3.391). Das ändert den Entscheid nicht, weil er vor dem Test fiel und eine Auswahl auf dem Test dessen Zahl verzerren würde. Die Vermutung, dass Day-Ahead-Preise bei einem Preistrend helfen, steht in der [Testevaluierung](../05_test_evaluation.md#73-im-oktober-stieg-das-preisniveau) und braucht neue Daten.

## 6. Belege

- **Issue:** #64, Datenquelle #37
- **Code:** `src/energy_price/models/gbm_day_ahead/model.py`, `src/energy_price/exploration/entsoe_upper_bound.py`
- **Tests:** `tests/test_gbm_day_ahead.py`, `tests/test_entsoe_upper_bound.py`
- **Ergebnisse:** `reports/gbm_day_ahead/select_*` und `reports/entsoe_upper_bound/` (nicht versioniert), Grafiken in `docs/figures/gbm_day_ahead/`

```bash
make select MODEL=gbm_day_ahead
python -m energy_price.exploration.entsoe_upper_bound
```
