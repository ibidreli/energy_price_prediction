# Bewertung und Trainingspipeline: ausführliche Fassung

Frühere ausführliche Doku der Metriken und der Trainingspipeline. Die gültige Kurzfassung steht in [`03_evaluation_and_pipeline.md`](../03_evaluation_and_pipeline.md).

---

# Bewertung der Prognose: Metriken, Referenz und Verfahren

## Entscheid

| Was | Festlegung |
|---|---|
| **Prognosezeitpunkt** | am Vortag D−1 um 11:00, für alle 96 Viertelstunden des Liefertags D |
| **Ausgabe pro Viertelstunde** | drei Quantile des Preises: **P10, P50 und P90** in ct/kWh |
| **Punktprognose** | P50 (Median) |
| **Konfidenzmass** | das Intervall von P10 bis P90, also ein 80-%-Intervall |
| **Hauptmetrik** (entscheidet zwischen Modellen) | **mittlerer Pinball-Loss** über P10, P50 und P90, tiefer ist besser |
| **immer mit ausgewiesen** | **MAE des Medians**, **Abdeckung** des Intervalls P10 bis P90 (Ziel 80 %), **mittlere Intervallbreite** |
| **Referenz** | Quantile je Viertelstunde des Tages aus den letzten **56 Tagen** bis D−2 |

Im Modul zählt laut Flavio Müller vor allem, dass wir die Wahl von Modell und Metrik **erklären und begründen** können (Rückblick Kick-off, 18.09.2026). Darum steht unten die Begründung zu jedem Punkt.

