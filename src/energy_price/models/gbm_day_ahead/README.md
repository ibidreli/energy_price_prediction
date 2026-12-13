# Gradient Boosting mit Day-Ahead-Preisen

**Status:** in Arbeit · **Verantwortlich:** Elias Pulver · **Issue:** #64 · **Ablauf:** [`docs/training_pipeline.md`](../../../../docs/training_pipeline.md)

## 1. Hypothese

Die Day-Ahead-Preise von D−1 geben dem Boosting das aktuelle Preisniveau, das den B2-Merkmalen fehlt. Das Modell hat deshalb einen kleineren Pinball-Loss als `gbm_quantile`. Geschrieben vor dem Auswahllauf.

## 2. Herleitung

- **Ausgangspunkt:** Ohne Abruf von aFRR und mFRR gilt der Swissix-Day-Ahead-Preis als Ausgleichspreis ([`overview.md`](../../../../docs/overview.md)). Der Preis von D ist um 11:00 noch nicht bekannt, der von D−1 schon. Er ist einen Tag jünger als alle Swissgrid-Daten
- **Erwarteter Vorteil:** B2 kennt nur Kalender und Sonne. Das Preisniveau lernt `gbm_quantile` bisher nur indirekt über das Trainingsfenster
- **Vorwissen:** In einem Probelauf vom 10.12.2026 auf denselben Validierungstagen war B5 (B4 + Day-Ahead-Preise) schlechter als B2: 3.229 gegenüber 3.202. B4 allein lag bei 3.237. Das deutet darauf hin, dass die Daten bis D−2 aus B4 schaden. Deshalb prüft dieses Modell die Day-Ahead-Preise ohne diese Daten

## 3. Vorgehen

- **Modell:** `GradientBoostingQuantileModel` wie in [`gbm_quantile`](../gbm_quantile/README.md), je ein Modell für P10, P50 und P90
- **Features:** `B2_DA` = B2 + Block `day_ahead_prices` ([`data.md`, Abschnitt 7](../../../../docs/data.md#merkmale)): CH-Preis von D−1 zur gleichen Uhrzeit, CH-Tagesmittel von D−1 und dessen Abstand zu DE-LU, FR, IT-Nord und AT. Quelle: Energy-Charts. Das Training beginnt am 02.01. statt am 01.01., weil der Preis von D−1 am ersten Tag fehlt
- **Auswahl:** dieselben vier Konfigurationen und Fenster wie `gbm_quantile`, also 4 × 3 + 4 `window_mean` = 16 Kandidaten. Der Vergleich der beiden Modelle zeigt damit nur den Effekt der Day-Ahead-Preise. Gewählt wird der kleinste mittlere tägliche Pinball-Loss über alle Validierungstage
- **Neutraining:** täglich
