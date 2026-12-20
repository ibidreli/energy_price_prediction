# Testevaluierung September und Oktober 2026

Ein einziger Lauf `make final-test UNLOCK_TEST=1 TRACK=1` am 13.12.2026 von 23:00 bis 00:17 auf dem Freeze-Commit `90dd77a`. Das Protokoll steht in [`test_protocol.json`](test_protocol.json), die unveränderten Rohergebnisse in [`results/test_2026-09_10/`](results/test_2026-09_10/README.md). Alle Werte in ct/kWh, tiefer ist besser. Pinball ist das Mittel der täglichen Pinball-Loss über P10, P50 und P90 ([`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md)). Die Intervalle sind 95 %-Intervalle aus einem Block-Bootstrap über Tage (7-Tage-Blöcke, 5000 Wiederholungen). Eine Differenz unter 0 heisst, das Modell ist besser.

## Kurzfassung

- **Finales Modell:** `calibrated_bands/calibrated_gbm_quantile`, Gradient Boosting mit kalibrierten Bändern. Es wurde vor dem Lauf im Protokoll festgelegt und wird nach dem Test nicht mehr gewechselt.
- **Wie gut es ist:** Pinball **2.913**. Das ist **4.1 % besser als die Referenz** und gesichert, weil das Intervall ganz unter 0 liegt (−0.123, 95 %: −0.178 bis −0.045). An 77 % der Tage ist es besser.
- **Gegenüber der Baseline B2 ist es gleich gut** (−0.010, −0.024 bis +0.031). Der gesicherte Vorsprung aus der Validierung (−0.058) hat sich auf dem Test nicht bestätigt.
- **Das Band ist der Gewinn, nicht der Median:** Das Modell hat von allen zwölf Prognosen den kleinsten Pinball bei P10 und bei P90, aber einen schwächeren P50 als B2 (MAE 9.77 gegenüber 9.41).
- **Abdeckung 77.6 % statt 80 %:** Im September lagen 84 % der Preise im Band, im Oktober nur 71 %. Im Oktober lag jeder fünfte Preis über P90, weil das Preisniveau stark stieg.
- **Rang 4 von 10 verschiedenen Prognosen.** Zwei Kontextmodelle mit Information über das aktuelle Preisniveau waren besser, `quantile_lasso_d2` sogar gesichert. Wir wechseln trotzdem nicht ([7.4](#74-zwei-kontextmodelle-sind-besser-wir-wechseln-trotzdem-nicht)).

## 1. Was getestet wurde

| Punkt | Festlegung |
|---|---|
| Testperiode | 01.09. bis 31.10.2026, 61 Liefertage, 5'860 Viertelstunden (25.10. mit 100 wegen der Zeitumstellung) |
| Prognose | P10, P50 und P90 des Ausgleichsenergiepreises je Viertelstunde, ausgegeben an D−1 um 11:00 |
| Training | tägliches Walk-forward, je Liefertag neu trainiert mit Daten bis Ende D−2 ([Trainingspipeline](03_evaluation_and_pipeline.md#3-tägliches-walk-forward)) |
| Modelle | alle `CHOSEN` aus `model.py` (11 Varianten) und die Referenz, also 12 Prognosen auf denselben Viertelstunden |
| Primärmodell | `calibrated_bands/calibrated_gbm_quantile`, nur seine Zahl gilt als Schätzung für das gelieferte Modell |
| Kontext | alle übrigen; `gbm_day_ahead` ist in #64 verworfen und läuft nur zur Information |
| Kennzahlen | vor dem Lauf im Code festgelegt: Pinball, MAE P50, Abdeckung, Bandbreite, Differenz zu Referenz und B2 mit Intervall, je Monat und nach Uhrzeit, Tagtyp und Richtung |

Zwei Varianten sind identische Prognosen unter anderem Namen, nämlich `calibrated_bands/raw_B2` = `baseline_B2` und `calibrated_bands/raw_gbm_quantile` = `gbm_quantile`. Die Hülle `calibrated_bands` rechnet ihre Basis ohne Kalibrierung mit. Es gibt also 10 verschiedene Prognosen.

```mermaid
flowchart LR
    F["Freeze<br/>13.12., Commit 90dd77a"] --> P["Preflight<br/>23:00:37, grün"]
    P --> R["Protokoll geschrieben<br/>23:00:54"]
    R --> M["61 Tage × 12 Prognosen<br/>1'220 Fits"]
    M --> S["Scores, Vergleich<br/>00:15:30"]
    S --> W["W&B, Grafiken<br/>Ende 00:16:45"]
```

## 2. Ablauf und Integrität des Laufs

| Prüfpunkt | Beleg | Ergebnis |
|---|---|---|
| Code und `CHOSEN` vor dem Test eingefroren | `git_commit` im Protokoll = Freeze `90dd77a`, im [Issue](https://github.com/ibidreli/energy_price_prediction/issues/53#issuecomment-7674958312) vor dem Lauf notiert | erfüllt |
| Eingaben vollständig | Preflight um 23:00:37 grün: Preis, Richtungslabel und alle Merkmale von B1, B2, B2_DA und B3 an jedem Testtag | erfüllt |
| Protokoll vor jedem Score | `created_utc` 22:00:54 UTC (23:00:54 MEZ), erste Ergebnisdatei 00:15 | erfüllt |
| Kein Tag weggefallen | `dropped_days: []`, `n_days = 61` und 5'860 Viertelstunden für alle 12 | erfüllt |
| Datenstand festgehalten | SHA-256 je Quelle im Protokoll (Preise 46 Dateien, Wetter 304 Läufe, Regelzonenbilanz 3 Snapshots, Energy-Charts 130, verarbeitete Tabellen 5) und von `requirements.lock` | erfüllt |
| Genau ein Lauf | kein Absturz, kein Neustart, kein `test_protocol_attempt_1.json`. Ein zweiter Lauf bricht ab, solange `docs/test_protocol.json` existiert (Code, nicht erneut ausgeführt) | erfüllt |
| Nachvollziehbar | 12 W&B-Runs in `fhnw-cds1/energy-price-prediction`, Log `results/test_2026-09_10/run.log` | erfüllt |

**Hinweis zu `git_dirty: true`** in `test_run_info.json`. Das Protokoll wird absichtlich vor den Scores geschrieben. Während des Laufs lag es deshalb als neue, noch nicht committete Datei im Repo. Code und Daten entsprachen dem Freeze-Commit; das Protokoll wurde danach unverändert committet (`845e3bd`).

**Rechenzeit:** 76 Minuten Wanduhrzeit, 1'220 Fits, im Mittel 40.7 s je Fit (`test_runtime.csv`).

## 3. Das finale Modell und wie gut es ist

`calibrated_gbm_quantile` ist ein Gradient Boosting mit Quantil-Loss auf Kalender und Sonnenprognose (B2), gemittelt über drei Trainingsfenster (`window_mean`). Darüber liegt eine Kalibrierung. Sie verschiebt P10 und P90 um die Fehler der letzten 56 Tage bis D−2 und lässt P50 unverändert ([Abschnitt in `04_models.md`](04_models.md#kalibrierte-bänder)).

**Kennzahlen**

| | Pinball | P10 | P50 | P90 | MAE P50 | Abdeckung 80 % | unter P10 | über P90 | Breite |
|---|---|---|---|---|---|---|---|---|---|
| Sep + Okt | **2.913** | 2.085 | 4.884 | 1.777 | 9.769 | 77.6 % | 7.5 % | 14.9 % | 25.9 |
| September | 2.654 | 1.922 | 4.498 | 1.542 | 8.996 | 84.0 % | 7.5 % | 8.5 % | 27.2 |
| Oktober | 3.163 | 2.243 | 5.258 | 2.005 | 10.515 | 71.4 % | 7.6 % | 21.0 % | 24.7 |

Das Soll sind je 10 % unter P10 und über P90 und 80 % dazwischen. „unter P10“ und „über P90“ sind explorativ nach dem Test aus `test_forecasts.parquet` gerechnet, alle übrigen Werte stammen aus den vorab festgelegten Dateien.

**Vergleich mit den Massstäben**

| Vergleich | Periode | Differenz [95 %] | Skill | Tage besser |
|---|---|---|---|---|
| gegen Referenz | Sep + Okt | **−0.123 [−0.178, −0.045]** | 4.1 % | 77.0 % |
| gegen Referenz | September | −0.071 [−0.129, −0.001] | 2.6 % | |
| gegen Referenz | Oktober | −0.174 [−0.262, −0.073] | 5.2 % | |
| gegen B2 | Sep + Okt | −0.010 [−0.024, +0.031] | 0.3 % | 49.2 % |
| gegen B2 | September | −0.009 [−0.021, +0.034] | 0.3 % | |
| gegen B2 | Oktober | −0.011 [−0.043, +0.056] | 0.3 % | |

Die Monatsintervalle sind explorativ aus `test_daily_pinball.csv` mit derselben Funktion `block_bootstrap` gerechnet.

**Was die Zahlen heissen**

- **Das Modell schlägt die Referenz** in beiden Monaten gesichert, im Oktober deutlicher.
- **Es ist nicht besser als B2.** Beide Modelle liegen innerhalb von 0.01 ct/kWh, an etwa der Hälfte der Tage gewinnt das eine, an der anderen Hälfte das andere.
- **Bei den Bändern ist es die beste der zwölf Prognosen:** P10 2.085 und P90 1.777 sind die kleinsten Werte. Beim Median liegt es zurück (P50 4.884 gegenüber 4.707 bei B2 und 4.513 bei `quantile_lasso_d2`).
- **Die Hypothese der Kalibrierung** (Abdeckung 78 bis 82 %, Pinball höchstens 1 % schlechter als die Basis) ist zur Hälfte erfüllt. Die Abdeckung liegt mit 77.6 % knapp darunter, der Pinball ist 4.5 % besser als die Basis statt schlechter.

## 4. Alle zwölf Modelle

Sortiert nach Pinball, gleicher Rang bei identischen Prognosen. Δ = mittlere tägliche Differenz zum Massstab.

| Rang | Modell | Rolle | Pinball | MAE P50 | Abdeckung | Breite | Δ Referenz [95 %] | Δ B2 [95 %] | Tage besser als Referenz |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `quantile_lasso/quantile_lasso_d2` | Kontext | 2.814 | 9.025 | 76.6 % | 26.0 | −0.222 [−0.352, −0.109] | −0.109 [−0.187, −0.046] | 85.2 % |
| 2 | `gbm_day_ahead/gbm_day_ahead` | verworfen (#64), nur Information | 2.842 | 9.250 | 74.0 % | 24.5 | −0.194 [−0.363, −0.039] | −0.081 [−0.199, +0.030] | 70.5 % |
| 3 | `calibrated_bands/calibrated_B2` | Kontext | 2.884 | 9.413 | 78.4 % | 27.4 | −0.152 [−0.256, −0.038] | −0.039 [−0.074, +0.008] | 62.3 % |
| **4** | **`calibrated_bands/calibrated_gbm_quantile`** | **Primärmodell** | **2.913** | 9.769 | 77.6 % | 25.9 | **−0.123 [−0.178, −0.045]** | **−0.010 [−0.024, +0.031]** | 77.0 % |
| 5 | `baseline_B2` (= `baseline_model/B2`) | Massstab B2 | 2.923 | 9.413 | 75.3 % | 27.5 | −0.113 [−0.191, −0.039] | Massstab | 65.6 % |
| 5 | `calibrated_bands/raw_B2` | Kontext, = B2 | 2.923 | 9.413 | 75.3 % | 27.5 | −0.113 [−0.191, −0.039] | 0 | 65.6 % |
| 7 | `regime_mixture/regime_mixture` | Kontext | 2.979 | 9.636 | 72.4 % | 26.5 | −0.057 [−0.087, −0.018] | +0.057 [+0.002, +0.117] | 57.4 % |
| 8 | `reference` (letzte 56 Tage) | Massstab | 3.036 | 9.704 | 69.1 % | 26.5 | Massstab | +0.113 [+0.039, +0.191] | |
| 9 | `gbm_quantile/gbm_quantile` | Kontext | 3.050 | 9.769 | 65.1 % | 24.7 | +0.014 [−0.031, +0.069] | +0.128 [+0.041, +0.230] | 52.5 % |
| 9 | `calibrated_bands/raw_gbm_quantile` | Kontext, = `gbm_quantile` | 3.050 | 9.769 | 65.1 % | 24.7 | +0.014 [−0.031, +0.069] | +0.128 [+0.041, +0.230] | 52.5 % |
| 11 | `baseline_model/B1` | Kontext | 3.106 | 9.885 | 67.1 % | 26.8 | +0.070 [+0.020, +0.126] | +0.183 [+0.069, +0.306] | 36.1 % |
| 12 | `quantile_lasso/quantile_lasso` | Kontext | 3.406 | 10.752 | 55.7 % | 24.0 | +0.370 [+0.207, +0.541] | +0.484 [+0.258, +0.714] | 14.8 % |

**Je Monat** (`test_block_scores.csv`)

| Modell | Pinball Sep | Pinball Okt | Abdeckung Sep | Abdeckung Okt |
|---|---|---|---|---|
| `quantile_lasso_d2` | **2.618** | **3.004** | 81.6 % | 71.8 % |
| `gbm_day_ahead` | 2.673 | 3.006 | 76.4 % | 71.6 % |
| `calibrated_B2` | 2.668 | 3.093 | 85.5 % | 71.6 % |
| **`calibrated_gbm_quantile`** | **2.654** | **3.163** | 84.0 % | 71.4 % |
| B2, `raw_B2` | 2.663 | 3.174 | 82.1 % | 68.7 % |
| `regime_mixture` | 2.671 | 3.278 | 80.0 % | 65.0 % |
| Referenz | 2.725 | 3.337 | 76.9 % | 61.6 % |
| `gbm_quantile`, `raw_gbm_quantile` | 2.699 | 3.391 | 74.7 % | 55.9 % |
| `baseline_model/B1` | 2.743 | 3.458 | 75.7 % | 58.9 % |
| `quantile_lasso` | 2.909 | 3.888 | 63.7 % | 48.0 % |

- **Sieben der elf Modellvarianten schlagen die Referenz, alle sieben gesichert.** B1 (nur Kalender) und `quantile_lasso` (B2, `expanding`) sind gesichert schlechter, `gbm_quantile` ohne Kalibrierung ist gleich gut.
- **Im September liegt das Primärmodell auf Rang 2**, hinter `quantile_lasso_d2`. Der Rückstand entsteht im Oktober.
- **Im Oktober fällt die Abdeckung bei allen Modellen**, von 64 bis 86 % auf 48 bis 72 %.

## 5. Validierung gegen Test

Die Validierung stammt aus `make compare` auf 152 Tagen April bis August ([Trainingspipeline, Abschnitt 7](archive/evaluation_pipeline_detail.md#7-ergebnisse-auf-den-validierungsblöcken)), `gbm_day_ahead` aus `select` (#64). Der Test ist insgesamt leichter, weil die Preise weniger schwankten (Standardabweichung 12 bis 13 ct/kWh gegenüber 15 bis 19 im Sommer). Darum vergleichen wir den Skill zur Referenz derselben Periode, nicht den absoluten Pinball.

| Modell | Pinball Validierung | Rang | Skill Validierung | Pinball Test | Rang | Skill Test |
|---|---|---|---|---|---|---|
| **`calibrated_gbm_quantile`** | **3.190** | **1** | 3.4 % | **2.913** | **4** | 4.1 % |
| `gbm_quantile` | 3.202 | 2 | 3.0 % | 3.050 | 8 | −0.5 % |
| `gbm_day_ahead` | 3.237 | 3 | 1.9 % | 2.842 | 2 | 6.4 % |
| `calibrated_B2` | 3.238 | 4 | 1.9 % | 2.884 | 3 | 5.0 % |
| B2 | 3.248 | 5 | 1.6 % | 2.923 | 5 | 3.7 % |
| `regime_mixture` | 3.252 | 6 | 1.5 % | 2.979 | 6 | 1.9 % |
| `quantile_lasso` | 3.256 | 7 | 1.4 % | 3.406 | 10 | −12.2 % |
| `quantile_lasso_d2` | 3.264 | 8 | 1.1 % | 2.814 | 1 | 7.3 % |
| Referenz | 3.301 | 9 | 0 | 3.036 | 7 | 0 |
| `baseline_model/B1` | 3.309 | 10 | −0.2 % | 3.106 | 9 | −2.3 % |

- **Der Skill des Primärmodells hat gehalten:** 3.4 % auf der Validierung, 4.1 % auf dem Test.
- **Die Rangfolge hat nicht gehalten:** Die Rangkorrelation zwischen Validierung und Test ist nur 0.33 (Spearman, explorativ). Auf der Validierung lagen die Modelle eng beieinander (3.190 bis 3.309), dort war die Auswahl also fast Zufall.
- **Der Vorsprung auf B2 ist geschrumpft**, von −0.058 (gesichert) auf −0.010 (nicht gesichert). Das passt zur erwarteten Optimismus-Verzerrung, denn das Primärmodell war das beste von vielen Settings auf denselben Validierungstagen ([Einschränkungen](archive/evaluation_pipeline_detail.md#8-einschränkungen)).

## 6. Wo das Modell gewinnt und verliert

Vorab festgelegte Aufschlüsselungen aus `test_breakdowns.csv`.

![Pinball je Stunde im Test](figures/test/test_pinball_by_hour.png)

- **Tagsüber besser als die Referenz:** Von 8 bis 16 Uhr ist der Pinball um 0.2 bis 0.4 kleiner (z. B. 13 Uhr 3.99 gegenüber 4.35). Hier wirkt die Sonnenprognose.
- **Am späten Nachmittag schlechter als B2:** 16 bis 18 Uhr 3.61, 3.04 und 2.78 gegenüber 3.42, 2.83 und 2.57.
- **Nachts etwa gleich wie die Referenz.**

![Abdeckung je Monat im Test](figures/test/test_coverage_by_month.png)

| Aufschlüsselung | Wert | Viertelstunden | Pinball | MAE P50 | Abdeckung | Pinball Referenz |
|---|---|---|---|---|---|---|
| Richtung | long | 2'475 | 2.644 | 7.974 | 81.9 % | 2.671 |
| Richtung | short | 3'385 | 3.115 | 11.081 | 74.4 % | 3.308 |
| Tagtyp | Werktag | 3'936 | 2.885 | 9.749 | 77.8 % | 3.050 |
| Tagtyp | Wochenende | 1'636 | 3.017 | 9.894 | 75.5 % | 3.066 |
| Tagtyp | Feiertag | 288 | 2.762 | 9.329 | 87.2 % | 2.719 |

- **Short-Viertelstunden sind schwerer:** MAE 11.1 gegenüber 8.0. Die Richtung ist ein Label nach der Lieferung, das Modell sagt sie nicht vorher.
- **An Feiertagen** ist das Modell schlechter als die Referenz. Das sind aber nur 3 Tage.
- **Der schlechteste Tag ist der 25.10.** (Zeitumstellung, 100 Viertelstunden) mit Pinball 6.95. Die Preise reichten an diesem Tag von −33 bis +68 ct/kWh.

## 7. Reflexion

### 7.1 Hat das Modell gehalten, was die Validierung versprach?

Zum Teil.

- **Gehalten hat die Aussage gegenüber der Referenz.** Der Skill liegt mit 4.1 % sogar leicht über dem Wert der Validierung, und die Intervalle schliessen die Null in beiden Monaten aus.
- **Nicht gehalten hat der Vorsprung auf B2.** Für den Use Case heisst das, dass das gelieferte Modell gesichert besser ist als die einfache Prognose ohne Modell, aber nicht gesichert besser als eine lineare Quantilregression mit Kalender und Sonne.

### 7.2 Die Kalibrierung trägt das Ergebnis

| | Pinball | Abdeckung | Δ Referenz [95 %] |
|---|---|---|---|
| Boosting ohne Kalibrierung (`gbm_quantile`) | 3.050 | 65.1 % | +0.014 [−0.031, +0.069] |
| Boosting mit Kalibrierung (Primärmodell) | 2.913 | 77.6 % | −0.123 [−0.178, −0.045] |
| Differenz (explorativ) | −0.137 [−0.218, −0.048] | +12.5 Prozentpunkte | |

- **Ohne Kalibrierung schlägt das Boosting die Referenz auf dem Test nicht.** Auf der Validierung war es noch das zweitbeste Modell.
- **Die Kalibrierung lernt aus den Fehlern bis D−2** und passt die Bänder so laufend an. Im Oktober hob sie die Abdeckung von 55.9 % auf 71.4 %.
- **Auch auf B2 hilft sie** (−0.039, −0.074 bis +0.008), dort aber weniger.

### 7.3 Im Oktober stieg das Preisniveau

Explorativ nach dem Test, aus `data/processed/balance_prices.parquet`:

| Monat 2026 | Apr | Mai | Jun | Jul | Aug | **Sep** | **Okt** |
|---|---|---|---|---|---|---|---|
| Mittlerer Preis | 7.1 | 10.3 | 9.8 | 10.9 | 14.7 | **17.2** | **22.8** |
| Standardabweichung | 19.3 | 15.3 | 15.5 | 18.0 | 14.8 | 12.0 | 13.0 |

- **Seit Juni steigt der mittlere Preis jeden Monat**, im Oktober lag er rund 12 ct/kWh über dem Mittel der Validierung.
- **Die Bänder lagen deshalb zu tief:** 21 % der Oktoberpreise lagen über P90 (Soll 10 %), nur 7.6 % unter P10. Das Band wurde im Oktober sogar schmaler (24.7 gegenüber 27.2).
- **Vermutung, nicht geprüft:** Gewonnen haben im Oktober die beiden Modelle mit Information über das aktuelle Preisniveau, nämlich `quantile_lasso_d2` mit B3 (Preisniveau bis D−2) und `gbm_day_ahead` mit den Day-Ahead-Preisen von D−1, beide 3.00 gegenüber 3.16. Auf der Validierung halfen diese Merkmale nicht ([Reflexion](07_reflection.md#3-was-nicht-funktioniert-hat)), weil das Niveau dort kaum einen Trend hatte. Bei einem Trend tragen sie offenbar Information. Diese Erklärung ist nach dem Test entstanden und kann nur auf neuen Daten bestätigt werden.
- **Modelle mit langem Fenster leiden am meisten:** `quantile_lasso` (B2, `expanding`) fällt im Oktober auf 48 % Abdeckung.

### 7.4 Zwei Kontextmodelle sind besser, wir wechseln trotzdem nicht

Explorativ nach dem Test, Primärmodell minus Kontextmodell (`test_daily_pinball.csv`, `block_bootstrap`):

| Kontextmodell | Differenz [95 %] | Primärmodell besser an |
|---|---|---|
| `quantile_lasso_d2` | +0.099 [+0.040, +0.199] | 30 % der Tage |
| `gbm_day_ahead` | +0.071 [−0.031, +0.207] | 46 % der Tage |
| `calibrated_B2` | +0.029 [−0.016, +0.089] | 39 % der Tage |

Auf diesem Test ist `quantile_lasso_d2` gesichert besser als das Primärmodell. Wir halten trotzdem am Primärmodell fest:

1. **Vorab festgelegt:** Wer nach dem Test das beste Modell wählt, macht den Test wieder zur Auswahl. Die Zahl des Gewinners wäre dann zu optimistisch (Lago et al.: „overfitting the test dataset“).
2. **Viele Vergleiche:** Unter zehn Kontextmodellen ist eines mit einem gesicherten Vorsprung auch durch Zufall möglich. Die Intervalle sind nicht für Mehrfachvergleiche korrigiert.
3. **Nur ein Herbst:** `quantile_lasso_d2` war auf der Validierung Rang 8. Sein Vorsprung zeigt sich in 61 Tagen mit einem Preistrend, nicht über das ganze Jahr.

Ein Wechsel zu einem Modell mit Preisniveau ist ein neuer Kandidat. Er braucht eine neue, unberührte Testperiode ([Abschnitt 9](#9-entscheid-und-nächste-schritte)).

### 7.5 Was das für den Use Case heisst

- **Eine Bilanzgruppe kann sich auf das Band als grobe Risikoangabe stützen:** Etwa 78 von 100 Preisen lagen zwischen P10 und P90.
- **Das Band ist nicht symmetrisch verlässlich:** Hohe Preise über P90 kamen 15 % der Zeit vor statt 10 %, im Oktober 21 %. Wer short ist und Ausgleichsenergie bezieht, hätte das Risiko hoher Preise unterschätzt.
- **Der P50 allein ist kein guter Punktwert:** Hier ist das Modell schlechter als B2.

## 8. Einschränkungen

- **Kurz:** 61 Tage in einem Herbst. Lago et al. empfehlen mindestens ein Jahr (Abschn. 5.1). Die Intervalle sind breit, und andere Jahreszeiten sind nicht abgedeckt.
- **Testperiode mit Vorbehalt:** Die EDA hat TSI und Wetter aus September und Oktober betrachtet (H2, H3), nie Preise oder Prognosen ([`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md)).
- **Finale statt provisorische Preise:** Um 11:00 wären für vergangene Tage nur provisorische Preise bekannt gewesen. Gemessen wichen im September 10 von 2'880 und im Oktober 8 von 2'980 Werten ab, höchstens um 1.5 ct/kWh ([Datendoku im Archiv](archive/data_eda_detail.md#bekanntes-restrisiko-swissgrid-überschreibt-werte)). Der Effekt auf Kalibrierung, Referenz und B3 ist damit wohl klein, aber nicht gemessen.
- **Lernen auf dem Test bis D−2:** Kalibrierung, Referenz und Trainingsfenster nutzen Testpreise bis D−2. Das ist kein Leakage, sondern genau der Betrieb, denn diese Preise sind um 11:00 an D−1 publiziert.
- **Bestätigend sind nur zwei Vergleiche:** Primärmodell gegen Referenz und gegen B2. Alle anderen Differenzen und alle als explorativ markierten Zahlen sind beschreibend.
- **Rückblick, kein Betrieb:** Die Prognosen sind rückwirkend gerechnet, mit Wetterläufen aus dem Archiv ([`02_data_and_eda.md`](02_data_and_eda.md)).

## 9. Entscheid und nächste Schritte

- **Das finale Modell bleibt `calibrated_gbm_quantile`.** Die Zahl für den Bericht ist sein Testergebnis mit Pinball 2.913, 4.1 % besser als die Referenz (95 %: −0.178 bis −0.045), gleich gut wie B2 und mit einer Abdeckung von 77.6 %.
- **Nichts wird auf dem Test nachjustiert:** kein neues `CHOSEN`, keine neue Kalibrierung, kein zweiter Lauf.
- **Vorschlag für die Zeit nach #53 (Team entscheidet):** Merkmale zum aktuellen Preisniveau (B3, Day-Ahead-Preise) als neuen Kandidaten auf April bis Oktober auswählen und auf einer neuen, gesperrten Periode ab November 2026 testen. Erst dann wäre ein Wechsel begründet.

## 10. Belege

| Was | Wo |
|---|---|
| Protokoll (vor den Scores) | [`docs/test_protocol.json`](test_protocol.json), Commit `845e3bd` |
| Rohergebnisse, Prognosen, Log | [`docs/results/test_2026-09_10/`](results/test_2026-09_10/README.md) |
| Grafiken | `docs/figures/test/test_pinball_by_hour.png`, `test_coverage_by_month.png` |
| W&B | [Primärmodell](https://wandb.ai/fhnw-cds1/energy-price-prediction/runs/ifi1tm0r), [Referenz](https://wandb.ai/fhnw-cds1/energy-price-prediction/runs/xmrt3kny), [B2](https://wandb.ai/fhnw-cds1/energy-price-prediction/runs/wc1wd3ss), alle in `test_wandb_urls.json` |
| Code | `final_test` und `preflight` in `src/energy_price/evaluation/experiment.py`, Regeln in der [Trainingspipeline](archive/evaluation_pipeline_detail.md#der-eine-testlauf-53-vor-dem-lauf-festgelegt) |

Die explorativen Zahlen lassen sich aus den versionierten Dateien nachrechnen:

```python
import pandas as pd
from energy_price.evaluation.scores import block_bootstrap

root = "docs/results/test_2026-09_10"
daily = pd.read_csv(f"{root}/test_daily_pinball.csv", index_col=0, parse_dates=True)
primary = "calibrated_bands/calibrated_gbm_quantile"
diff = (daily[primary] - daily["quantile_lasso/quantile_lasso_d2"]).to_numpy()
print(diff.mean(), block_bootstrap(diff))            # +0.099 (+0.040, +0.199)

f = pd.read_parquet(f"{root}/test_forecasts.parquet")
p = f[f["model"] == primary]
print((p["aep_ct_kwh"] > p["q90"]).groupby(p["delivery_day"].dt.month).mean())   # 9: 0.085, 10: 0.210
```

## 11. Herleitung

| Entscheid | Begründung | Quelle |
|---|---|---|
| Primärmodell vor dem Test festgelegt, kein Wechsel | Eine Auswahl nach dem Test führt zu „overfitting the test dataset“, die Zahl des gewählten Modells wäre zu optimistisch | Lago et al. 5.7; Entscheid Luca 13.12.2026 |
| Test einmal, am Schluss, gesperrt | Der Test „does never overlap with the training or validation datasets“ und „is always selected as the last segment of the full dataset“ | Lago et al. 5.10 |
| Alle Modelle berichtet, auch die schwachen | Nur so ist sichtbar, wo das Primärmodell steht und ob ein anderes Modell besser war; verworfene Ansätze bleiben sichtbar | Projektregel |
| Tägliche Differenz mit Block-Bootstrap | Lago et al. vergleichen Modelle über die tägliche Loss-Differenz (DM-Test). Wir nutzen dieselbe Differenz mit einem Block-Bootstrap über Tage, weil aufeinanderfolgende Tage abhängig sind | Lago et al. 5.5; [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md) |
| Bestätigend gegen explorativ getrennt | Nur die vorab im Code festgelegten Vergleiche des Primärmodells sind ein Test; alles, was nach dem Blick auf die Ergebnisse entstand, ist als explorativ markiert | Entscheid Luca 13.12.2026 |
| Skill statt absolutem Pinball zwischen den Perioden | Validierung und Test sind verschieden schwer (andere Preisstreuung). Der Skill misst gegen die Referenz derselben Periode | eigene Begründung |

### Quellen

- J. Lago, G. Marcjasz, B. De Schutter, R. Weron (2021): *Forecasting day-ahead electricity prices: A review of state-of-the-art algorithms, best practices and an open-access benchmark.* Applied Energy 293, 116983. [doi:10.1016/j.apenergy.2021.116983](https://doi.org/10.1016/j.apenergy.2021.116983). Volltext gelesen.
