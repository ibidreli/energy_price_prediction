# Modelle: ausführliche Fassung

Frühere ausführliche Modelldoku mit Herleitung, Auswahl der Einstellungen und Ergebnissen je Monat. Die gültige Kurzfassung steht in [`04_models.md`](../04_models.md).

Jedes Modell liegt in `src/energy_price/models/<name>/model.py`. Ausgewählt und verglichen wird mit `make select MODEL=<name>` und `make compare`, beschrieben in der [Trainingspipeline](evaluation_pipeline_detail.md#trainingspipeline-tägliches-walk-forward). Welche Modelle übernommen wurden, steht im [Decision Log](../05_decision_log.md#5-modelle).

## Übersicht

| Modell | Bemerkung | Fenster |
|---|---|---|
| Referenz (letzte 56 Tage) | einfachste Prognose ohne Modell, Massstab für alle Modelle | 56 Tage, fest |
| [Baseline B1, B2](#baseline-lineare-quantilregression) | lineare Quantilregression mit Kalender und Sonne, erklärbar | `expanding`, 28, 56, 90 |
| [Gradient Boosting](#gradient-boosting-mit-quantil-loss) | findet Wechselwirkungen von Sonne, Uhrzeit und Saison selbst | `expanding`, 56, 90 |
| [Kalibrierte Bänder](#kalibrierte-bänder) | korrigiert zu schmale Bänder aus vergangenen Fehlern, auf B2 und Gradient Boosting | nur `expanding` |
| [Regime-Modell short/long](#regime-modell-shortlong) | schätzt zuerst die Richtung der Regelzone, dann den Preis je Richtung | `expanding`, 56, 90 |
| [Quantil-LASSO](#quantil-lasso-mit-daten-bis-d2) | prüft, ob Daten bis D−2 helfen | `expanding`, 56, 90 |
| [Bandit über die Modelle](#bandit-über-die-modelle-explorative-architekturprüfung) | wählt laufend ein Modell, geprüft und verworfen | keines |

---

## Baseline: lineare Quantilregression

**Entscheid:** B2 bleibt als zweiter Massstab neben der Referenz, B1 dient nur als Vergleich. Die Sonnenprognose bringt neue Information. Der Vorsprung auf die Referenz ist klein, das Modell aber einfach erklärbar.

**Feature-Set:** B1, B2

Die frühere ausführliche Doku liegt im [Archiv](baseline_model_detail.md).

### Hypothese

Kalendermerkmale und die Sonnenprognose bringen mehr als der Blick in die Vergangenheit, also die Referenz aus den Preisen derselben Uhrzeit der letzten 56 Tage.

### Herleitung

- **Ausgangspunkt aus der EDA:** Die Systembilanz kippt innerhalb jeder Stunde, die Position der Viertelstunde ist deshalb ein starkes Kalendermerkmal (H1, H8). Die Strahlungsprognose hängt mit dem Preisniveau zusammen, vor allem mittags (H3, H7). Feiertage drücken den Preis, gewichtet nach Solarleistung im Kanton (H6)
- **Warum Quantilregression:** Der Preis hat zwei typische Bereiche, short um 19 ct/kWh und long um 6 ct/kWh. Ein normales lineares Modell sagt einen Mittelwert dazwischen voraus, wo kaum echte Preise liegen. Die Quantilregression lernt für P10, P50 und P90 je eine eigene Gleichung
- **Warum linear:** erklärbar, jeder Koeffizient ist eine Verschiebung in ct/kWh. Lineare Modelle sind das übliche Vergleichsmodell für Strompreise (Lago et al. 2021)
- **Erwartung aus der Literatur:** Ausgleichspreise sind am Vortag kaum vorhersagbar (Klæboe et al. 2015), ein grosser Vorsprung ist deshalb nicht zu erwarten

### Vorgehen

- **Modell:** lineare Quantilregression (`models/shared/linear.py`) mit L1-Strafe `alpha`, eine Gleichung je Quantil
- **Features:** **B1** Uhrzeit, Position der Viertelstunde in der Stunde, Wochenende, Feiertage gewichtet nach PV-Leistung. **B2** zusätzlich PV-gewichtete Strahlung und ihre Änderung in der Stunde (ECMWF-Lauf D−2 18 UTC)
- **Auswahl:** `GRID` = B1 und B2 × `alpha` 0, 0.01, 0.1. Als einziges Modell auch mit `rolling_28d`, weil es sparsam ist ([Herleitung](evaluation_pipeline_detail.md#9-herleitung)): 6 Settings × 4 Fenster + 6 `window_mean` = **30 Kandidaten**, jeder mit 153 täglichen Ursprüngen
- **Neutraining:** täglich (`REFIT_EVERY` nicht gesetzt)
- **Gewählt:** `CHOSEN` hält die Varianten `B1` und `B2` fest, je der Kandidat des Feature-Sets mit dem kleinsten Wert in `select_scores.csv` (Block `all`). `B2` ist in `select` und `compare` aller anderen Modelle der Massstab. Seit #51: `B2` mit `rolling_90d`, `B1` mit `window_mean`, beide `alpha` 0

### Ergebnisse

> Validierung 01.04. bis 31.08.2026, 152 Tage (der 24.06. fehlt für alle, Strahlungsprognose fehlt), tägliches Neutraining. `select` auf Commit `4f73f8d` (`reports/baseline_model/select_scores.csv`), `compare` auf `90aec86` (`reports/compare/validation_scores.csv`). Werte in ct/kWh, tiefer ist besser. Pinball = Mittel der täglichen Pinball-Loss, MAE von P50.

**Gewählt** (Regel aus Abschnitt 3):

| Variante | Feature-Set | Fenster | `alpha` | Rang von 30 |
|---|---|---|---|---|
| `B2` | B2 | `rolling_90d` | 0 | 1 |
| `B1` | B1 | `window_mean` | 0 | 7 (bester B1) |

| Block | B2 Pinball | B2 MAE P50 | B1 Pinball | B1 MAE P50 | Referenz Pinball | Referenz MAE P50 |
|---|---|---|---|---|---|---|
| 2026-04 | 3.704 | 10.511 | 3.878 | 10.957 | 3.911 | 10.815 |
| 2026-05 | 2.972 | 9.009 | 2.981 | 9.142 | 3.001 | 9.176 |
| 2026-06 | 3.064 | 9.304 | 3.060 | 9.506 | 3.086 | 9.528 |
| 2026-07 | 3.167 | 9.716 | 3.178 | 9.778 | 3.198 | 9.802 |
| 2026-08 | 3.337 | 10.417 | 3.451 | 10.483 | 3.314 | 10.396 |
| **alle Tage** | **3.248** | **9.793** | 3.309 | 9.973 | 3.301 | 9.943 |

**Vergleich (`compare`):** B2 gegenüber der Referenz −0.053 (95 %: −0.105 bis +0.003), an 67.1 % der Tage besser, Abdeckung 76.9 %. B1 gegenüber der Referenz +0.008 (−0.044 bis +0.083), gegenüber B2 +0.061 (+0.012 bis +0.112). Die Sonne hilft also: B2 ist klar besser als B1, der Vorsprung auf die Referenz ist aber nicht gesichert (Intervall schliesst 0 knapp ein). B2 bleibt der Massstab für alle Modelle.

![Pinball-Loss pro Stunde](../figures/baseline_model/select_pinball_by_hour.png)

![Coverage pro Monat](../figures/baseline_model/select_coverage_by_month.png)

![Koeffizienten](../figures/baseline_model/select_coefficients.png)

---

## Gradient Boosting mit Quantil-Loss

**Entscheid:** Als Hauptmodell geführt. Es erkennt selbst, dass die Sonne je nach Uhrzeit und Saison anders wirkt, und schlägt die Referenz gesichert.

**Feature-Set:** B2

### Hypothese

Der Einfluss der Sonnenstrahlung auf den Preis hängt von Uhrzeit und Position innerhalb der Stunde ab. Gradient Boosting bildet diese nichtlinearen Zusammenhänge flexibler ab als die lineare Baseline B2 und schlägt die Referenz im Pinball-Loss.

### Herleitung

- **Ausgangspunkt aus der EDA:**
    - Die Sonne wirkt je nach Uhrzeit und Jahreszeit anders, das Mittagsloch des Preises gibt es erst ab April (H3, H7)
    - Die Richtung des Kippens innerhalb der Stunde hängt von der Uhrzeit ab (H8)
- **Erwarteter Vorteil:** Ein lineares Modell bildet solche Wechselwirkungen nur ab, wenn man sie von Hand vorgibt. Ein Baummodell findet sie selbst
- **Gleiche Features wie die Baseline:** Damit zeigt der Vergleich nur den Effekt der Modellform, nicht neuer Daten
- **Erklärbarkeit:** Die gruppierte Permutation Importance zeigt, wie stark das Modell auf Kalender, Feiertage und Strahlung angewiesen ist. Das wurde im Review verlangt

### Vorgehen

- **Modell:** `GradientBoostingQuantileModel` in `models/shared/boosting.py`, je ein `HistGradientBoostingRegressor(loss="quantile")` für P10, P50 und P90
    - `PerQuantileModel` übernimmt fehlende Werte, die Feature-Auswahl und sortierte Quantile
    - keine Standardisierung nötig, Early Stopping deaktiviert, damit keine zufällige interne Validierung stattfindet, Seed 0
- **Features:** exakt die **B2-Features** der Baseline: Uhrzeit, Position innerhalb der Stunde, Wochenende, PV-gewichteter Feiertagsanteil, Strahlungsprognose und Strahlungsänderung × Position. Keine Merkmale der Regelzonenbilanz
- **Auswahl:** vier Konfigurationen, alle mit 150 Iterationen und L2-Regularisierung 1.0

| Konfiguration | Lernrate | maximale Blätter | Mindestwerte pro Blatt |
|---|---|---|---|
| Ausgangspunkt | 0.05 | 7 | 50 |
| Höhere Lernrate | 0.10 | 7 | 50 |
| Grössere Bäume | 0.05 | 15 | 50 |
| Mehr Werte pro Blatt | 0.05 | 7 | 100 |

- **Kandidaten:** 4 Konfigurationen × 3 Fenster (`expanding`, `rolling_56d`, `rolling_90d`) + 4 `window_mean` = **16 Kandidaten**, jeder mit 153 täglichen Ursprüngen. Gewählt wird der kleinste mittlere tägliche Pinball-Loss über alle Validierungstage
- **Neutraining:** täglich (`REFIT_EVERY` nicht gesetzt). Dauert `select` länger als 8 h, entscheidet Luca über `REFIT_EVERY`
- **Importance:** `IMPORTANCE_GROUPS` (Kalender, Feiertage, Strahlung, je 5 Permutationen) für den gewählten Kandidaten, nur in den Folds nach dem jeweiligen Training. Für ein `window_mean` entfällt sie, weil es kein einzelnes Modell gibt
- **Gewählt:** in #51 `window_mean`, Lernrate 0.05, 7 Blätter, mindestens 50 Werte pro Blatt ([Ergebnisse](#ergebnisse-1))

### Ergebnisse

> Validierung 01.04. bis 31.08.2026, 152 Tage (der 24.06. fehlt für alle, Strahlungsprognose fehlt), tägliches Neutraining. `select` auf Commit `4f73f8d` (`reports/gbm_quantile/select_scores.csv`), `compare` auf `90aec86` (`reports/compare/validation_scores.csv`). Werte in ct/kWh, tiefer ist besser. Pinball = Mittel der täglichen Pinball-Loss, MAE von P50.

**Gewählt:** Ausgangskonfiguration (Lernrate 0.05, 7 Blätter, mindestens 50 Werte pro Blatt, 150 Iterationen, L2 1.0, Seed 0) mit `window_mean`, also das Mittel der Prognosen aus `expanding`, `rolling_56d` und `rolling_90d`. Rang 1 von 16.

| Block | Pinball | MAE P50 | Referenz Pinball | Referenz MAE P50 |
|---|---|---|---|---|
| 2026-04 | 3.671 | 10.540 | 3.911 | 10.815 |
| 2026-05 | 2.949 | 9.011 | 3.001 | 9.176 |
| 2026-06 | 2.993 | 9.292 | 3.086 | 9.528 |
| 2026-07 | 3.149 | 9.707 | 3.198 | 9.802 |
| 2026-08 | 3.248 | 10.310 | 3.314 | 10.396 |
| **alle Tage** | **3.202** | **9.773** | 3.301 | 9.943 |

**Vergleich (`compare`):** gegenüber der Referenz −0.099 (95 %: −0.152 bis −0.044), an 68.4 % der Tage besser. Gegenüber B2 −0.046 (−0.069 bis −0.023). Beide Intervalle liegen ganz unter 0. Die Abdeckung bleibt mit 76.1 % unter 80 %, im August 72.9 %. Die kalibrierte Variante in [`calibrated_bands`](#kalibrierte-bänder) ist mit 3.190 noch besser. Eine Permutation Importance gibt es nicht, weil `window_mean` kein einzelnes Modell ist.

![Pinball-Loss pro Stunde](../figures/gbm_quantile/select_pinball_by_hour.png)

![Coverage pro Monat](../figures/gbm_quantile/select_coverage_by_month.png)

„B2“ in diesen Grafiken ist B2 zum Zeitpunkt der Auswahl (`expanding`), das gewählte B2 ist jetzt `rolling_90d`.

---

## Kalibrierte Bänder

**Entscheid:** Das Gradient Boosting wird kalibriert verwendet. Die Bänder aller Modelle waren zu schmal. Die Kalibrierung verbreitert sie anhand vergangener Fehler und lässt P50 unverändert.

**Feature-Set:** wie das Basismodell

### Hypothese

Getrennte Korrekturen von P10 und P90 aus vergangenen Prognosefehlern heben die Coverage auf 78 bis 82 %. Der mittlere Pinball-Loss steigt gegenüber dem jeweiligen Basismodell höchstens um 1 %, P50 bleibt unverändert.

### Herleitung

- **Ausgangspunkt:** Die Bänder der Baseline B2 und des Gradient Boosting waren zu schmal, nur rund 74 % der Preise lagen zwischen P10 und P90 statt 80 % ([Historie](models_old_pipeline.md)). Ein verlässliches Band ist für den Use Case zentral, weil eine Bilanzgruppe damit ihr Risiko abschätzt
- **Erwarteter Vorteil:** Die Korrektur ist eine Hülle um ein bestehendes Modell. Sie verbessert die Bänder, ohne P50 und damit den MAE zu verändern, und lässt sich auf jedes Basismodell anwenden
- **Verworfene Alternative:** eine gemeinsame, symmetrische Verbreiterung beider Ränder. Fehler unter P10 und über P90 können unterschiedlich gross sein und werden deshalb getrennt korrigiert

### Vorgehen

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
- **Gewählt:** `CHOSEN` mit vier Varianten (`calibrated_B2`, `raw_B2`, `calibrated_gbm_quantile`, `raw_gbm_quantile`). In #51 gewählt: beide Basen mit 56 Tagen gepoolt ([Ergebnisse](#ergebnisse-2))

### Ergebnisse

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

![Pinball-Loss nach Stunde](../figures/calibrated_bands/select_pinball_by_hour.png)

![Coverage nach Monat](../figures/calibrated_bands/select_coverage_by_month.png)

---

## Regime-Modell short/long

**Entscheid:** Nicht übernommen. Die Richtung der Regelzone ist am Vortag um 11:00 kaum vorhersagbar, das Modell ist deshalb nicht besser als B2.

**Feature-Set:** B2

### Hypothese

Ein Modell, das zuerst schätzt, ob die Regelzone short oder long ist, und den Preis danach für beide Richtungen getrennt vorhersagt, schlägt die Referenz im Pinball-Loss.

### Herleitung

- **Ausgangspunkt aus der EDA:**
    - Der Preis besteht aus zwei Wolken, bei short meist um 19 ct/kWh (Preis A), bei long um 6 ct/kWh mit negativen Ausreissern (Preis B)
    - Die Baseline landet mit ihrem Median dazwischen, wo kaum echte Preise liegen
    - Die Richtung hängt von Stunde und Position in der Stunde ab (H8), sie sollte sich also teilweise schätzen lassen
- **Aus dem Review:** Der Sprung des Preises bei unterdeckter Regelzone wurde als zentraler Punkt genannt
- **Zusatznutzen:** Die geschätzte Wahrscheinlichkeit für short zeigt, ob eine Bilanzgruppe bei einer Abweichung zahlt oder vergütet wird
- **Verworfene Alternative:** ein einzelnes Modell ohne Trennung, wie die Baseline. Es mittelt die beiden Situationen

### Vorgehen

- **Modell in drei Schritten:**
    1. **Richtung:** logistische Regression für P(short) pro Viertelstunde. Das Label `short` (TSI < 0) ist wie der Preis nur Trainingsziel bis D−2, nie Feature
    2. **Preis je Richtung:** lineare Quantilregression wie in der Baseline, getrennt auf den short- und den long-Viertelstunden, für 13 Quantile von 2 % bis 98 %
    3. **Mischung:** $F(x) = p \, F_{\text{short}}(x) + (1-p) \, F_{\text{long}}(x)$. P10, P50 und P90 sind die Werte, bei denen $F$ 0.1, 0.5 und 0.9 erreicht
- **Features:** B1 (Kalender) oder B2 (Kalender plus Sonne) für beide Teile, wie die Baseline. Zusätzlich liefert das Modell `p_short`
- **Auswahl:** `GRID` = B1 und B2 (logistisch C = 1, ohne L1-Strafe), je mit `expanding`, `rolling_56d`, `rolling_90d`: 2 × 3 + 2 `window_mean` = **8 Kandidaten**, jeder mit 153 täglichen Ursprüngen. Gewählt wird der kleinste mittlere tägliche Pinball-Loss über alle Validierungstage
- **Neutraining:** täglich (`REFIT_EVERY` nicht gesetzt). Je Fit 27 Schätzungen (1 logistisch, 26 Quantilregressionen). Dauert `select` länger als 8 h, entscheidet Luca über `REFIT_EVERY`
- **Gewählt:** in #51 B2 mit `window_mean` (Variante `regime_mixture`, [Ergebnisse](#ergebnisse-3))

**Wert der Richtung:** `diagnostics.py` behält die Preisteile des `select`-Laufs und tauscht nur $p$ aus: konstant, Anteil je Viertelstunde, Modell, bekannte Richtung (Schranke, am Vortag nicht verfügbar). Nur Validierungstage, keine Auswahl. Braucht ein einzelnes Fenster in `CHOSEN`, kein `window_mean`.

### Ergebnisse

> Validierung 01.04. bis 31.08.2026, 152 Tage (der 24.06. fehlt für alle, Strahlungsprognose fehlt), tägliches Neutraining. `select` auf Commit `4f73f8d` (`reports/regime_mixture/select_scores.csv`), `compare` auf `90aec86` (`reports/compare/validation_scores.csv`). Werte in ct/kWh, tiefer ist besser. Pinball = Mittel der täglichen Pinball-Loss, MAE von P50.

**Gewählt:** B2 mit `window_mean`, also das Mittel der Prognosen aus `expanding`, `rolling_56d` und `rolling_90d`. Rang 1 von 8.

| Block | Pinball | MAE P50 | Referenz Pinball | Referenz MAE P50 |
|---|---|---|---|---|
| 2026-04 | 3.714 | 10.534 | 3.911 | 10.815 |
| 2026-05 | 2.978 | 9.050 | 3.001 | 9.176 |
| 2026-06 | 3.038 | 9.251 | 3.086 | 9.528 |
| 2026-07 | 3.145 | 9.677 | 3.198 | 9.802 |
| 2026-08 | 3.387 | 10.558 | 3.314 | 10.396 |
| **alle Tage** | **3.252** | **9.817** | 3.301 | 9.943 |

**Vergleich (`compare`):** gegenüber der Referenz −0.049 (95 %: −0.108 bis +0.025), an 64.5 % der Tage besser. Gegenüber B2 +0.004 (−0.017 bis +0.032). Beide Intervalle schliessen 0 ein, das Modell ist also nicht gesichert besser als B2 oder die Referenz. Abdeckung 77.8 %. Die Diagnose zum Wert der Richtung gibt es für die Validierung nicht: `diagnostics.py` braucht ein einzelnes Fenster und bricht bei `window_mean` ab.

![Pinball-Loss pro Stunde](../figures/regime_mixture/select_pinball_by_hour.png)

![Coverage pro Monat](../figures/regime_mixture/select_coverage_by_month.png)

„B2“ in diesen Grafiken ist B2 zum Zeitpunkt der Auswahl (`expanding`), das gewählte B2 ist jetzt `rolling_90d`.

---

## Quantil-LASSO mit Daten bis D−2

**Entscheid:** Nicht übernommen. Preisniveau und Systembilanz der Vortage verbessern die Prognose nicht, deshalb bauen wir auch kein Sequenzmodell.

**Feature-Set:** B2 bis B4

### Hypothese

Ein Quantil-LASSO mit Preisniveau und Systembilanz bis D−2 hat einen tieferen Pinball Loss als dasselbe Modell nur mit den `B2`-Merkmalen und schlägt die Referenz. Das Tagesniveau des Preises hält sich über zwei Tage (Autokorrelation des Tagesniveaus nach 2 Tagen 0.36, gemessen auf Januar bis Mai), was den bisherigen Modellen mit Kalender und Wetter entgeht. Die L1-Strafe soll dabei nur die Merkmale behalten, die tragen, und bei rund 150 Trainingstagen eine Überanpassung verhindern. Die Frage dahinter: Helfen Preise und Systembilanz bis D−2 der Prognose überhaupt? Ein negatives Ergebnis ist gültig und spricht auch gegen ein Sequenzmodell wie ein LSTM. Erwartet wurde wenig: Das Tagesniveau erklärt grob geschätzt knapp 2 % der Varianz.

### Modell und Features

`LinearQuantileModel` aus `models/shared/linear.py`, dasselbe Modell wie die Baseline: eine lineare Quantilregression je Quantil mit L1-Strafe `alpha` (HiGHS, ohne Zufall) auf standardisierten Merkmalen. Ein Modell gilt für alle Viertelstunden zusammen, denn ein LEAR-Modell je Viertelstunde hätte bei rund 150 Trainingstagen nur rund 150 Zeilen.

| Set | Inhalt |
|---|---|
| `B2` | Stunde, Verlauf innerhalb der Stunde, Wochenende, PV-gewichteter Feiertagsanteil, Strahlung und Strahlungsänderung × Position |
| `B3` | `B2` plus Preisniveau: Tagesmittel an D−2, Mittel der letzten 7 Tage bis D−2, P10, P50 und P90 derselben Viertelstunde über 56 Tage bis D−2 |
| `B4` | `B3` plus Systembilanz und Bewölkung: mittlere TSI und Anteil short an D−2, Richtung zur gleichen Uhrzeit an D−2 und D−7, Bewölkung aus dem Lauf D−2 18 UTC |

Alle Merkmale von `B3` und `B4` sind um D−1 11:00 bekannt (`known_at_issue()`, [Regel gegen Data Leakage](data_eda_detail.md#1-die-regel-gegen-data-leakage)). Die Quantile über 56 Tage brauchen mindestens 28 Tage Historie, deshalb beginnt das Training von `B3` und `B4` am 30.01. statt am 01.01. ([Mindesthistorie](data_eda_detail.md#mindesthistorie-der-preis--und-bilanzmerkmale)). Beim ersten Ursprung (01.04.) sind das 60 statt 89 Tage.

### Auswahl

- **Kandidaten:** `GRID` = `feature_set` `B2`, `B3`, `B4` × `alpha` 0.001, 0.003, 0.01, 0.03 (feiner als bei der Baseline), je mit `expanding`, `rolling_56d`, `rolling_90d`: 12 × 3 + 12 `window_mean` = **48 Kandidaten**, jeder mit 153 täglichen Ursprüngen und täglichem Neutraining
- **Gewählt:** zwei Varianten, weil #27 fragt, ob Daten bis D−2 helfen: `quantile_lasso` (bester Kandidat insgesamt) und `quantile_lasso_d2` (bester mit `B3` oder `B4`). In #51 gewählt: `B2`, `alpha` 0.001, `expanding` und `B3`, `alpha` 0.01, `rolling_90d` ([Ergebnisse](#ergebnisse-4))
- **Diagnose:** `diagnostics.py` vergleicht auf denselben Viertelstunden der Validierungstage mit Referenz, Baseline B2, `gbm_quantile` und `B2` ab 30.01. (Block-Bootstrap der täglichen Differenz) und zählt, wie oft ein Merkmal einen Koeffizienten behält. `--candidates best`: bester Kandidat je Feature-Set, `--candidates chosen`: `CHOSEN`. Nichts wird ausgewählt

### Ergebnisse

> Validierung 01.04. bis 31.08.2026, 152 Tage (der 24.06. fehlt für alle, Strahlungsprognose fehlt), tägliches Neutraining. `select` auf Commit `4f73f8d` (`reports/quantile_lasso/select_scores.csv`), `compare` auf `90aec86` (`reports/compare/validation_scores.csv`). Werte in ct/kWh, tiefer ist besser. Pinball = Mittel der täglichen Pinball-Loss, MAE von P50.

| Variante | Setting | Rang von 48 |
|---|---|---|
| `quantile_lasso` | `B2`, `alpha` 0.001, `expanding` | 1 |
| `quantile_lasso_d2` | `B3`, `alpha` 0.01, `rolling_90d` | 4 (bester mit `B3` oder `B4`) |

| Block | `quantile_lasso` Pinball | `quantile_lasso` MAE P50 | `quantile_lasso_d2` Pinball | `quantile_lasso_d2` MAE P50 | Referenz Pinball | Referenz MAE P50 |
|---|---|---|---|---|---|---|
| 2026-04 | 3.713 | 10.502 | 3.792 | 10.689 | 3.911 | 10.815 |
| 2026-05 | 2.937 | 9.027 | 2.981 | 9.121 | 3.001 | 9.176 |
| 2026-06 | 3.055 | 9.281 | 3.084 | 9.460 | 3.086 | 9.528 |
| 2026-07 | 3.152 | 9.654 | 3.185 | 9.819 | 3.198 | 9.802 |
| 2026-08 | 3.423 | 10.422 | 3.285 | 10.307 | 3.314 | 10.396 |
| **alle Tage** | **3.256** | **9.779** | 3.264 | 9.879 | 3.301 | 9.943 |

**Vergleich (`compare`):** `quantile_lasso` gegenüber der Referenz −0.045 (95 %: −0.098 bis +0.019), gegenüber B2 +0.008 (−0.018 bis +0.045). `quantile_lasso_d2` gegenüber der Referenz −0.037 (−0.090 bis +0.014), gegenüber B2 +0.016 (−0.022 bis +0.049). Alle Intervalle schliessen 0 ein: Keine Variante ist gesichert besser als Referenz oder B2.

**Antwort auf #27:** Auf der Validierung helfen Daten bis D−2 nicht, denn die beste Variante mit `B3` oder `B4` (`quantile_lasso_d2`) hat einen höheren Pinball (3.264 statt 3.256) und MAE (9.879 statt 9.779) als `quantile_lasso` mit `B2` und liegt gegenüber B2 mit +0.016 (−0.022 bis +0.049) zurück.

![Pinball-Loss pro Stunde](../figures/quantile_lasso/select_pinball_by_hour.png)

![Coverage pro Monat](../figures/quantile_lasso/select_coverage_by_month.png)

„B2“ in diesen Grafiken ist B2 zum Zeitpunkt der Auswahl (`expanding`), das gewählte B2 ist jetzt `rolling_90d`.

---

## Bandit über die Modelle: explorative Architekturprüfung

**Entscheid:** Nicht weiterverfolgt. Die Modelle unterscheiden sich zu wenig, um aus einer laufenden Auswahl einen Vorteil zu ziehen.

**Feature-Set:** Prognosen bestehender Modelle

Lesbarer Einstieg: [`notebooks/02_bandit_architektur.ipynb`](../../notebooks/02_bandit_architektur.ipynb). Die Testperiode (September und Oktober) wurde nie verwendet.
