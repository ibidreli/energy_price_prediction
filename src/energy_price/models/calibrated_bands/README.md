# Kalibrierte Bänder

**Status:** Auswahl abgeschlossen (#51), Test offen (#53) · **Verantwortlich:** Luca Manna · **Issue:** #19 · **Ablauf:** [`docs/training_pipeline.md`](../../../../docs/training_pipeline.md)

## 1. Hypothese

Getrennte Korrekturen von P10 und P90 aus vergangenen Prognosefehlern heben die Coverage auf 78 bis 82 %. Der mittlere Pinball-Loss steigt gegenüber dem jeweiligen Basismodell höchstens um 1 %, P50 bleibt unverändert.

## 2. Herleitung

- **Ausgangspunkt:** Die Bänder der Baseline B2 und des Gradient Boosting waren zu schmal, nur rund 74 % der Preise lagen zwischen P10 und P90 statt 80 % ([Historie](#historie-alte-pipeline)). Ein verlässliches Band ist für den Use Case zentral, weil eine Bilanzgruppe damit ihr Risiko abschätzt
- **Erwarteter Vorteil:** Die Korrektur ist eine Hülle um ein bestehendes Modell. Sie verbessert die Bänder, ohne P50 und damit den MAE zu verändern, und lässt sich auf jedes Basismodell anwenden
- **Verworfene Alternative:** eine gemeinsame, symmetrische Verbreiterung beider Ränder. Fehler unter P10 und über P90 können unterschiedlich gross sein und werden deshalb getrennt korrigiert

## 3. Vorgehen

- **Modell:** Hülle `CalibratedQuantileModel` in `models/shared/calibration.py` um zwei Basen: `baseline_model:B2` und `gbm_quantile:gbm_quantile`, jeweils mit deren `CHOSEN`. Keine neuen Datenquellen
- **Korrektur:** einseitige Fehler `q10 - y` und `y - q90` im Fehlerfenster, je Rang `ceil((n+1)*0.9)`. P10 sinkt um den ersten Wert, P90 steigt um den zweiten, begrenzt an P50. Gruppen mit weniger als 20 Fehlern nutzen die gepoolte Korrektur
- **Zeitliche Trennung:**

```mermaid
flowchart LR
    T["Trainingszeilen bis D−2"] --> H["Basis prognostiziert die Fehlertage<br/>Fold für Fold, eigenes Fenster und REFIT_EVERY"]
    H --> K["Korrektur je Gruppe<br/>aus den letzten 28 oder 56 Fehlertagen"]
    T --> B["Basis neu trainiert<br/>Fit-Tag = letzter Trainingstag + 2"]
    B --> P["P10, P50, P90 für D"]
    K --> P
```

- Jede historische Basisprognose sieht nur Zeilen bis D−2 ihres Fold-Tags, erste nach 28 Tagen Daten. Keine Kalibrierungszeile liegt im Training ihres Prognosemodells. Wegen der Zeitabhängigkeit gibt es keine Garantie für 80 %, die Coverage wird je Monatsblock geprüft
- **Auswahl:** 2 Basen × 28 oder 56 Fehlertage × gepoolt, 6-Stunden-Blöcke oder 24 Stunden = 12 Kandidaten, plus je Basis die unkalibrierte Basis: **14 Kandidaten**, nur `expanding` (die Basis behält ihr eigenes Fenster), deshalb kein `window_mean`
- **Regel (`select_candidates`):** je Basis der kleinste mittlere tägliche Pinball-Loss unter den Kandidaten mit Coverage 78 bis 82 % und höchstens +1 % Loss gegenüber der unkalibrierten Basis, sonst der kleinste insgesamt. Ein verfehltes Kriterium steht in `select_selection.json` unter `chosen`
- **Gewählt:** `CHOSEN` mit vier Varianten (`calibrated_B2`, `raw_B2`, `calibrated_gbm_quantile`, `raw_gbm_quantile`). In #51 gewählt: beide Basen mit 56 Tagen gepoolt ([Ergebnisse](#4-ergebnisse-neue-pipeline))

## 4. Ergebnisse (neue Pipeline)

> Validierung 01.04. bis 31.08.2026, 152 Tage (der 24.06. fehlt für alle, Strahlungsprognose fehlt), tägliches Neutraining. `select` auf Commit `524c72f` (`reports/calibrated_bands/select_scores.csv`), `compare` auf `90aec86` (`reports/compare/validation_scores.csv`). Werte in ct/kWh, tiefer ist besser. Pinball = Mittel der täglichen Pinball-Loss, MAE von P50.

**Gewählt:** für beide Basen 56 Fehlertage, gepoolt (`global`). Beide erfüllen die Regel: Abdeckung 80.5 % (B2) und 80.3 % (Boosting), Pinball tiefer als die unkalibrierte Basis. Rang 1 (Boosting) und 7 (B2) von 14. Die Basen: B2 mit `rolling_90d`, `gbm_quantile` mit `window_mean`.

**Basis B2** (`calibrated_B2` gegen `raw_B2`)

| Block | Pinball kalibriert | Pinball roh | MAE P50 (beide) | Abdeckung kalibriert | Abdeckung roh | Referenz Pinball | Referenz MAE P50 |
|---|---|---|---|---|---|---|---|
| 2026-04 | 3.708 | 3.704 | 10.511 | 80.8 % | 76.1 % | 3.911 | 10.815 |
| 2026-05 | 3.000 | 2.972 | 9.009 | 84.7 % | 80.9 % | 3.001 | 9.176 |
| 2026-06 | 3.053 | 3.064 | 9.304 | 77.4 % | 78.0 % | 3.086 | 9.528 |
| 2026-07 | 3.155 | 3.167 | 9.716 | 78.7 % | 75.7 % | 3.198 | 9.802 |
| 2026-08 | 3.275 | 3.337 | 10.417 | 80.9 % | 74.0 % | 3.314 | 10.396 |
| **alle Tage** | **3.238** | 3.248 | 9.793 | 80.5 % | 76.9 % | 3.301 | 9.943 |

**Basis `gbm_quantile`** (`calibrated_gbm_quantile` gegen `raw_gbm_quantile`)

| Block | Pinball kalibriert | Pinball roh | MAE P50 (beide) | Abdeckung kalibriert | Abdeckung roh | Referenz Pinball | Referenz MAE P50 |
|---|---|---|---|---|---|---|---|
| 2026-04 | 3.661 | 3.671 | 10.540 | 80.6 % | 74.7 % | 3.911 | 10.815 |
| 2026-05 | 2.982 | 2.949 | 9.011 | 84.1 % | 79.3 % | 3.001 | 9.176 |
| 2026-06 | 2.983 | 2.993 | 9.292 | 79.2 % | 78.8 % | 3.086 | 9.528 |
| 2026-07 | 3.138 | 3.149 | 9.707 | 78.3 % | 74.8 % | 3.198 | 9.802 |
| 2026-08 | 3.188 | 3.248 | 10.310 | 79.4 % | 72.9 % | 3.314 | 10.396 |
| **alle Tage** | **3.190** | 3.202 | **9.773** | 80.3 % | 76.1 % | 3.301 | 9.943 |

**Vergleich (`compare`):** `calibrated_gbm_quantile` ist das beste Modell der Validierung: gegenüber der Referenz −0.111 (95 %: −0.172 bis −0.050), an 69.7 % der Tage besser, gegenüber B2 −0.058 (−0.092 bis −0.025). `calibrated_B2` gegenüber der Referenz −0.063 (−0.120 bis −0.006), gegenüber B2 −0.010 (−0.037 bis +0.011). `raw_B2` und `raw_gbm_quantile` ergeben exakt dieselben Werte wie B2 und `gbm_quantile`.

- **Hypothese auf der Validierung bestätigt:** Abdeckung über alle Tage im Ziel von 78 bis 82 %, P50 und MAE unverändert, Pinball sogar tiefer als die Basis
- **Je Monat nicht stabil:** im Mai zu breit (84.7 % und 84.1 %), im Juni bei B2 mit 77.4 % knapp darunter. Den grössten Gewinn bringt die Korrektur im August, wo die Basen auf 74.0 % und 72.9 % fallen

![Pinball-Loss nach Stunde](../../../../docs/figures/calibrated_bands/select_pinball_by_hour.png)

![Coverage nach Monat](../../../../docs/figures/calibrated_bands/select_coverage_by_month.png)

### Explainability (#65)

> `make explain` vom 13.12.2026 auf Commit `9142706` (sauberer Stand, Daten `d4727f315c1d`), 22 Minuten mit 12 Kernen. Ergebnisse in `reports/explain/` (nicht versioniert), `explain_run_info.json` mit Commit und Daten. Das finale Modell bleibt nach #64 unverändert, die Day-Ahead-Preise aus #37 brachten keinen Gewinn.

**Was erklärt wird:** das gelieferte Modell `calibrated_gbm_quantile`. Je Validierungstag das `window_mean` der Basis plus die Korrektur dieses Tages, identisch mit `CalibratedQuantileModel.predict` (Pinball ohne Mischen 3.190, wie in `compare`). Nur Validierungstage 01.04. bis 31.08.2026, 152 Tage, 14'592 Viertelstunden. Keine Zeile ab 01.09. wird gelesen.

**Wie:** `make explain` (`src/energy_price/evaluation/explain.py`). Die Rohspalten einer Gruppe werden gemeinsam über alle Validierungstage gemischt, jede Zeile bleibt bei ihrem Tagesmodell, 5 Wiederholungen. Gemessen wird der Anstieg des Pinball-Loss je Quantil. Über alle Tage statt innerhalb eines Tages gemischt, weil Wochenende und Feiertage innerhalb eines Tages konstant sind (Entscheid Luca, 13.12.2026).

| Gruppe | Spalten | P10 | P50 | P90 | Mittel |
|---|---|---|---|---|---|
| Strahlung (ECMWF) | `radiation`, `radiation_change` | **+0.768** (+28.7 %) | **+0.358** (+7.3 %) | **+0.166** (+8.3 %) | **+0.431** (+13.5 %) |
| Position in der Stunde | `position` | +0.117 (+4.4 %) | +0.336 (+6.9 %) | +0.030 (+1.5 %) | +0.161 (+5.0 %) |
| Tagtyp | `weekend`, `holiday_pv_share` | +0.228 (+8.5 %) | +0.035 (+0.7 %) | +0.044 (+2.2 %) | +0.102 (+3.2 %) |
| Uhrzeit | `hour` | +0.036 (+1.4 %) | +0.142 (+2.9 %) | +0.041 (+2.0 %) | +0.073 (+2.3 %) |

Werte in ct/kWh, in Klammern relativ zum Pinball ohne Mischen (P10 2.680, P50 4.887, P90 2.004, Mittel 3.190). Streuung über die Wiederholungen höchstens 0.018, die Reihenfolge ist stabil.

![Permutation Importance je Quantil](../../../../docs/figures/calibrated_bands/explain_importance.png)

![Partial Dependence der Strahlung](../../../../docs/figures/calibrated_bands/explain_radiation_pdp.png)

- **Strahlung trägt am meisten, vor allem das untere Band.** In der Partial Dependence (nur Tagesviertelstunden, `radiation_change` unverändert) fällt P10 von +2 ct/kWh bei wenig Sonne auf rund −17 ct/kWh ab etwa 550 W/m². P50 bleibt bis etwa 500 W/m² bei 13 ct/kWh und sinkt dann auf 7, P90 sinkt ab etwa 600 W/m² von 25 auf 17. **Passt zu H3:** Die Strahlung hängt deutlich mit dem Preis zusammen (Mittagsloch, negative Preise bei viel Sonne)
- **Position in der Stunde ist für P50 fast so wichtig wie die Strahlung** (+6.9 % gegen +7.3 %), für die Bänder kaum. **Passt zu H8:** Das Kippen der Bilanz innerhalb der Stunde verschiebt den mittleren Preis
- **Tagtyp wirkt fast nur auf P10** (+8.5 %). Vermutung: Am Wochenende und an Feiertagen ist die Last tiefer, negative Preise bei Sonne werden wahrscheinlicher
- **Uhrzeit allein trägt wenig.** Vermutung: Das Tagesprofil steckt zum grossen Teil schon in der Strahlung und in der Position
- **Day-Ahead-Preise sind nicht im Modell.** Ihren Beitrag zeigt der Vergleich in [`gbm_day_ahead`](../gbm_day_ahead/README.md) (#64): gleiche Hyperparameter und Tage, B2 plus Preise von D−1 ergibt +0.035 Pinball (95 %: −0.029 bis +0.101), also keinen Gewinn. Das Weglassen eines ganzen Blocks misst das direkter als das Mischen

**Vorbehalte:** gemessen wird, worauf sich das Modell stützt, nicht was den Preis verursacht. Korrelierte Gruppen teilen sich die Wirkung, die Werte addieren sich nicht. `hour` und `position` stecken auch in `trend_*` und in `radiation_change × position`, ihre Gruppen enthalten diese Wechselwirkungen. Beim Mischen der Strahlung bekommen auch Nachtviertelstunden Sonnenwerte, der Anstieg enthält also auch Zeilen ausserhalb der Daten.

## 5. Belege

- **Code:** `src/energy_price/models/calibrated_bands/model.py`, `src/energy_price/models/shared/calibration.py`
- **Tests:** `tests/test_calibrated_bands.py` prüft D−2-Grenzen innen und aussen, Fenster und Refit der Basis, unverändertes P50, Quantilordnung, kleine Gruppen und die Auswahl je Basis
- **Ergebnisse:** `reports/calibrated_bands/select_*` (nicht versioniert): `scores.csv` je Kandidat und Monatsblock mit Rang, `selection.json` mit `chosen` und `dropped_days`, `runtime.csv`, `forecasts.parquet`, `breakdowns.csv`. Grafiken in `docs/figures/calibrated_bands/select_*.png`. W&B-Gruppe `issue-19`
- **Cache:** `reports/calibrated_bands/cache/` speichert historische Basisprognosen. Der Schlüssel enthält Daten, Basisparameter, Fenster und Refit-Frequenz, Code- und Paketänderungen erzeugen einen neuen Namensraum

```bash
python -m energy_price.evaluation.experiment calibrated_bands select --days 2026-04-01 2026-04-03   # Probelauf
make select MODEL=calibrated_bands JOBS=1 TRACK=1   # 14 Kandidaten, Auswahl je Basis
# chosen aus select_selection.json als CHOSEN festhalten und committen, dann:
make compare
```

## Historie (alte Pipeline)

> Gewählt auf April und Mai, verglichen auf Juni bis August, wöchentlich neu trainiert, Fenster `expanding` oder 56 Tage. Juni bis August waren nicht mehr blind (#21). Ersetzt durch #36. Stand der Zahlen 10.11.2026, Issue und PR: #19, PR #24.

Äussere Fits wöchentlich, Fehlerhistorie aus eigenen wöchentlichen Prognosen ab 30. Januar mit mindestens 28 Tagen Training. **Tuning April und Mai**, 61 gemeinsame Tage:

| Variante | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Baseline B2 | 3.311 | 9.72 | 78.3 % | 25.8 |
| B2 kalibriert, 56 Tage, gepoolt | 3.327 | 9.72 | 83.5 % | 29.4 |
| Gradient Boosting | 3.309 | 9.79 | 76.4 % | 25.7 |
| **Boosting kalibriert, 56 Tage, 6-Stunden-Blöcke** | **3.318** | 9.79 | 81.8 % | 30.1 |

Gewählt: B2 mit 56 Tagen gepoolt (keine B2-Variante erfüllte beide Kriterien), Boosting mit 56 Tagen und 6-Stunden-Blöcken (beide Kriterien erfüllt).

**Test Juni bis August**, 91 Tage (8736 Viertelstunden, ohne 24. Juni), ct/kWh:

| Modell | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Referenz | 3.20 | 9.92 | 75.2 % | 26.3 |
| Baseline B2 | 3.23 | 9.81 | 73.6 % | 25.5 |
| B2 kalibriert | 3.17 | 9.81 | **77.7 %** | 26.2 |
| Gradient Boosting | 3.16 | **9.79** | 74.1 % | 24.8 |
| Boosting kalibriert | **3.13** | **9.79** | 77.4 % | 26.6 |

| Variante | Pinball gegenüber Basis | Coverage 78 bis 82 % | Loss höchstens +1 % | Beide erfüllt |
|---|---|---|---|---|
| B2 | −1.58 % | nein | ja | nein |
| Boosting | −1.20 % | nein | ja | nein |

| Coverage nach Monat | Juni | Juli | August |
|---|---|---|---|
| Baseline B2 | 79.6 % | 75.1 % | 66.5 % |
| B2 kalibriert | 78.9 % | 78.0 % | 76.3 % |
| Gradient Boosting | 78.4 % | 75.6 % | 68.5 % |
| Boosting kalibriert | 78.8 % | 77.0 % | 76.7 % |

- **Die Kalibrierung verbessert den Pinball-Loss:** gegenüber der Basis B2 −1.6 %, Boosting −1.2 %, gegenüber der Referenz −0.9 % und −2.4 %. P50 ist exakt identisch zum Basismodell
- **Das Coverage-Ziel wird knapp verfehlt:** im Tuning 83.5 % und 81.8 %, im Test 77.7 % und 77.4 %. Die Korrektur aus den Wochen davor überträgt sich nicht vollständig
- **Die Prognosequalität nimmt über den Sommer ab:** Ohne Kalibrierung fällt die Coverage auf 67 bis 69 % im August, mit Kalibrierung 76 bis 77 %. Der monatliche Pinball-Loss steigt bei B2 von 3.06 über 3.14 auf 3.32, bei Boosting von 3.02 über 3.14 auf 3.22
- **Entscheid:** Erfolgskriterium verfehlt, Ansatz weiterverfolgen. Beide Varianten verbessern den Pinball-Loss und stabilisieren die Coverage im August, verfehlen aber das vorab festgelegte Ziel von 78 bis 82 %. Der Holdout September und Oktober blieb gesperrt

![Coverage nach Monat](../../../../docs/figures/calibrated_bands/test_coverage_by_month.png)

![Pinball-Loss nach Stunde](../../../../docs/figures/calibrated_bands/test_pinball_by_hour.png)
