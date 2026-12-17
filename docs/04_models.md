# Modelle

Jedes Modell liegt in `src/energy_price/models/<name>/model.py`, mit den getesteten Einstellungen in `GRID` und den gewählten in `CHOSEN`. Wie ausgewählt und verglichen wird, steht in [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md). Die Begründung der Entscheide steht im [Decision Log](06_decision_log.md#5-modelle).

## Übersicht

| Ansatz | Art | Code | Idee | Entscheid |
|---|---|---|---|---|
| Referenz | Referenz | `shared/reference.py` | Preise derselben Viertelstunde der letzten 56 Tage, ohne Modell | Massstab |
| [Baseline](#baseline) | Modell | `baseline_model` | lineare Quantilregression mit Kalender und Sonne | zweiter Massstab |
| [Gradient Boosting](#gradient-boosting) | Modell | `gbm_quantile` | findet Wechselwirkungen von Sonne, Uhrzeit und Saison selbst | Hauptmodell |
| [Kalibrierte Bänder](#kalibrierte-bänder) | Zusatz | `calibrated_bands` | passt P10 und P90 eines bestehenden Modells an, damit das Band 80 % erreicht | übernommen, mit Gradient Boosting das finale Modell |
| [Regime-Modell short/long](#regime-modell-shortlong) | Modell | `regime_mixture` | schätzt zuerst die Richtung der Regelzone, dann den Preis | verworfen |
| [Quantil-LASSO](#quantil-lasso) | Modell | `quantile_lasso` | prüft, ob Daten der Vortage helfen | verworfen |
| [Gradient Boosting mit Day-Ahead-Preisen](#gradient-boosting-mit-day-ahead-preisen) | Modell | `gbm_day_ahead` | prüft, ob die Day-Ahead-Preise von D−1 helfen | verworfen |
| [Bandit über die Modelle](#bandit-über-die-modelle) | Architektur | `exploration/bandit` | wählt laufend eines der bestehenden Modelle | verworfen |
| [Modellwahl pro Tageszeit](#modellwahl-pro-tageszeit) | Architektur | `time_router` | ordnet jeder Tageszeit eines der bestehenden Modelle zu | verworfen |

Ein Zusatz verändert die Prognose eines bestehenden Modells, eine Architektur wählt zwischen bestehenden Modellen. Beides ist kein eigenes Modell.

## Ergebnisse im Vergleich

Validierung April bis August 2026, 152 Tage, alle Modelle auf denselben Viertelstunden. Die letzte Spalte zeigt den einmaligen Test auf September und Oktober 2026, 61 Tage. Pinball-Loss und MAE in ct/kWh, tiefer ist besser. Die Abdeckung des Bands von P10 bis P90 soll 80 % betragen.

| Modell | Pinball-Loss | MAE von P50 | Abdeckung | Gegenüber der Referenz | Pinball-Loss im Test |
|---|---|---|---|---|---|
| Referenz | 3.301 | 9.943 | 76.2 % | Massstab | 3.036 |
| Baseline B1 | 3.309 | 9.973 | 77.1 % | nicht besser | 3.106 |
| Baseline B2 | 3.248 | 9.793 | 76.9 % | besser, nicht gesichert | 2.923 |
| Gradient Boosting | 3.202 | 9.773 | 76.1 % | besser, gesichert | 3.050 |
| Gradient Boosting, kalibriert | **3.190** | **9.773** | 80.3 % | besser, gesichert | 2.913 |
| Baseline B2, kalibriert | 3.238 | 9.793 | 80.5 % | besser, gesichert | 2.884 |
| Regime-Modell | 3.252 | 9.817 | 77.8 % | besser, nicht gesichert | 2.979 |
| Quantil-LASSO mit B2 | 3.256 | 9.779 | 76.3 % | besser, nicht gesichert | 3.406 |
| Quantil-LASSO mit Daten der Vortage | 3.264 | 9.879 | 78.2 % | besser, nicht gesichert | **2.814** |
| Gradient Boosting mit Day-Ahead-Preisen | 3.237 | 9.934 | 75.4 % | besser, nicht gesichert | 2.842 |

- „Gesichert“ heisst, dass das 95-%-Intervall des mittleren Unterschieds pro Tag gegenüber der Referenz ganz unter 0 liegt (Block-Bootstrap mit Blöcken von 7 Tagen). Ein Zufall ist damit unwahrscheinlich, aber nicht ausgeschlossen
- Die Zahlen der Validierung sind leicht optimistisch, weil jede Einstellung auf denselben Tagen gewählt wurde
- Im Test liegt der Pinball-Loss bei allen Modellen tiefer, weil die Preise im Herbst weniger schwankten. Vergleichbar ist nur der Abstand zur Referenz derselben Periode, siehe [Test](#test-auf-september-und-oktober)
- Die Zeile zum Gradient Boosting mit Day-Ahead-Preisen stammt aus dem Auswahllauf dieses Modells auf denselben Tagen. Der Vergleich aller Modelle wurde dafür nicht neu gerechnet

## Test auf September und Oktober

**Entscheid:** Das finale Modell bleibt das kalibrierte Gradient Boosting.

Im einmaligen Test auf September und Oktober 2026 ist es 4.1 % besser als die Referenz (gesichert) und gleich gut wie B2. Die vollständige Auswertung steht in [`05_test_evaluation.md`](05_test_evaluation.md).

## Explainability des finalen Modells

Worauf sich das gelieferte Modell [`calibrated_gbm_quantile`](#kalibrierte-bänder) stützt und ob das zur EDA passt (#65). `make explain` vom 13.12.2026 auf Commit `9142706` (sauberer Stand, Daten `d4727f315c1d`), 22 Minuten mit 12 Kernen. Ergebnisse in `reports/explain/` (nicht versioniert), `explain_run_info.json` mit Commit und Daten. Das finale Modell bleibt nach #64 unverändert, die Day-Ahead-Preise aus #37 brachten keinen Gewinn.

### Was erklärt wird

- **Modell:** `calibrated_gbm_quantile`. Je Validierungstag das `window_mean` der Basis [`gbm_quantile`](#gradient-boosting) (Mittel aus `expanding`, `rolling_56d` und `rolling_90d`) plus die Korrektur von P10 und P90 dieses Tages. Identisch mit `CalibratedQuantileModel.predict`, Pinball ohne Mischen 3.190 wie in `compare`
- **Daten:** nur Validierungstage 01.04. bis 31.08.2026, 152 Tage, 14'592 Viertelstunden. Keine Zeile ab 01.09. wird gelesen, die Testperiode folgt erst mit #53
- **Nicht Teil:** SHAP, Testperiode, Änderungen am Modell

### Vorgehen

- **Permutation Importance je Quantil:** Die Rohspalten einer Gruppe werden gemeinsam gemischt, 5 Wiederholungen. Gemessen wird der Anstieg des Pinball-Loss von P10, P50 und P90 sowie ihres Mittels
- **Gemischt über alle Validierungstage:** Jede Zeile bleibt bei ihrem Tagesmodell, die gemischten Werte stammen aber aus allen 152 Tagen. Innerhalb eines Tages wären Wochenende und Feiertage konstant und hätten nie eine Wirkung (Entscheid Luca, 13.12.2026)
- **Gruppen nach den Merkmalsblöcken von B2:** Die Position in der Stunde ist von der Uhrzeit getrennt, damit H8 prüfbar ist
- **Partial Dependence der Strahlung:** nur Tagesviertelstunden (`radiation > 0`), Raster vom 5. bis 95. Perzentil, `radiation_change` bleibt unverändert, gemittelt über alle Tagesmodelle

### Ergebnisse

| Gruppe | Spalten | P10 | P50 | P90 | Mittel |
|---|---|---|---|---|---|
| Strahlung (ECMWF) | `radiation`, `radiation_change` | **+0.768** (+28.7 %) | **+0.358** (+7.3 %) | **+0.166** (+8.3 %) | **+0.431** (+13.5 %) |
| Position in der Stunde | `position` | +0.117 (+4.4 %) | +0.336 (+6.9 %) | +0.030 (+1.5 %) | +0.161 (+5.0 %) |
| Tagtyp | `weekend`, `holiday_pv_share` | +0.228 (+8.5 %) | +0.035 (+0.7 %) | +0.044 (+2.2 %) | +0.102 (+3.2 %) |
| Uhrzeit | `hour` | +0.036 (+1.4 %) | +0.142 (+2.9 %) | +0.041 (+2.0 %) | +0.073 (+2.3 %) |

Werte in ct/kWh, in Klammern relativ zum Pinball ohne Mischen (P10 2.680, P50 4.887, P90 2.004, Mittel 3.190). Streuung über die Wiederholungen höchstens 0.018, die Reihenfolge ist stabil.

![Permutation Importance je Quantil](figures/calibrated_bands/explain_importance.png)

![Partial Dependence der Strahlung](figures/calibrated_bands/explain_radiation_pdp.png)

- **Strahlung trägt am meisten, vor allem das untere Band.** In der Partial Dependence fällt P10 von +2 ct/kWh bei wenig Sonne auf rund −17 ct/kWh ab etwa 550 W/m². P50 bleibt bis etwa 500 W/m² bei 13 ct/kWh und sinkt dann auf 7, P90 sinkt ab etwa 600 W/m² von 25 auf 17. **Passt zu H3** ([`02_data_and_eda.md`](02_data_and_eda.md#54-sonne-und-preis)). Die Strahlung hängt deutlich mit dem Preis zusammen (Mittagsloch, negative Preise bei viel Sonne)
- **Position in der Stunde ist für P50 fast so wichtig wie die Strahlung** (+6.9 % gegen +7.3 %), für die Bänder kaum. **Passt zu H8.** Das Kippen der Bilanz innerhalb der Stunde verschiebt den mittleren Preis
- **Tagtyp wirkt fast nur auf P10** (+8.5 %). Vermutlich ist am Wochenende und an Feiertagen die Last tiefer, und negative Preise bei Sonne werden wahrscheinlicher
- **Uhrzeit allein trägt wenig.** Vermutlich steckt das Tagesprofil zum grossen Teil schon in der Strahlung und in der Position
- **Day-Ahead-Preise sind nicht im Modell.** Ihren Beitrag zeigt der Vergleich in [`gbm_day_ahead`](#gradient-boosting-mit-day-ahead-preisen) (#64). Mit gleichen Hyperparametern und Tagen ergibt B2 plus Preise von D−1 +0.035 Pinball (95 %: −0.029 bis +0.101), also keinen Gewinn. Das Weglassen eines ganzen Blocks misst das direkter als das Mischen

### Vorbehalte

- Gemessen wird, worauf sich das Modell stützt, nicht was den Preis verursacht
- Korrelierte Gruppen teilen sich die Wirkung, die Werte addieren sich nicht
- `hour` und `position` stecken auch in `trend_*` und in `radiation_change × position`, ihre Gruppen enthalten diese Wechselwirkungen
- Beim Mischen der Strahlung bekommen auch Nachtviertelstunden Sonnenwerte, der Anstieg enthält also auch Zeilen ausserhalb der Daten

### Belege

- **Code:** `src/energy_price/evaluation/explain.py`, `src/energy_price/models/shared/window_mean.py`, `src/energy_price/models/shared/importance.py`
- **Tests:** `tests/test_explain.py` (keine Zeile ab 01.09., Tagesmodell gleich `CalibratedQuantileModel.predict`), `tests/test_window_mean_model.py` (Prognose exakt das Mittel der Fenstermodelle)
- **Ergebnisse:** `reports/explain/` (nicht versioniert): `explain_importance.csv`, `explain_importance_repeats.csv`, `explain_radiation_pdp.csv`, `explain_run_info.json`. Grafiken in `docs/figures/calibrated_bands/explain_*.png`

```bash
python -m energy_price.evaluation.explain --days 2026-04-01 2026-04-07 --out reports/explain_smoke   # Probelauf, überschreibt den finalen Lauf nicht
make explain JOBS=4   # alle Validierungstage, anderes Modell mit EXPLAIN=<Ordner>:<Variante>
```

## Baseline

**Entscheid:** B2 bleibt als zweiter Massstab neben der Referenz, B1 dient nur als Vergleich.

- **Idee:** Kalender und Sonnenprognose sagen mehr als der Blick in die Vergangenheit
- **Modell:** lineare Quantilregression mit je einer Gleichung für P10, P50 und P90. Linear, weil jeder Koeffizient direkt lesbar ist
- **Merkmale:** B1 mit Uhrzeit, Position der Viertelstunde in der Stunde, Wochenende und Feiertagen. B2 zusätzlich mit der Strahlungsprognose
- **Gewählt:** B2 mit den letzten 90 Tagen als Training, B1 mit dem Mittel über mehrere Trainingsfenster
- **Ergebnis:** B2 ist klar besser als B1, die Sonne hilft also. Der Vorsprung auf die Referenz ist klein und nicht gesichert
- **Test:** B2 ist mit 2.923 gesichert besser als die Referenz und gleich gut wie das finale Modell. B1 ist mit 3.106 gesichert schlechter als die Referenz

![Pinball-Loss pro Stunde](figures/baseline_model/select_pinball_by_hour.png)

## Gradient Boosting

**Entscheid:** Als Hauptmodell geführt.

- **Idee:** Die Sonne wirkt je nach Uhrzeit und Saison anders auf den Preis. Ein Baummodell findet solche Wechselwirkungen selbst
- **Modell:** Gradient Boosting mit Quantil-Loss, je ein Modell für P10, P50 und P90
- **Merkmale:** dieselben wie B2. Der Vergleich mit der Baseline zeigt damit nur die Wirkung der Modellform
- **Gewählt:** kleine Bäume (Lernrate 0.05, 7 Blätter) und das Mittel der Prognosen aus drei Trainingsfenstern
- **Ergebnis:** gesichert besser als die Referenz und als B2. Die Abdeckung bleibt mit 76 % unter dem Ziel von 80 %
- **Test:** Ohne Kalibrierung ist es mit 3.050 nicht besser als die Referenz, die Abdeckung fällt auf 65 %

![Pinball-Loss pro Stunde](figures/gbm_quantile/select_pinball_by_hour.png)

## Kalibrierte Bänder

**Entscheid:** Das Gradient Boosting wird kalibriert verwendet.

- **Art:** kein eigenes Modell, sondern ein Zusatz zu einem bestehenden Modell
- **Idee:** Die Bänder aller Modelle waren zu schmal. Eine Bilanzgruppe schätzt mit dem Band ihr Preisrisiko ab und muss sich darauf verlassen können
- **Vorgehen:** Die Kalibrierung misst, wie weit die Preise der letzten 56 Tage unter P10 und über P90 lagen, und verschiebt beide Grenzen getrennt um diesen Betrag. P50 bleibt unverändert
- **Angewendet auf:** Baseline B2 und Gradient Boosting
- **Ergebnis:** Die Abdeckung steigt von rund 76 % auf rund 80 %, der Pinball-Loss sinkt leicht. Das kalibrierte Gradient Boosting ist das beste Modell. Je Monat schwankt die Abdeckung noch zwischen etwa 77 % und 85 %
- **Test:** Die Kalibrierung trägt das Ergebnis. Ohne sie schlägt das Gradient Boosting die Referenz nicht, mit ihr gesichert. Die Korrektur aus den letzten 56 Tagen holt den Preisanstieg im Oktober aber nur teilweise auf

![Abdeckung pro Monat](figures/calibrated_bands/select_coverage_by_month.png)

## Regime-Modell short/long

**Entscheid:** Nicht übernommen.

- **Idee:** Der Preis bildet zwei Gruppen, hoch bei short und tief bei long. Das Modell schätzt deshalb zuerst die Richtung und dann den Preis je Richtung
- **Vorgehen in drei Schritten:**
    1. Wahrscheinlichkeit für short pro Viertelstunde schätzen (logistische Regression)
    2. Preis getrennt für short und für long schätzen (lineare Quantilregression)
    3. Beide Schätzungen nach dieser Wahrscheinlichkeit gewichten und daraus P10, P50 und P90 ablesen
- **Merkmale:** B2
- **Ergebnis:** nicht gesichert besser als die Referenz und gleichauf mit B2. Die Richtung ist am Vortag um 11:00 kaum vorhersagbar, deshalb bringt die Aufteilung keinen Vorteil
- **Test:** mit 2.979 gesichert besser als die Referenz, aber gesichert schlechter als B2

![Pinball-Loss pro Stunde](figures/regime_mixture/select_pinball_by_hour.png)

## Quantil-LASSO

**Entscheid:** Nicht übernommen, und deshalb auch kein Sequenzmodell.

- **Idee:** prüfen, ob Preisniveau und Systembilanz der Vortage die Prognose verbessern
- **Modell:** dieselbe lineare Quantilregression wie die Baseline, mit einer Strafe, die unwichtige Merkmale ausschaltet
- **Merkmale:** B2, B3 (zusätzlich Preisniveau bis D−2) und B4 (zusätzlich Systembilanz bis D−2 und Bewölkung)
- **Ergebnis:** Die beste Variante nutzt nur B2. Mit den Daten der Vortage wird das Modell nicht besser. Keine Variante ist gesichert besser als die Referenz oder B2
- **Test:** Mit den Daten der Vortage ist es mit 2.814 das beste Modell im Test. Vermutlich zeigen die Vortage das steigende Preisniveau im Herbst. Diese Erklärung ist nach dem Test entstanden und nicht geprüft. Mit B2 allein ist es mit 3.406 das schlechteste Modell

![Pinball-Loss pro Stunde](figures/quantile_lasso/select_pinball_by_hour.png)

## Gradient Boosting mit Day-Ahead-Preisen

**Entscheid:** Nicht übernommen.

- **Idee:** Die Day-Ahead-Preise von D−1 zeigen das aktuelle Preisniveau am Markt. Sie sind um 11:00 bekannt und einen Tag jünger als alle Swissgrid-Daten
- **Modell:** dasselbe Gradient Boosting mit denselben Einstellungen wie das Hauptmodell. Der Vergleich zeigt damit nur die Wirkung der neuen Daten
- **Merkmale:** `B2_DA`, also B2 plus der Schweizer Day-Ahead-Preis von D−1 zur gleichen Uhrzeit, sein Tagesmittel und dessen Abstand zu den Nachbarländern
- **Ergebnis:** nicht besser als das Gradient Boosting ohne diese Daten (Pinball-Loss 3.237 gegenüber 3.202). Der Unterschied ist nicht gesichert, der Rückstand entsteht im Mai und im Juli
- **Zusätzliche Prüfung:** Auch mit Last-, Solar- und Windprognose (`B2_ENTSOE`) wird das Modell nicht besser (3.232). Diese Prognosen erscheinen erst um Mitternacht des Liefertags und sind um 11:00 noch nicht bekannt ([Regel gegen Data Leakage](02_data_and_eda.md#2-regel-gegen-data-leakage)). Der Lauf ist deshalb nur eine Obergrenze und kein Modell
- **Test, nur zur Information:** mit 2.842 auf Rang 2. Der Entscheid bleibt, weil er vor dem Test gefallen ist

![Pinball-Loss pro Stunde](figures/gbm_day_ahead/select_pinball_by_hour.png)

## Bandit über die Modelle

**Entscheid:** Nicht weiterverfolgt.

- **Art:** kein eigenes Modell, sondern eine Architektur, die zwischen den bestehenden Modellen wählt
- **Idee:** pro Viertelstunde laufend das Modell wählen, das zuletzt am besten war
- **Ergebnis:** kein Vorteil gegenüber dem Gradient Boosting allein. Die Modelle unterscheiden sich zu wenig
- **Grenze:** Ein Bandit lernt am besten mit sofortiger Rückmeldung. Bei uns ist der Preis eines Liefertags erst zwei Tage nach der Prognose bekannt und fliesst frühestens in die Prognose für D+2 ein
- **Hinweis:** geprüft mit der alten Pipeline, siehe [`notebooks/02_bandit_architektur.ipynb`](../notebooks/02_bandit_architektur.ipynb) und [Archiv](archive/models_old_pipeline.md)

## Modellwahl pro Tageszeit

**Entscheid:** Nicht übernommen.

- **Art:** kein eigenes Modell, sondern eine Architektur, die zwischen den bestehenden Modellen wählt
- **Idee:** jeder Tageszeit fest das Modell zuordnen, das dort am besten ist
- **Ergebnis:** Welches Modell wann besser ist, blieb nicht stabil
- **Hinweis:** geprüft mit der alten Pipeline, der Code liegt nur auf dem Branch `exp/25-hourly-model-selection`

## Ältere Unterlagen

- [Ausführliche Fassung dieser Doku](archive/models_detail.md) mit Herleitung, Auswahl der Einstellungen und Ergebnissen je Monat
- [Ergebnisse der alten Pipeline](archive/models_old_pipeline.md)
- [Baseline im Detail](archive/baseline_model_detail.md)
- [Gradient Boosting mit Day-Ahead-Preisen im Detail](archive/gbm_day_ahead_detail.md)
