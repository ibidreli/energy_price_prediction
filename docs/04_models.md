# Modelle

Jedes Modell liegt in `src/energy_price/models/<name>/model.py`, mit den getesteten Einstellungen in `GRID` und den gewählten in `CHOSEN`. Wie ausgewählt und verglichen wird, steht in [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md). Die Begründung der Entscheide steht im [Decision Log](05_decision_log.md#5-modelle).

## Übersicht

| Ansatz | Art | Code | Idee | Entscheid |
|---|---|---|---|---|
| Referenz | Referenz | `shared/reference.py` | Preise derselben Viertelstunde der letzten 56 Tage, ohne Modell | Massstab |
| [Baseline](#baseline) | Modell | `baseline_model` | lineare Quantilregression mit Kalender und Sonne | zweiter Massstab |
| [Gradient Boosting](#gradient-boosting) | Modell | `gbm_quantile` | findet Wechselwirkungen von Sonne, Uhrzeit und Saison selbst | Hauptmodell |
| [Kalibrierte Bänder](#kalibrierte-bänder) | Zusatz | `calibrated_bands` | passt P10 und P90 eines bestehenden Modells an, damit das Band 80 % erreicht | übernommen, mit Gradient Boosting das beste Ergebnis |
| [Regime-Modell short/long](#regime-modell-shortlong) | Modell | `regime_mixture` | schätzt zuerst die Richtung der Regelzone, dann den Preis | verworfen |
| [Quantil-LASSO](#quantil-lasso) | Modell | `quantile_lasso` | prüft, ob Daten der Vortage helfen | verworfen |
| [Gradient Boosting mit Day-Ahead-Preisen](#gradient-boosting-mit-day-ahead-preisen) | Modell | `gbm_day_ahead` | prüft, ob die Day-Ahead-Preise von D−1 helfen | verworfen |
| [Bandit über die Modelle](#bandit-über-die-modelle) | Architektur | `exploration/bandit` | wählt laufend eines der bestehenden Modelle | verworfen |
| [Modellwahl pro Tageszeit](#modellwahl-pro-tageszeit) | Architektur | `time_router` | ordnet jeder Tageszeit eines der bestehenden Modelle zu | verworfen |

Ein Zusatz verändert die Prognose eines bestehenden Modells, eine Architektur wählt zwischen bestehenden Modellen. Beides ist kein eigenes Modell.

## Ergebnisse im Vergleich

Validierung April bis August 2026, 152 Tage, alle Modelle auf denselben Viertelstunden. Pinball-Loss und MAE in ct/kWh, tiefer ist besser. Die Abdeckung des Bands von P10 bis P90 soll 80 % betragen.

| Modell | Pinball-Loss | MAE von P50 | Abdeckung | Gegenüber der Referenz |
|---|---|---|---|---|
| Referenz | 3.301 | 9.943 | 76.2 % | Massstab |
| Baseline B1 | 3.309 | 9.973 | 77.1 % | nicht besser |
| Baseline B2 | 3.248 | 9.793 | 76.9 % | besser, nicht gesichert |
| Gradient Boosting | 3.202 | 9.773 | 76.1 % | besser, gesichert |
| Gradient Boosting, kalibriert | **3.190** | **9.773** | 80.3 % | besser, gesichert |
| Baseline B2, kalibriert | 3.238 | 9.793 | 80.5 % | besser, gesichert |
| Regime-Modell | 3.252 | 9.817 | 77.8 % | besser, nicht gesichert |
| Quantil-LASSO mit B2 | 3.256 | 9.779 | 76.3 % | besser, nicht gesichert |
| Quantil-LASSO mit Daten der Vortage | 3.264 | 9.879 | 78.2 % | besser, nicht gesichert |
| Gradient Boosting mit Day-Ahead-Preisen | 3.237 | 9.934 | 75.4 % | besser, nicht gesichert |

- „Gesichert“ heisst, dass das 95-%-Intervall des mittleren Unterschieds pro Tag gegenüber der Referenz ganz unter 0 liegt (Block-Bootstrap mit Blöcken von 7 Tagen). Ein Zufall ist damit unwahrscheinlich, aber nicht ausgeschlossen
- Die Zahlen sind leicht optimistisch, weil jede Einstellung auf denselben Tagen gewählt wurde. Der einmalige Test auf September und Oktober steht noch aus (#53)
- Die Zeile zum Gradient Boosting mit Day-Ahead-Preisen stammt aus dem Auswahllauf dieses Modells auf denselben Tagen. Der Vergleich aller Modelle wurde dafür nicht neu gerechnet

## Baseline

**Entscheid:** B2 bleibt als zweiter Massstab neben der Referenz, B1 dient nur als Vergleich.

- **Idee:** Kalender und Sonnenprognose sagen mehr als der Blick in die Vergangenheit
- **Modell:** lineare Quantilregression mit je einer Gleichung für P10, P50 und P90. Linear, weil jeder Koeffizient direkt lesbar ist
- **Merkmale:** B1 mit Uhrzeit, Position der Viertelstunde in der Stunde, Wochenende und Feiertagen. B2 zusätzlich mit der Strahlungsprognose
- **Gewählt:** B2 mit den letzten 90 Tagen als Training, B1 mit dem Mittel über mehrere Trainingsfenster
- **Ergebnis:** B2 ist klar besser als B1, die Sonne hilft also. Der Vorsprung auf die Referenz ist klein und nicht gesichert

![Pinball-Loss pro Stunde](figures/baseline_model/select_pinball_by_hour.png)

## Gradient Boosting

**Entscheid:** Als Hauptmodell geführt.

- **Idee:** Die Sonne wirkt je nach Uhrzeit und Saison anders auf den Preis. Ein Baummodell findet solche Wechselwirkungen selbst
- **Modell:** Gradient Boosting mit Quantil-Loss, je ein Modell für P10, P50 und P90
- **Merkmale:** dieselben wie B2. Der Vergleich mit der Baseline zeigt damit nur die Wirkung der Modellform
- **Gewählt:** kleine Bäume (Lernrate 0.05, 7 Blätter) und das Mittel der Prognosen aus drei Trainingsfenstern
- **Ergebnis:** gesichert besser als die Referenz und als B2. Die Abdeckung bleibt mit 76 % unter dem Ziel von 80 %

![Pinball-Loss pro Stunde](figures/gbm_quantile/select_pinball_by_hour.png)

## Kalibrierte Bänder

**Entscheid:** Das Gradient Boosting wird kalibriert verwendet.

- **Art:** kein eigenes Modell, sondern ein Zusatz zu einem bestehenden Modell
- **Idee:** Die Bänder aller Modelle waren zu schmal. Eine Bilanzgruppe schätzt mit dem Band ihr Preisrisiko ab und muss sich darauf verlassen können
- **Vorgehen:** Die Kalibrierung misst, wie weit die Preise der letzten 56 Tage unter P10 und über P90 lagen, und verschiebt beide Grenzen getrennt um diesen Betrag. P50 bleibt unverändert
- **Angewendet auf:** Baseline B2 und Gradient Boosting
- **Ergebnis:** Die Abdeckung steigt von rund 76 % auf rund 80 %, der Pinball-Loss sinkt leicht. Das kalibrierte Gradient Boosting ist das beste Modell. Je Monat schwankt die Abdeckung noch zwischen etwa 77 % und 85 %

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

![Pinball-Loss pro Stunde](figures/regime_mixture/select_pinball_by_hour.png)

## Quantil-LASSO

**Entscheid:** Nicht übernommen, und deshalb auch kein Sequenzmodell.

- **Idee:** prüfen, ob Preisniveau und Systembilanz der Vortage die Prognose verbessern
- **Modell:** dieselbe lineare Quantilregression wie die Baseline, mit einer Strafe, die unwichtige Merkmale ausschaltet
- **Merkmale:** B2, B3 (zusätzlich Preisniveau bis D−2) und B4 (zusätzlich Systembilanz bis D−2 und Bewölkung)
- **Ergebnis:** Die beste Variante nutzt nur B2. Mit den Daten der Vortage wird das Modell nicht besser. Keine Variante ist gesichert besser als die Referenz oder B2

![Pinball-Loss pro Stunde](figures/quantile_lasso/select_pinball_by_hour.png)

## Gradient Boosting mit Day-Ahead-Preisen

**Entscheid:** Nicht übernommen.

- **Idee:** Die Day-Ahead-Preise von D−1 zeigen das aktuelle Preisniveau am Markt. Sie sind um 11:00 bekannt und einen Tag jünger als alle Swissgrid-Daten
- **Modell:** dasselbe Gradient Boosting mit denselben Einstellungen wie das Hauptmodell. Der Vergleich zeigt damit nur die Wirkung der neuen Daten
- **Merkmale:** `B2_DA`, also B2 plus der Schweizer Day-Ahead-Preis von D−1 zur gleichen Uhrzeit, sein Tagesmittel und dessen Abstand zu den Nachbarländern
- **Ergebnis:** nicht besser als das Gradient Boosting ohne diese Daten (Pinball-Loss 3.237 gegenüber 3.202). Der Unterschied ist nicht gesichert, der Rückstand entsteht im Mai und im Juli
- **Zusätzliche Prüfung:** Auch mit Last-, Solar- und Windprognose (`B2_ENTSOE`) wird das Modell nicht besser (3.232). Diese Prognosen erscheinen erst um Mitternacht des Liefertags und sind um 11:00 noch nicht bekannt ([Regel gegen Data Leakage](02_data_and_eda.md#2-regel-gegen-data-leakage)). Der Lauf ist deshalb nur eine Obergrenze und kein Modell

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