**Regel:** Begründet wird nur mit Daten der EDA und mit Argumenten, die vor den ersten Modellergebnissen feststanden. Der Entscheid für den Pinball-Loss fiel am 06.10.2026, die ersten Backtest-Ergebnisse der Baseline kamen ab dem 13.10.2026 (#6). Die Rangfolge der Modelle kann sich deshalb nicht nachträglich über die Wahl der Metrik verschieben.

## Warum Quantile und nicht Mittelwert ± Standardabweichung

Der Preis besteht aus zwei getrennten Verteilungen, je eine pro Richtung der Systembilanz (Notebook, Kapitel 1.4.3):

| Richtung | Median | P10 bis P90 | negativ | Extremwert |
|---|---|---|---|---|
| short | 18.9 ct/kWh | 13.3 bis 27.8 | 0 % | +171.9 |
| long | 5.6 ct/kWh | −10.2 bis 9.9 | 23 % | −688.5 |

![Preis je Richtung](../figures/eval_price_by_direction.png)

- **Mittelwert dazwischen:** Der Mittelwert aller Preise liegt bei 11.6 ct/kWh, also zwischen den beiden Wolken, wo kaum Preise vorkommen
- **Richtung kaum vorhersagbar:** Welche Wolke gilt, ist um 11:00 an D−1 kaum bekannt. Die Richtung von D−2 stimmt nur in 54 % mit dem Liefertag überein, Zufall wäre 50.4 % (H2 in `docs/02_data_and_eda.md`)
- **Streuung hängt von Uhrzeit und Saison ab:** P10 bis P90 ist um 17:00 rund dreimal so breit wie um 03:15 (H7)

Eine Normalverteilung würde ein symmetrisches Band um den Mittelwert legen. Quantile brauchen keine Verteilungsannahme und dürfen pro Viertelstunde unterschiedlich weit und asymmetrisch sein.

## Warum genau P10 und P90

Je weiter aussen ein Quantil liegt, desto weniger Preise liegen jenseits davon, und desto ungenauer lässt es sich schätzen (Notebook, Kapitel 1.4.4).

- **Preise ausserhalb des Bands:** Je Monat und Seite liegen bei einem 80-%-Band rund 270 bis 300 Viertelstunden ausserhalb, bei 95 % nur noch 67 bis 74. Das reicht kaum, um die Abdeckung je Monat zu prüfen
- **Genauigkeit der Schätzung:** Bootstrap über ganze Tage, Streuung der geschätzten Quantile in ct/kWh

| Quantil | alle 243 Tage | 56 Tage wie die Referenz |
|---|---|---|
| P2.5 | 7.1 | 14.1 |
| P10 | 1.9 | 4.1 |
| P50 | 1.7 | 2.9 |
| P90 | 1.3 | 2.8 |
| P97.5 | 3.5 | 7.3 |

![Genauigkeit der Quantile](../figures/eval_quantile_stability.png)

P10 und P90 lassen sich auch mit 56 Tagen auf wenige ct/kWh genau schätzen. Ein 95-%-Band hinge dagegen an wenigen Extremereignissen (H4: 153 Extrem-Viertelstunden in acht Monaten).

## Warum der Pinball-Loss als Hauptmetrik

Für das Quantil τ und eine Prognose q gilt pro Viertelstunde mit dem echten Preis y:

```
Pinball(y, q, τ) = τ · (y − q)        wenn y ≥ q   (Prognose zu tief)
                   (1 − τ) · (q − y)  wenn y < q   (Prognose zu hoch)
```

Der mittlere Pinball-Loss ist das Mittel über alle Viertelstunden und die drei Quantile.

- **Er ist eine „proper scoring rule“:** Den kleinsten erwarteten Loss erreicht, wer die echten Quantile vorhersagt (Gneiting und Raftery 2007). Mit unseren Preisen von 12:00 bis 13:45, April bis August, liegt das Minimum jeweils beim empirischen Quantil: −21.7, 9.7 und 21.3 ct/kWh für τ = 0.1, 0.5 und 0.9 (Notebook, Kapitel 1.4.5)
- **Er bewertet Treffsicherheit und Schärfe zugleich:** Ein zu breites Band kostet über die Abstände, ein zu schmales über die Treffer ausserhalb
- **Er wächst linear mit dem Fehler, nicht quadratisch:** Ein einzelner Preis von −688 ct/kWh dominiert ihn nicht so wie einen quadratischen Fehler (RMSE)
- **Er ist ein übliches Mass** in der Literatur zur probabilistischen Strompreisprognose, zusammen mit dem CRPS (Nowotarski und Weron 2018). Das Mittel über viele Quantile nähert den CRPS an, mit drei Quantilen ist es eine grobe, aber gut erklärbare Version davon
- **Für τ = 0.5 ist er die Hälfte des MAE.** Der Median-Teil ist also direkt mit der Punktgenauigkeit verbunden, und der Median ist die Punktprognose, die den MAE minimiert (Gneiting 2011)

![Pinball-Loss je Prognosewert](../figures/eval_pinball_loss.png)

## Warum die Zusatzmetriken

| Metrik | Frage, die sie beantwortet | gut ist |
|---|---|---|
| **MAE des Medians** | Wie weit liegt die Punktprognose im Mittel daneben, in ct/kWh? | tief, vergleichbar mit der Referenz |
| **Abdeckung P10 bis P90** | Ist das Band ehrlich? Liegen wirklich etwa 80 % der Preise darin? | nahe 80 %. Deutlich darunter: Band zu schmal, das Modell ist zu sicher. Deutlich darüber: Band unnötig breit |
| **Mittlere Intervallbreite** | Wie nützlich ist das Band? | so schmal wie möglich bei Abdeckung nahe 80 % |

- **MAE statt RMSE:** Das grösste 1 % der Abweichungen macht 10.5 % des absoluten, aber 52.2 % des quadratischen Fehlers aus (Notebook, Kapitel 1.4.6)
- **Abdeckung nur als Diagnose:** Ein festes Band P10 bis P90 aller Preise deckt insgesamt per Definition 80 % ab, je Stunde aber nur 67.8 % (12 Uhr) bis 95.7 % (4 Uhr). Abdeckung und Breite werden deshalb immer zusammen und je Uhrzeit, Monat und Richtung ausgewiesen, aber nie allein zur Auswahl der Modelle genutzt

**Verworfen:**
- **MAE allein:** bewertet die Unsicherheit gar nicht
- **RMSE:** wird von wenigen Extrempreisen beherrscht
- **CRPS:** braucht viele Quantile oder eine Verteilungsannahme
- **Winkler- bzw. Interval-Score:** bewertet nur das Intervall, nicht den Median

## Referenz

- **Definition:** Für jede Viertelstunde des Tages die Quantile P10, P50 und P90 der Preise der letzten 56 Tage bis D−2 (`reference_forecast` in `src/energy_price/models/shared/reference.py`)
- **Warum 56 Tage:** Dieses Fenster deckte in der EDA am besten ab (H11: 75 % statt 80 %) und enthält jeden Wochentag gleich oft
- **Bedeutung:** Ein Modell muss die Referenz im mittleren Pinball-Loss schlagen, sonst lohnt es sich nicht
- **Abgelöst:** Die frühere Baseline aus `docs/metric.md` (Median der gleichen Viertelstunde an D−2 bis D−8) gilt nicht mehr. Sie steckt noch in `baseline_quantiles` von `src/energy_price/metrics.py` und wird nur beim Kommandozeilen-Aufruf `python -m energy_price.metrics` verwendet

## Bewertungsverfahren

> Seit #36, Stand 19.11.2026. Ablauf, Fenster, Beispiele und Quellen stehen nur in [`03_evaluation_and_pipeline.md`](#trainingspipeline-tägliches-walk-forward), hier die Regeln der Bewertung.

| Schritt | Regel |
|---|---|
| **Walk-forward** | Jeder Liefertag D ist ein Ursprung: Prognose um 11:00 an D−1, Training nur mit Daten bis Ende D−2 (`known_at_issue()`, Meeting vom 01.10.2026), kein zufälliger Split |
| **Auswahl** (`make select`) | Validierung 01.04. bis 31.08.2026. Gewählt wird der kleinste mittlere tägliche Pinball-Loss über alle Validierungstage, jeder Tag gleich gewichtet. Ausgewiesen zusätzlich je Monat (2026-04 bis 2026-08) mit Rang |
| **Vergleich** (`make compare`) | Alle Modelle, Referenz und B2 auf identischen Viertelstunden (`common_rows`). Skill und mittlere tägliche Differenz gegen Referenz und gegen B2, mit 95-%-Intervall aus einem Block-Bootstrap (Blöcke von 7 Tagen, 5000 Wiederholungen) |
| **Test** (`make final-test UNLOCK_TEST=1`) | 01.09. bis 31.10.2026, „Testperiode mit Vorbehalt“: im Code gesperrt, nach dem Freeze genau einmal ausgewertet (#53) |

**Lesart des Intervalls:** Liegt es ganz unter 0, war das Modell auf diesen Tagen besser als der Vergleich. Schliesst es 0 ein, ist der Unterschied nicht gesichert. Die Blöcke halten die Abhängigkeit benachbarter Tage zusammen.

- **Alle Metriken zusätzlich aufgeschlüsselt** nach Uhrzeit, Monat und Richtung (short/long), weil sich der Preis dort stark unterscheidet (H1, H7, H8 in `docs/02_data_and_eda.md`)
- **Kreuzende Quantile** (P10 über P90) lehnt `metrics.py` ab. Das Modell muss sie vorher sortieren oder korrigieren
- **Leakage aus der EDA, gelöst mit #50:** Das Notebook schneidet Preis, Systembilanz und Wetter direkt nach dem Laden vor dem 01.09.2026 ab. H2 und H3 nutzen seither nur Januar bis August, die Zahlen in `docs/02_data_and_eda.md` sind nachgeführt
    - **Vorbehalt:** keine Preisbewertung auf Sep/Okt, aber TSI und Wetter daraus wurden in einer früheren Fassung der EDA betrachtet (H2, H3); Kapitel 1.5.4 liest die TSI vom 26.10. bis 31.10. aus dem Test (Umstellung auf Viertelstunden, ohne Preise). Die Periode heisst deshalb „Testperiode mit Vorbehalt“
    - Ausnahme im Notebook: Kapitel 1.5.4 (Umstellung auf Viertelstunden) liest die Systembilanz ab September, ohne Preise

```python
from energy_price.metrics import score

score(actual, p10=p10, p50=p50, p90=p90)
# {"mean_pinball": ..., "mae_p50": ..., "coverage_p10_p90": ..., "width_p10_p90": ...}
```

## Quellen

- T. Gneiting, A. E. Raftery (2007): *Strictly Proper Scoring Rules, Prediction, and Estimation.* Journal of the American Statistical Association 102(477), S. 359 bis 378.
- T. Gneiting (2011): *Making and Evaluating Point Forecasts.* Journal of the American Statistical Association 106(494), S. 746 bis 762.
- J. Nowotarski, R. Weron (2018): *Recent advances in electricity price forecasting: A review of probabilistic forecasting.* Renewable and Sustainable Energy Reviews 81(1), S. 1548 bis 1568. [EconPapers](https://econpapers.repec.org/article/eeerensus/v_3a81_3ay_3a2018_3ai_3ap1_3ap_3a1548-1568.htm)
- Energy Data Hackdays 2025, Challenge „Predict Imbalance Price“ (HEIG-VD): verlangt Backtesting und eine klar begründete Metrik. [Archiv](https://www.energydatahackdays.ch/archiv/predict-imbalance-price)
- Modul CDS1, Rückblick Kick-off vom 18.09.2026 (FHNW Space): Fokus der Bewertung auf der Begründung von Modell und Metrik.

---

# Trainingspipeline: tägliches Walk-forward

> Konzept zu #36, Stand 17.11.2026. Umgesetzt in #48 (Kern) und #49 (Modelle), Zahlen aus #51 in [Abschnitt 6](#6-neutraining-und-rechenzeit) und [7](#7-ergebnisse-auf-den-validierungsblöcken). Testergebnis (#53, 14.12.2026) in [`05_test_evaluation.md`](../05_test_evaluation.md). Metriken und Referenz stehen in [`03_evaluation_and_pipeline.md`](../03_evaluation_and_pipeline.md), die Datengrenze D−2 in [`02_data_and_eda.md`](data_eda_detail.md#1-die-regel-gegen-data-leakage).

## 1. Überblick

Jeder Liefertag D ist ein eigener Prognoseursprung: Das Modell wird mit allen Daten bis Ende D−2 neu trainiert und sagt um 11 Uhr an D−1 die Viertelstunden von D voraus. Januar bis März dienen nur als Training. April bis August sind die Validierung: Dort wählt jedes Modell seine Einstellungen und dort werden die Modelle verglichen, ausgewiesen je Monat. September und Oktober sind die Testperiode, im Code gesperrt und erst nach dem Freeze genau einmal ausgewertet (#53).

```mermaid
gantt
    title Perioden 2026
    dateFormat YYYY-MM-DD
    todayMarker off
    axisFormat %b
    tickInterval 1month
    section Entwicklung
    Nur Training         :done, 2026-01-01, 2026-04-01
    Validierung April    :active, 2026-04-01, 2026-05-01
    Validierung Mai      :active, 2026-05-01, 2026-06-01
    Validierung Juni     :active, 2026-06-01, 2026-07-01
    Validierung Juli     :active, 2026-07-01, 2026-08-01
    Validierung August   :active, 2026-08-01, 2026-09-01
    section Test
    Testperiode mit Vorbehalt, gesperrt :crit, 2026-09-01, 2026-11-01
```

„Mit Vorbehalt“, weil die EDA TSI und Wetter aus September und Oktober betrachtet hat (H2, H3; TSI 26.10. bis 31.10. in Kapitel 1.5.4), nie aber Preise oder Prognosen (siehe [Einschränkungen](#8-einschränkungen)).

## 2. Wie ein Ursprung funktioniert

Beispiel Liefertag **D = 03.06.2026**: Prognose am 02.06. um 11 Uhr, Training mit Daten bis Ende 01.06. (D−2). Die Preise von D−1 sind um 11 Uhr noch nicht publiziert und fehlen deshalb.

```mermaid
gantt
    title Ursprung D = 03.06.2026
    dateFormat YYYY-MM-DD HH:mm
    todayMarker off
    axisFormat %d.%m.
    tickInterval 1day
    section Daten
    … Training bis Ende D−2 (01.06.)   :done, 2026-05-29 00:00, 2026-06-02 00:00
    D−1 (02.06.) noch unbekannt        :crit, 2026-06-02 00:00, 24h
    section Prognose
    Ausgabe 02.06. um 11 Uhr           :milestone, 2026-06-02 11:00, 0m
    Liefertag D mit 96 Viertelstunden  :active, 2026-06-03 00:00, 24h
```

Am nächsten Tag rückt alles um einen Tag weiter: neuer Ursprung, ein Tag mehr Trainingsdaten, neues Modell.

## 3. Rolling Origin und Rolling Window

- **Rolling Origin:** Der Ursprung wandert Tag für Tag durch Validierung (und später Test).
- **Fenster:** wie viel Vergangenheit ein Ursprung zum Training nutzt. `expanding` nimmt alles ab 01.01., `rolling_<w>d` nur die letzten w Tage (D−1−w bis D−2).

Drei aufeinanderfolgende Ursprünge:

| Ursprung D | Prognose am | `expanding` | `rolling_56d` |
|---|---|---|---|
| 01.06. | 31.05., 11 Uhr | 01.01. bis 30.05. (150 Tage) | 05.04. bis 30.05. (56 Tage) |
| 02.06. | 01.06., 11 Uhr | 01.01. bis 31.05. (151 Tage) | 06.04. bis 31.05. (56 Tage) |
| 03.06. | 02.06., 11 Uhr | 01.01. bis 01.06. (152 Tage) | 07.04. bis 01.06. (56 Tage) |

`expanding` wächst, `rolling` gleitet. Dasselbe gilt im Test: Das Training läuft bis D−2 in die Testperiode hinein. Das ist kein Leakage, denn diese Preise sind um 11 Uhr an D−1 publiziert. Beispiel Ursprung 15.10.:

```mermaid
gantt
    title Ursprung 15.10.2026 im Test, Training bis D−2 = 13.10.
    dateFormat YYYY-MM-DD
    todayMarker off
    axisFormat %b
    tickInterval 1month
    section Perioden
    Entwicklung                         :done, 2026-01-01, 2026-09-01
    Test                                :crit, 2026-09-01, 2026-11-01
    section Fenster
    expanding 01.01. bis 13.10.         :active, 2026-01-01, 2026-10-14
    rolling 90 16.07. bis 13.10.        :active, 2026-07-16, 2026-10-14
    rolling 56 19.08. bis 13.10.        :active, 2026-08-19, 2026-10-14
    rolling 28 nur Baseline 16.09. bis 13.10. :active, 2026-09-16, 2026-10-14
    section Prognose
    Liefertag 15.10.                    :milestone, 2026-10-15, 0d
```

| Fenster | wer | Hinweis |
|---|---|---|
| `expanding`, `rolling_56d`, `rolling_90d` | alle Modelle (Standard) | `calibrated_bands` nur `expanding` |
| `rolling_28d` | nur `baseline_model` (sparsam, B1 und B2) | unter 8 Wochen, siehe [Herleitung](#9-herleitung) |
| `window_mean` („Mittel über die Fenster“) | zusätzlicher Kandidat je Setting | Mittel von P10, P50 und P90 über die Fenster des Modells; bleibt sortiert |

Früh in der Validierung sind Fenster gleich: `rolling_90d` entspricht `expanding` bis Ursprung 02.04., solange die Merkmale ab 01.01. vorliegen (B1, B2), und bis 01.05. bei Merkmalen ab 30.01. (B3, B4, siehe [Mindesthistorie](data_eda_detail.md#mindesthistorie-der-preis--und-bilanzmerkmale)).

## 4. Ablauf mit Befehlen

```mermaid
flowchart LR
    S["make select MODEL=name<br/>je Modell"] --> C["CHOSEN in model.py<br/>festhalten und committen"]
    C --> K["make compare<br/>alle Modelle"]
    K --> F["Freeze<br/>sauberer git-Stand"]
    F --> P["make final-test-preflight<br/>beliebig oft, rechnet nichts"]
    P --> T["make final-test UNLOCK_TEST=1<br/>genau einmal (#53)"]
```

| Schritt | schreibt |
|---|---|
| `make select MODEL=<name>` | `reports/<name>/select_*`: Prognosen, `scores.csv` je Kandidat und Monat (mit Rang), `selection.json`, `runtime.csv`. Gewählt wird der kleinste mittlere Pinball über alle Validierungstage (152, der 24.06. fehlt), jeder Tag gleich gewichtet |
| `CHOSEN` festhalten | `src/energy_price/models/<name>/model.py`, inklusive Fenster; per Commit nachvollziehbar |
| `make compare` | `reports/compare/validation_*` und Tabelle: alle `CHOSEN`, Referenz und B2 auf denselben Viertelstunden, Skill und 95-%-Intervall der täglichen Differenz |
| Freeze | nichts: ab hier ändert sich kein Modell und kein `CHOSEN` mehr |
| `make final-test-preflight` | nichts: alle Prüfungen des Testlaufs (sauberer git-Stand, kein Protokoll, `CHOSEN`, Primärmodell, vollständige Eingaben je Testtag), ohne Prognose und ohne Score |
| `make final-test UNLOCK_TEST=1` | zuerst `docs/test_protocol.json` (Commit, Primärmodell, alle `CHOSEN`, Design, Fingerabdruck der Rohdaten, Zeitpunkt), dann `reports/compare/test_*`: Scores, Vergleich, Monatsblöcke, Aufschlüsselung nach Uhrzeit, Monat, Tagtyp und Richtung, Grafiken in `docs/figures/test/` |

Optionen: `JOBS=<n>` (parallel), `TRACK=1` (W&B, siehe [`experiment_tracking.md`](experiment_tracking.md)), `REFIT=<k>`.

### Der eine Testlauf (#53), vor dem Lauf festgelegt

Entschieden von Luca am 13.12.2026, committet vor dem Lauf:

| Regel | Festlegung |
|---|---|
| **Primärmodell** | `calibrated_bands/calibrated_gbm_quantile` (`PRIMARY_MODEL` in `experiment.py`). Nur seine Testzahl gilt als Schätzung für das gelieferte Modell. Kein Wechsel nach dem Test, auch wenn ein anderes Modell auf dem Test besser abschneidet |
| **Kontext** | Alle anderen `CHOSEN`, Referenz und B2 laufen auf denselben Viertelstunden mit. `gbm_day_ahead` ist in #64 verworfen und läuft nur zur Information |
| **Vollständige Eingaben** | Vor dem Protokoll prüft `check_test_inputs` je Testtag: alle Viertelstunden, Preis, Richtungslabel und jede Spalte der Feature-Sets der bewerteten Varianten (B1, B2, B2_DA, B3). Sonst Abbruch ohne Protokoll |
| **Auswertung** | Hauptmetrik mittlerer Pinball (Tagesmittel), dazu MAE P50, Abdeckung, Bandbreite, Differenz zu Referenz und B2 mit 95-%-Block-Bootstrap, je Monat sowie nach Uhrzeit, Tagtyp und Richtung. Alles ist vor dem Lauf im Code festgelegt; spätere Analysen heissen „explorativ, nach dem Test“ |
| **Start** | 13.12.2026, 23:00, automatisch, nur wenn `HEAD` dem Freeze-Commit entspricht, der git-Stand sauber ist und der Preflight besteht |
| **Absturz** | Bricht der Lauf ab, nachdem `docs/test_protocol.json` geschrieben ist, aber bevor eine `test_*`-Ergebnisdatei existiert oder ein Score angezeigt wurde, ist genau ein Neustart erlaubt: Protokoll in `docs/test_protocol_attempt_1.json` umbenennen, Grund darin vermerken, nur diese Änderung committen (Beleg: `git diff` zwischen den Commits), dann neu starten. Gibt es schon eine Ergebnisdatei, gilt der Lauf, und nichts wird wiederholt |

## 5. Regeln gegen Leakage

- **Grenze D−2:** Trainingszeilen und Merkmale entstehen nur über `known_at_issue` (Preise und Bilanz bis Ende D−2), [Details](data_eda_detail.md#1-die-regel-gegen-data-leakage).
- **Test abgeschnitten:** In `select` und `compare` schneidet `development_inputs` die Rohdaten (Preise, Bilanz, Wetter und die Daten aus #37) am 01.09. ab, bevor `build_table` Merkmale bildet. Auch rollierende Merkmale sehen so keinen Testwert.
- **Anpassungen nur im Fit:** Skalierung, Merkmalsauswahl und Kalibrierung lernen nur aus den Trainingszeilen des jeweiligen Ursprungs. Bei `calibrated_bands` gelten Fenster und Refit-Frequenz der Basis in `fit` und in `predict`.
- **Identische Viertelstunden:** `common_rows` bewertet alle Modelle, Referenz und B2 auf denselben Viertelstunden. Ein Tag zählt nur, wenn jedes Modell alle 92, 96 oder 100 Viertelstunden liefert.
- **Testsperre:** `test_days()` wirft ohne Freigabe `TestLockedError`. `final-test` verlangt einen sauberen git-Stand, schreibt `docs/test_protocol.json` vor der Auswertung und verweigert, wenn die Datei schon existiert. Der Preflight liest die Testtage nur, um die Vollständigkeit der Eingaben zu prüfen, er prognostiziert und bewertet nichts.

## 6. Neutraining und Rechenzeit

- **Täglich:** Innerhalb eines Laufs wird je Ursprung neu trainiert (`refit_every = 1`), also 153 Fits je Fenster und Setting in `select`.
- **Ausnahme:** Dauert ein `select`-Lauf eines Modells länger als 8 h, setzt das Modell `REFIT_EVERY = k` (Entscheid je Modell durch Luca). Beispiel k = 7: Das Modell vom 01.06. (Training bis 30.05.) prognostiziert 01.06. bis 07.06.
- **Kein Betrieb:** Läufe startet nur das Team. Im Betrieb wäre tägliches automatisches Training optimal, wird aber mangels Ressourcen nicht betrieben.

**Laufzeit je Modell** (#51, `select_runtime.csv` und Laufprotokolle, 12 Kerne mit `JOBS=-1`)

| Modell | Kandidaten | Fits | Sekunden je Fit (Mittel) | Dauer `select` | `REFIT_EVERY` |
|---|---|---|---|---|---|
| `baseline_model` | 30 | 3'672 | 8.1 | 2'847 s (47 min) | 1 |
| `quantile_lasso` | 48 | 5'661 | 12.5 | 6'497 s (1 h 48 min) | 1 |
| `gbm_quantile` | 16 | 1'989 | 4.7 | 938 s (16 min) | 1 |
| `regime_mixture` | 8 | 1'071 | 39.7 | 3'772 s (1 h 3 min) | 1 |
| `calibrated_bands` | 14 | 2'295 | 15.9 | 3'223 s (54 min) | 1 |

Kandidaten inklusive `window_mean`, das kein eigenes Training braucht. Fits = Zeilen in `select_runtime.csv`, ausser bei `baseline_model` inklusive der 153 Fits von B2 als Vergleich. `make compare` dauerte 6'390 s. **Alle Läufe bleiben unter 8 h, deshalb wird jedes Modell täglich neu trainiert (k = 1).**

## 7. Ergebnisse auf den Validierungsblöcken

> #51, `reports/compare/validation_scores.csv` (`compare` auf Commit `90aec86`). `CHOSEN` nach der vor den Läufen festgelegten Regel (Kommentar in #51 vom 19.11.2026). 152 Validierungstage, 01.04. bis 31.08.2026: Der 24.06. fehlt für alle, weil die Strahlungsprognose fehlt. Alle Modelle auf denselben 14'592 Viertelstunden. Werte in ct/kWh, tiefer ist besser. Differenz = mittlere tägliche Pinball-Differenz mit 95-%-Intervall (Block-Bootstrap), unter 0 ist das Modell besser. B2 = `baseline_model` B2 mit `rolling_90d`. Monatswerte je Modell stehen im README des Modells.

| Modell (`CHOSEN`) | Pinball (Tagesmittel) | MAE P50 | Abdeckung 80 % | Bandbreite | Differenz zur Referenz [95 %] | Differenz zu B2 [95 %] |
|---|---|---|---|---|---|---|
| `calibrated_bands/calibrated_gbm_quantile` | **3.190** | **9.773** | 80.3 % | 27.5 | −0.111 (−0.172 bis −0.050) | −0.058 (−0.092 bis −0.025) |
| `gbm_quantile` (= `calibrated_bands/raw_gbm_quantile`) | 3.202 | **9.773** | 76.1 % | 25.6 | −0.099 (−0.152 bis −0.044) | −0.046 (−0.069 bis −0.023) |
| `calibrated_bands/calibrated_B2` | 3.238 | 9.793 | 80.5 % | 28.7 | −0.063 (−0.120 bis −0.006) | −0.010 (−0.037 bis +0.011) |
| B2 (= `calibrated_bands/raw_B2`) | 3.248 | 9.793 | 76.9 % | 26.9 | −0.053 (−0.105 bis +0.003) | Massstab |
| `regime_mixture` | 3.252 | 9.817 | 77.8 % | 27.1 | −0.049 (−0.108 bis +0.025) | +0.004 (−0.017 bis +0.032) |
| `quantile_lasso` | 3.256 | 9.779 | 76.3 % | 25.5 | −0.045 (−0.098 bis +0.019) | +0.008 (−0.018 bis +0.045) |
| `quantile_lasso_d2` | 3.264 | 9.879 | 78.2 % | 26.5 | −0.037 (−0.090 bis +0.014) | +0.016 (−0.022 bis +0.049) |
| Referenz (56 Tage) | 3.301 | 9.943 | 76.2 % | 26.2 | Massstab | +0.053 (−0.003 bis +0.105) |
| `baseline_model/B1` | 3.309 | 9.973 | 77.1 % | 27.3 | +0.008 (−0.044 bis +0.083) | +0.061 (+0.012 bis +0.112) |

- **Bestes Modell ist das kalibrierte `gbm_quantile`:** Pinball 3.190, gegenüber Referenz und B2 liegen beide Intervalle ganz unter 0. An 69.7 % der Tage besser als die Referenz.
- **Der MAE ist bei allen Modellen mit Strahlung fast gleich** (9.773 bis 9.879, Referenz 9.943). Der Gewinn liegt im Band: `gbm_quantile` gegenüber B2 hat bei P50 einen Pinball von 4.887 statt 4.897, bei P10 2.678 statt 2.766 und bei P90 2.040 statt 2.081 (`validation_model_scores.csv`).
- **Die Kalibrierung lässt P50 und damit den MAE unverändert** (9.773 und 9.793 wie die Basis). Sie hebt die Abdeckung von 76.1 % auf 80.3 % (Boosting) und von 76.9 % auf 80.5 % (B2) und senkt den Pinball um 0.011 und 0.010.

**Vorbehalt:** Die Validierungszahlen sind optimistisch, weil jedes `CHOSEN` das beste von vielen Settings auf denselben Tagen ist ([Einschränkungen](#8-einschränkungen)). Der Test in #53 wählt nicht mehr aus: Er schätzt die Güte des vorher festgelegten Primärmodells `calibrated_gbm_quantile` ([Testlauf](#der-eine-testlauf-53-vor-dem-lauf-festgelegt)).

### Ergebnis auf der Testperiode (#53)

> Ein Lauf am 13.12.2026 auf dem Freeze `90dd77a`, 61 Tage, 5'860 Viertelstunden, alle 12 Prognosen vollständig. Alle Zahlen, die Aufschlüsselungen und die Reflexion stehen in **[`05_test_evaluation.md`](../05_test_evaluation.md)**, die Rohergebnisse in [`results/test_2026-09_10/`](../results/test_2026-09_10/README.md).

| Modell | Pinball Test | Differenz zur Referenz [95 %] | Differenz zu B2 [95 %] | Abdeckung |
|---|---|---|---|---|
| **`calibrated_gbm_quantile` (Primärmodell)** | **2.913** | **−0.123 (−0.178 bis −0.045)** | −0.010 (−0.024 bis +0.031) | 77.6 % |
| B2 | 2.923 | −0.113 (−0.191 bis −0.039) | Massstab | 75.3 % |
| Referenz | 3.036 | Massstab | +0.113 (+0.039 bis +0.191) | 69.1 % |

- **Das finale Modell schlägt die Referenz gesichert** (Skill 4.1 %, Validierung 3.4 %), ist aber **nicht besser als B2**.
- **Rang 4 von 10 verschiedenen Prognosen:** `quantile_lasso_d2` (2.814) und das verworfene `gbm_day_ahead` (2.842) waren besser. Wie vorab festgelegt, wird nicht gewechselt ([Begründung](../05_test_evaluation.md#74-zwei-kontextmodelle-sind-besser-wir-wechseln-trotzdem-nicht)).

## 8. Einschränkungen

- **Test zwei statt mindestens zwölf Monate:** Lago et al. empfehlen mindestens ein Jahr (Abschn. 5.1). Das Einpreissystem gilt erst seit 01.01.2026, der Test zeigt also nur den Herbst.
- **Finale statt provisorische Preise:** Um 11 Uhr wären nur provisorische Preise bekannt gewesen. Der Rückblick ist dadurch leicht zu optimistisch, die Grösse ist nicht gemessen ([Restrisiko](data_eda_detail.md#bekanntes-restrisiko-swissgrid-überschreibt-werte)).
- **EDA hat in den Test geschaut:** TSI und Wetter von September und Oktober (H2, H3; TSI 26.10. bis 31.10. für die Umstellung auf Viertelstunden), keine Preise. Darum „Testperiode mit Vorbehalt“.
- **Validierungszahl ist optimistisch:** Das gewählte Setting ist das beste von vielen auf denselben Tagen. Eine unverzerrte Zahl liefert erst der Test. Er bestätigt den Effekt: Der Vorsprung des Primärmodells auf B2 schrumpfte von −0.058 auf −0.010 ([Testevaluierung](../05_test_evaluation.md#5-validierung-gegen-test)).

## 9. Herleitung

| Entscheid | Begründung | Quelle |
|---|---|---|
| Rolling Origin statt eines festen Splits | Das Training „consists only of observations that occurred prior to the observation that forms the test set“, die Genauigkeit ist das Mittel über alle Ursprünge: „The forecast accuracy is computed by averaging over the test sets.“ Die Lücke D−1 entspricht der Mehrschritt-Variante. Rolling-Origin-Auswertungen machen Out-of-sample-Tests effizienter und verlässlicher. Bei nichtstationären Reihen schätzen zeitlich geordnete Out-of-sample-Verfahren am besten | FPP3 5.10; Tashman 2000; Cerqueira et al. 2020 |
| Tägliches Neutraining | „a forecasting model should be retrained on a daily basis as new information is available“ | Lago et al. 5.6 |
| Grenze 8 h, sonst `REFIT_EVERY` | Lago et al. verlangen, die Rechenzeit auszuweisen, weil sie über die Tauglichkeit eines Modells mitentscheidet. Die 8 h selbst sind ein Projektentscheid (Rechenbudget), keine Zahl aus der Literatur | Lago et al. 5.8 |
| Auswahl nur auf der Validierung | Hyperparameter „always performed ex-ante using a validation dataset“, sonst droht „overfitting the test dataset“ | Lago et al. 5.7 |
| Primärmodell vor dem Test festgelegt | Würden wir nach dem Test das beste Modell wählen, wäre der Test wieder eine Auswahl und seine Zahl optimistisch („overfitting the test dataset“). Darum steht das Modell im Protokoll, bevor ein Score existiert; die übrigen Modelle sind nur Kontext | Lago et al. 5.7; eigener Entscheid 13.12.2026 |
| Test am Schluss, einmal, gesperrt | Der Test „does never overlap with the training or validation datasets“ und „is always selected as the last segment of the full dataset“ | Lago et al. 5.10 |
| Fünf Monatsblöcke, Kriterium über alle Tage | Mittel über viele Ursprünge statt eines kurzen Blocks; die Ränge je Monat zeigen, ob ein Kandidat nur in einem Block gewinnt | FPP3 5.10 |
| Fenster als Einstellung | Das Kalibrierungsfenster ist „The amount of past data employed for estimation“; nur jüngere Daten, „to avoid estimating effects that no longer play a role“. Ihr Beispiel mit täglichem Neutraining nutzt für 15.02.2017 die Daten „between 18.02.2015 and 14.02.2017“, also unser Schema mit D−1 statt D−2 | Lago et al. 3.7 |
| Mindestens 56 Tage, 28 nur für B1 und B2 | „a minimum of 8 weeks“, weil kürzere Fenster für parameterreiche Modelle zu wenig Information enthalten. Die sparsame Baseline darf darunter | Lago et al. 4.2 |
| `window_mean` als Kandidat | Kombinationen kurzer und langer Fenster können „significantly outperform predictions obtained for the best ex-post selected calibration window“; das LEAR-Ensemble ist das „arithmetic average of forecasts across four calibration window lengths“. Das Mittel über Fenster ist eine robuste Alternative dazu, ein Fenster vorab zu wählen | Lago et al. 2.1 und 4.4; Marcjasz et al. 2018 |
| Vergleich über die tägliche Differenz | Lago et al. verlangen einen statistischen Test und beschreiben den DM-Test auf der täglichen Loss-Differenz, mit Pinball als zulässigem Loss. Wir nutzen dieselbe tägliche Pinball-Differenz, aber mit einem Block-Bootstrap-Intervall statt des DM-Tests | Lago et al. 5.5 |
| Identische Viertelstunden für alle | Projektregel: Unterschiede sollen aus dem Modell kommen, nicht aus anderen bewerteten Tagen | eigener Entscheid |

### Quellen

- J. Lago, G. Marcjasz, B. De Schutter, R. Weron (2021): *Forecasting day-ahead electricity prices: A review of state-of-the-art algorithms, best practices and an open-access benchmark.* Applied Energy 293, 116983. [doi:10.1016/j.apenergy.2021.116983](https://doi.org/10.1016/j.apenergy.2021.116983), [arXiv 2008.08004](https://arxiv.org/abs/2008.08004). Volltext gelesen.
- R. J. Hyndman, G. Athanasopoulos (2021): *Forecasting: Principles and Practice*, 3. Auflage, Abschn. 5.10 „Time series cross-validation“. OTexts. [otexts.com/fpp3/tscv.html](https://otexts.com/fpp3/tscv.html). Gelesen.
- L. J. Tashman (2000): *Out-of-sample tests of forecasting accuracy: an analysis and review.* International Journal of Forecasting 16(4), S. 437 bis 450. [doi:10.1016/S0169-2070(00)00065-0](https://doi.org/10.1016/S0169-2070(00)00065-0). Nur Abstract gelesen.
- G. Marcjasz, T. Serafin, R. Weron (2018): *Selection of Calibration Windows for Day-Ahead Electricity Price Forecasting.* Energies 11(9), 2364. [doi:10.3390/en11092364](https://doi.org/10.3390/en11092364). Nur Abstract gelesen.
- V. Cerqueira, L. Torgo, I. Mozetič (2020): *Evaluating time series forecasting models: an empirical study on performance estimation methods.* Machine Learning 109, S. 1997 bis 2028. [doi:10.1007/s10994-020-05910-7](https://doi.org/10.1007/s10994-020-05910-7). Nur Abstract gelesen.
