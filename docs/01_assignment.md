# Auftrag und Umsetzung

Das Modul verlangt ein Modell, das den Schweizer Ausgleichsenergiepreis vorhersagt und zu jeder Vorhersage die Unsicherheit angibt. Dieses Dokument listet die Vorgaben des Moduls auf und zeigt für jede, wie wir sie umgesetzt haben und wo das im Repository steht. Die Quelle steht in der Kapitelüberschrift. Eine Vorgabe, die in mehreren Quellen vorkommt, steht nur einmal.

**Rahmen, mit Flavio Müller festgelegt**

- Prognose am Vortag um 11:00 für alle 96 Viertelstunden des Liefertags
- Nur Daten ab 01.01.2026, weil seit 2026 das Einpreissystem gilt
- Zielgrösse ist ein Preis pro Viertelstunde. „Positive und negative Ausgleichsenergie“ meint die Richtung der Abweichung, nicht das Vorzeichen des Preises
- Datenquellen, Merkmale, Methode, Metrik und Validierung waren dem Team überlassen

## 1. Auftrag (Porträt und Spaces)

| Vorgabe | Umsetzung | Wo |
|---|---|---|
| Domäne einarbeiten: Akteure, Mechanismen und Treiber des Preises verstehen | Ausgangslage, Begriffe, Akteure, Prozess und Einflussgrössen in eigenen Worten | [`00_domain.md`](00_domain.md) |
| Neue Datenquellen suchen und analysieren | Zum vorgegebenen Preis kommen Regelzonenbilanz, Wetterprognosen, Feiertage, PV-Register, Stauseen, Day-Ahead-Preise und Last | [`02_data_and_eda.md`](02_data_and_eda.md#1-datensätze) |
| Einflussgrössen identifizieren, zum Beispiel Wetter, Netzlast und Feiertage | Sonnenprognose und Feiertage sind im Modell. Day-Ahead-Preise und Netzlast sind erhoben und geprüft, sie verbessern das Modell nicht | [`00_domain.md`](00_domain.md#5-einflussgrössen), [`02_data_and_eda.md`](02_data_and_eda.md#6-von-der-analyse-zu-den-feature-sets) |
| Modell, das den Ausgleichsenergiepreis für zukünftige Zeitpunkte vorhersagt, mit verschiedenen Ansätzen | Prognose für jede Viertelstunde des Folgetags. Verglichen sind Referenz, lineare Quantilregression, Gradient Boosting, Regime-Modell und Quantil-LASSO. Finales Modell ist das kalibrierte Gradient Boosting | [`04_models.md`](04_models.md#ergebnisse-im-vergleich) |
| Konfidenzmass pro Vorhersage | Jedes Modell gibt P10, P50 und P90 aus. Das Band von P10 bis P90 ist das Konfidenzmass | [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md#1-ausgabe-und-metriken) |
| Muster, Saisonalität und Anomalien in den Preisen untersuchen | Tagesprofil, Muster innerhalb der Stunde und ein Bruch im Frühling. Extrempreise sind an die Richtung der Regelzone gebunden | [`02_data_and_eda.md`](02_data_and_eda.md#5-explorative-analyse) |
| Verhalten der Preise an Feiertagen untersuchen | Tiefer und öfter negativ, wie verstärkte Sonntage. Mit fünf Feiertagen nicht gesichert | [`02_data_and_eda.md`](02_data_and_eda.md#55-feiertage) |
| Zeitreihen finden, die mit den Preisen korreliert sind | Systembilanz stark, Sonnenprognose deutlich, Preise der Vortage schwach | [`02_data_and_eda.md`](02_data_and_eda.md#5-explorative-analyse) |
| Resultate reflektieren und einordnen, als Markdown oder Notebook | Reflexion des Projekts mit negativen Ergebnissen, Grenzen und dem, was wir anders machen würden. Der Test ist zusätzlich eigens reflektiert | [`07_reflection.md`](07_reflection.md), [`05_test_evaluation.md`](05_test_evaluation.md#7-reflexion) |

## 2. Lernziele und Methoden (Bewertungsbogen und Porträt)

| Vorgabe | Umsetzung | Wo |
|---|---|---|
| Datenquellen nach ihrer Verfügbarkeit im zeitlichen Ablauf der Vorhersage beurteilen | Für jede Quelle ist festgelegt, was am Vortag um 11:00 bekannt ist. Tests verhindern, dass ein Modell spätere Daten sieht | [`02_data_and_eda.md`](02_data_and_eda.md#2-regel-gegen-data-leakage) |
| Qualität der Daten prüfen | Prüfung auf Lücken, Duplikate, Zeitumstellung und Extremwerte | [`02_data_and_eda.md`](02_data_and_eda.md#3-aufbereitung-und-datenqualität) |
| Daten geeignet speichern und verarbeiten, Wahl begründen | Rohdaten bleiben unverändert, jeder Abruf wird als Version gespeichert, `make data` baut die Tabellen | [`02_data_and_eda.md`](02_data_and_eda.md#3-aufbereitung-und-datenqualität) |
| Methode begründet wählen, passend zu Fragestellung und Datenlage | Jeder Entscheid zu Daten, Metrik, Pipeline und Modell steht mit Begründung im Decision Log | [`06_decision_log.md`](06_decision_log.md) |
| Vergleich und Beurteilung der Modellansätze festhalten | Alle Modelle auf denselben Viertelstunden, mit derselben Metrik und gegen eine Referenz. Der einmalige Test auf September und Oktober ist ausgewertet | [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md#5-regeln-für-einen-fairen-vergleich), [`04_models.md`](04_models.md#test-auf-september-und-oktober) |
| Negative Ergebnisse dokumentieren, mit Erklärung | Verworfene Ansätze stehen mit Begründung im Decision Log, zum Beispiel Regime-Modell, Quantil-LASSO und Bandit | [`06_decision_log.md`](06_decision_log.md#5-modelle), [`02_data_and_eda.md`](02_data_and_eda.md#56-was-nicht-geholfen-hat) |

Das Porträt schlägt Methoden vor, die Liste ist nicht abschliessend. Die Tabelle zeigt, was wir aus jedem Vorschlag gemacht haben.

| Vorschlag | Umsetzung | Wo |
|---|---|---|
| Gradient Boosted Trees | umgesetzt als `gbm_quantile`, unser Hauptmodell | [`04_models.md`](04_models.md#gradient-boosting) |
| Zeitreihenmodelle wie Prophet oder SARIMAX | nicht umgesetzt. Tagesprofil und Feiertage sind über die Referenz und die Kalendermerkmale abgebildet | [`04_models.md`](04_models.md#baseline) |
| Quantile Regression, Bayesian Regression | umgesetzt als lineare Quantilregression (`baseline_model`, `quantile_lasso`) und als Quantil-Loss im Gradient Boosting | [`04_models.md`](04_models.md#quantil-lasso) |
| Neuronale Netze wie LSTM | nicht umgesetzt. Die Daten reichen erst seit Januar 2026 zurück, und die Daten der Vortage brachten im `quantile_lasso` keinen Mehrwert | [`06_decision_log.md`](06_decision_log.md#5-modelle) |
| Ensemble-Ansätze | Mittel über mehrere Trainingsfenster umgesetzt. Bandit und Modellwahl pro Tageszeit geprüft und verworfen | [`04_models.md`](04_models.md#bandit-über-die-modelle) |

## 3. Abgaben (Porträt)

| Vorgabe | Umsetzung | Wo |
|---|---|---|
| Veröffentlichtes GitHub-Repository | Das Repository ist öffentlich. Abgabe ist der Stand des Default-Branch am 20.12.2026 | [README](../README.md) |
| Strukturierter Code | Python-Paket `src/energy_price` mit Tests und `Makefile` | [README](../README.md#code) |
| README mit Ausführungshinweisen | Management Summary, Setup und Befehle der Pipeline | [README](../README.md#setup) |
| Visualisierte Resultate | Grafiken zur Analyse, zu jedem Modell, zum Test und zur Explainability | [`02_data_and_eda.md`](02_data_and_eda.md), [`04_models.md`](04_models.md) |
| Präsentation und Verteidigung | 14. und 15.01.2027 | |
