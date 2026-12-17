# Bewertung und Trainingspipeline

## 1. Ausgabe und Metriken

| Was | Festlegung |
|---|---|
| Ausgabe pro Viertelstunde | drei Quantile des Preises, P10, P50 und P90, in ct/kWh |
| Prognose | P50 |
| Konfidenzmass | Band von P10 bis P90, in dem der Preis mit 80 % Wahrscheinlichkeit liegt |
| Hauptmetrik | mittlerer Pinball-Loss über P10, P50 und P90, tiefer ist besser |
| Begleitmetriken | MAE von P50, Abdeckung des Bands (Ziel 80 %), Breite des Bands |
| Referenz | Quantile derselben Viertelstunde aus den letzten 56 Tagen bis D−2 |

Die Modelle werden nur nach der Hauptmetrik gewählt. Die Begleitmetriken helfen, das Ergebnis einzuordnen. Die Begründung für Quantile, das Band von 80 % und den Pinball-Loss steht im [Decision Log](06_decision_log.md#3-metrik-und-referenz).

### 1.1 Hauptmetrik Pinball-Loss

Ein Quantil lässt sich nicht mit dem gewöhnlichen Fehler bewerten. P90 soll nicht den Preis treffen, sondern so liegen, dass 90 % der Preise darunter bleiben. Der Pinball-Loss gewichtet deshalb die beiden Seiten unterschiedlich.

$$L_\tau(y, q) = \max\big(\tau\,(y - q),\ (\tau - 1)\,(y - q)\big)$$

| Zeichen | Bedeutung |
|---|---|
| $y$ | echter Preis der Viertelstunde in ct/kWh |
| $q$ | Prognose für das Quantil in ct/kWh |
| $\tau$ | Niveau des Quantils, bei uns 0.1, 0.5 und 0.9 |

Aus der Formel folgen zwei Fälle.

| Fall | Bedeutung | Kosten pro ct/kWh Abstand |
|---|---|---|
| Preis über der Prognose | das Quantil lag zu tief | $\tau$ |
| Preis unter der Prognose | das Quantil lag zu hoch | $1 - \tau$ |

Bei P90 kostet ein zu tiefes Quantil 0.9 und ein zu hohes nur 0.1 pro ct/kWh. Der Loss ist deshalb dort am kleinsten, wo 90 % der Preise unter der Prognose liegen. Bei P10 ist es umgekehrt, bei P50 zählen beide Seiten gleich.

Die Hauptmetrik ist das Mittel über alle $N$ Viertelstunden und die drei Quantile.

$$\text{Pinball} = \frac{1}{3N} \sum_{t=1}^{N} \Big( L_{0.1}(y_t, q_{0.1,t}) + L_{0.5}(y_t, q_{0.5,t}) + L_{0.9}(y_t, q_{0.9,t}) \Big)$$

**Beispiel für eine Viertelstunde**

Die Prognose lautet P10 = 2, P50 = 10 und P90 = 20 ct/kWh. Im dritten Fall ist nur das Band breiter, mit P10 = −10 und P90 = 40.

| Fall | Echter Preis | Loss P10 | Loss P50 | Loss P90 | Mittel |
|---|---|---|---|---|---|
| Preis im Band | 12 | 0.1 · 10 = 1.0 | 0.5 · 2 = 1.0 | 0.1 · 8 = 0.8 | 0.93 |
| Preis über dem Band | 26 | 0.1 · 24 = 2.4 | 0.5 · 16 = 8.0 | 0.9 · 6 = 5.4 | 5.27 |
| Preis im Band, Band unnötig breit | 12 | 0.1 · 22 = 2.2 | 0.5 · 2 = 1.0 | 0.1 · 28 = 2.8 | 2.00 |

- Liegt der Preis ausserhalb des Bands, steigt der Loss stark
- Ein unnötig breites Band kostet ebenfalls, obwohl der Preis darin liegt
- Ein Modell senkt den Loss also nur, wenn es die Quantile besser trifft

**Warum diese Metrik**

- Sie ist am kleinsten, wenn das Quantil stimmt. Die Grafik zeigt das mit unseren Preisen, die gestrichelten Linien sind die echten Quantile
- Sie bewertet alle drei Quantile in einer Zahl, also Prognose und Band zusammen
- Sie hat die Einheit ct/kWh und wächst linear mit dem Fehler. Einzelne Extrempreise bestimmen sie deshalb weniger als einen quadratischen Fehler
- Bei P50 ist sie genau der halbe MAE

![Pinball-Loss je Prognosewert](figures/eval_pinball_loss.png)

*Mittlerer Pinball-Loss je Prognosewert für die Ausgleichsenergiepreise von 12:00 bis 13:45, April bis August 2026 (1'224 Viertelstunden). Erstellt im Notebook [`01_exploratory_data_analysis.ipynb`](../notebooks/01_exploratory_data_analysis.ipynb), Kapitel 1.4.5.*

Berechnet wird die Metrik mit `mean_pinball_loss` in [`src/energy_price/metrics.py`](../src/energy_price/metrics.py).

### 1.2 Begleitmetriken

| Metrik | Frage | Gut ist |
|---|---|---|
| MAE von P50 | Wie weit liegt die Prognose im Mittel daneben? | tief |
| Abdeckung | Welcher Anteil der Preise liegt im Band von P10 bis P90? | nahe 80 % |
| Breite | Wie breit ist das Band im Mittel? | schmal, solange die Abdeckung stimmt |

$$\text{MAE} = \frac{1}{N} \sum_{t=1}^{N} \lvert y_t - q_{0.5,t} \rvert$$

$$\text{Abdeckung} = \frac{\text{Anzahl Preise im Band}}{N}$$

$$\text{Breite} = \frac{1}{N} \sum_{t=1}^{N} \big( q_{0.9,t} - q_{0.1,t} \big)$$

- Abdeckung und Breite gehören zusammen. Ein sehr breites Band erreicht jede Abdeckung, nützt aber niemandem
- Liegt die Abdeckung unter 80 %, ist das Band zu schmal. Das war beim Gradient Boosting der Fall und der Grund für die Kalibrierung (`calibrated_bands`)
- Liegen an einem Tag 72 von 96 Preisen im Band, beträgt die Abdeckung 75 %

## 2. Perioden

| Periode | Zeitraum | Verwendung |
|---|---|---|
| Training | Januar bis März 2026 | nur Training |
| Validierung | April bis August 2026 | Einstellungen wählen und Modelle vergleichen |
| Test | September und Oktober 2026 | gesperrt, am 13.12.2026 genau einmal ausgewertet (#53) |

## 3. Tägliches Walk-forward

Jeder Liefertag D wird einzeln nachgestellt.

1. Training mit allen Daten bis Ende D−2
2. Prognose für die 96 Viertelstunden von D
3. Einen Tag weiterrücken und wiederholen

```mermaid
gantt
    title Zwei Schritte des täglichen Walk-forward
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %d.%m.
    tickInterval 1day

    section Schritt 1
    Training bis Ende 14.07.       :done, t1, 2026-07-10 00:00, 120h
    Prognose am 15.07. um 11 Uhr   :crit, milestone, p1, 2026-07-15 11:00, 0m
    Liefertag 16.07.               :active, d1, 2026-07-16 00:00, 24h

    section Schritt 2
    Training bis Ende 15.07.       :done, t2, 2026-07-10 00:00, 144h
    Prognose am 16.07. um 11 Uhr   :crit, milestone, p2, 2026-07-16 11:00, 0m
    Liefertag 17.07.               :active, d2, 2026-07-17 00:00, 24h
```

*Das Datum ist ein Platzhalter. Die Grafik zeigt nur die letzten Tage des Trainings.*

Der Tag vor dem Liefertag fehlt im Training, weil seine Daten um 11:00 noch nicht vollständig sind. Im zweiten Schritt kommt genau ein Tag dazu, das Modell wird also jeden Tag neu trainiert.

Wie viel Vergangenheit ein Modell zum Training nutzt, ist eine Einstellung. Zur Wahl stehen alle Daten seit Januar, die letzten 56 oder 90 Tage und das Mittel der Prognosen aus diesen Fenstern.

## 4. Befehle

```bash
make select MODEL=<name>         # alle Einstellungen eines Modells auf den Validierungstagen
make compare                     # alle gewählten Modelle auf denselben Viertelstunden
make final-test UNLOCK_TEST=1    # der einmalige Test auf September und Oktober
make explain                     # Explainability des finalen Modells auf den Validierungstagen
```

## 5. Regeln für einen fairen Vergleich

- Kein Modell sieht Daten nach Ende D−2
- Die Testperiode ist für Auswahl und Vergleich gesperrt
- Skalierung, Merkmalsauswahl und Kalibrierung lernen nur aus den Trainingsdaten des jeweiligen Tages
- Alle Modelle werden auf denselben Viertelstunden bewertet. Ein Tag zählt nur, wenn jedes Modell ihn vollständig vorhersagt
- Ein Modell gilt nur dann als besser, wenn der Vorsprung über die einzelnen Tage hinweg gesichert ist

Das Vorgehen folgt den Empfehlungen von [Lago et al. (2021)](https://arxiv.org/abs/2008.08004) für Strompreisprognosen.

## 6. Ergebnisse

Die Ergebnisse aller Modelle auf Validierung und Test stehen in [`04_models.md`](04_models.md#ergebnisse-im-vergleich). Die ausführliche Auswertung des Tests steht in der [Testevaluierung](05_test_evaluation.md).

## 7. Einschränkungen

- Die Zahlen der Validierung sind leicht optimistisch, weil jede Einstellung auf denselben Tagen gewählt wurde. Der Test bestätigt das, der Vorsprung des finalen Modells auf B2 ist dort verschwunden
- Der Test umfasst nur 61 Tage in einem Herbst mit steigendem Preisniveau
- Die Daten decken nur Januar bis Oktober 2026 ab, also keinen Winter
- Gerechnet wird mit finalen Preisen, am Vortag waren die jüngsten erst provisorisch

## Ältere Unterlagen

- [Ausführliche Fassung dieser Doku](archive/evaluation_pipeline_detail.md) mit Herleitung der Metriken, Laufzeiten und Literatur
