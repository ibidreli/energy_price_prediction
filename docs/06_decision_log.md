# **Decision Log**

## **1. Grundlagen**

Dieses Log hält die Entscheide fest, die dem Team überlassen waren. Was das Modul verlangt, steht in [`01_assignment.md`](01_assignment.md).

- **Begriffe** wie D, D−1, D−2, short und long stehen in [`00_domain.md`](00_domain.md#2-begriffe)
- **Datensätze** D1 bis D7 und **Feature-Sets** B1 bis B6 stehen in [`02_data_and_eda.md`](02_data_and_eda.md#1-datensätze)
- **Status** eines Entscheids ist gültig, angepasst (ersetzt einen früheren Entscheid) oder verworfen

## **2. Daten und Merkmale**

Details in [`02_data_and_eda.md`](02_data_and_eda.md).

| ID | Entscheid | Status | Daten | Begründung |
|---|---|---|---|---|
| 1 | Swissgrid-Daten nur bis Ende D−2 | angepasst | D1, D2 | Zuerst nahmen wir Daten bis D−1 10:30 an. Swissgrid aktualisiert aber nur einmal täglich, und ein fester Lag würde für späte Viertelstunden Werte nach 11:00 verwenden. Deshalb haben wir entschieden, nur Daten bis Ende D−2 zu nutzen und die Grenze als festen Zeitpunkt zu setzen |
| 2 | Wetterprognose an sechs PV-Standorten | gültig | D3 | Gemessenes Wetter wäre am Vortag nicht bekannt, die Sonne wirkt über die PV-Produktion, und übrige Wettervariablen bringen nichts zusätzlich. Deshalb haben wir entschieden, archivierte Prognosen der Strahlung an sechs Standorten mit viel PV-Leistung zu nutzen |
| 3 | Feiertage als Anteil der betroffenen Kantone | gültig | D4 | Nur wenige Feiertage gelten in der ganzen Schweiz. Deshalb haben wir entschieden, pro Tag einen Anteil zu rechnen und nicht nur Ja oder Nein |
| 4 | Stauseedaten in keinem Modell | verworfen | D5 | Der Füllstand wird nur einmal pro Woche gemeldet. Er ist damit für alle Viertelstunden einer Woche derselbe Wert und kann nicht erklären, warum der Preis von Viertelstunde zu Viertelstunde schwankt. Deshalb haben wir entschieden, die Datenquelle zu verwerfen und in keinem Modell hinzuzufügen |

## **3. Metrik und Referenz**

Details in [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md).

| ID | Entscheid | Status | Daten | Begründung |
|---|---|---|---|---|
| 5 | Prognose als Quantile P10, P50 und P90 | gültig | D1, D2 | Der Preis ist entweder hoch (Strom fehlt) oder tief (Strom im Überschuss), selten dazwischen. Ein Mittelwert mit Standardabweichung würde genau diesen seltenen Bereich vorhersagen. Deshalb haben wir entschieden, drei Quantile auszugeben. P50 ist die Prognose, und das Band von P10 bis P90, in dem der Preis mit 80 % Wahrscheinlichkeit liegt, ist das Konfidenzmass |
| 6 | Band von 80 % | gültig | D1 | Ein Band von 95 % wird von wenigen Extrempreisen bestimmt. Mit Daten aus nur einem Jahr gibt es davon zu wenige, um die Grenzen verlässlich zu schätzen und danach zu prüfen, ob das Band stimmt. Deshalb haben wir entschieden, das engere Band von 80 % zu wählen, bei dem genug Preise ausserhalb liegen, um beides zu können |
| 7 | Pinball-Loss als Hauptmetrik | angepasst | D1 | Zuerst nannte ein zweites Dokument den MAE als Hauptmetrik. Der MAE bewertet aber nur P50 und sagt nichts darüber, ob das Band stimmt. Deshalb haben wir entschieden, die Modelle nach dem Pinball-Loss zu wählen, der alle drei Quantile bewertet, und MAE, Abdeckung und Bandbreite zur Einordnung auszuweisen |
| 8 | Referenz aus den letzten 56 Tagen | angepasst | D1 | Zuerst war der Median der letzten Woche geplant. Die EDA zeigte, dass eine Woche zu wenige Werte liefert. Deshalb haben wir entschieden, die Quantile derselben Viertelstunde aus 56 Tagen als Referenz zu nehmen, die jedes Modell schlagen muss |
| 9 | Ein Modell gilt nur bei gesichertem Vorsprung als besser | gültig | D1 | Die Modelle liegen nahe beieinander. Ein kleiner Vorsprung im Durchschnitt kann Zufall sein, etwa wegen weniger besonders guter Tage. Deshalb haben wir entschieden, zusätzlich zu prüfen, ob ein Modell über die einzelnen Tage hinweg verlässlich besser ist, und nur dann von einem gesicherten Vorsprung zu sprechen |

## **4. Validierung und Pipeline**

Details in [`03_evaluation_and_pipeline.md`](03_evaluation_and_pipeline.md).

| ID | Entscheid | Status | Daten | Begründung |
|---|---|---|---|---|
| 10 | Tägliches Walk-forward | angepasst | alle | Das Modell soll nie Daten sehen, die am Prognosezeitpunkt noch nicht bekannt waren. Zuerst trainierten wir nur wöchentlich neu. Deshalb haben wir entschieden, jeden Liefertag D einzeln nachzustellen.<br>1) Training mit allen Daten bis Ende D−2<br>2) Prognose für die 96 Viertelstunden von D<br>3) Einen Tag weiterrücken und wiederholen |
| 11 | Testperiode September und Oktober, einmalig ausgewertet | angepasst | alle | Zuerst diente Juni bis August als Test. Diese Monate wurden aber mehrfach für Vergleiche benutzt, und die Ergebnisse waren zu optimistisch (jede Einstellung war die beste von vielen Kandidaten auf denselben Tagen). Deshalb haben wir entschieden, September und Oktober für Auswahl und Vergleich technisch zu sperren und erst nach Abschluss aller Modelle genau einmal auszuwerten |
| 12 | Trainingsfenster als Einstellung pro Modell | angepasst | alle | Zuerst gab es nur zwei feste Varianten. Alte Daten können einen Markt beschreiben, den es so nicht mehr gibt, kurze Fenster enthalten zu wenig. Deshalb haben wir entschieden, die Länge des Fensters pro Modell auf der Validierung zu wählen |
| 13 | Vergleich auf identischen Viertelstunden | gültig | alle | An einzelnen Tagen fehlen Eingangsdaten, etwa die Wetterprognose. Würde jedes Modell auf seinen eigenen Tagen bewertet, wären die Ergebnisse nicht vergleichbar. Deshalb haben wir entschieden, nur Tage zu werten, für die alle Modelle eine vollständige Prognose liefern |
| 14 | Experiment-Tracking mit W&B nicht weiterverfolgt | verworfen | keine | Geplant war, alle Läufe zentral in W&B zu erfassen. Der Aufwand war für ein Projekt dieser Grösse unverhältnismässig, und nur ein Teammitglied (Luca) kannte das Werkzeug |

## **5. Modelle**

Details in [`04_models.md`](04_models.md).

| ID | Modell (Code) | Entscheid | Feature-Set | Status | Begründung |
|---|---|---|---|---|---|
| 15 | `baseline_model` | Nur als Vergleich behalten | B1 | verworfen | Der Kalender allein sagt nicht mehr als die Referenz. Deshalb haben wir entschieden, B1 nur als Vergleich zu behalten |
| 16 | `baseline_model` | Als zweiter Massstab neben der Referenz | B2 | gültig | Die Sonnenprognose bringt neue Information. Der Vorsprung auf die Referenz ist klein, das Modell aber einfach erklärbar. Deshalb haben wir entschieden, B2 als zweiten Massstab zu führen |
| 17 | `gbm_quantile` | Als Hauptmodell geführt | B2 | gültig | Die Sonne wirkt je nach Uhrzeit und Saison anders auf den Preis. Ein lineares Modell bildet solche Wechselwirkungen nur ab, wenn man sie von Hand vorgibt, das Gradient Boosting findet sie selbst. Es nutzt dieselben Merkmale wie die Baseline, der Vergleich zeigt also nur die Wirkung der Modellform, und es bleibt erklärbar, weil sich die Wichtigkeit der Merkmale ausweisen lässt. Es schlägt die Referenz gesichert. Deshalb haben wir entschieden, es als Hauptmodell zu führen |
| 18 | `calibrated_bands` | Gradient Boosting kalibriert verwenden | wie Basismodell | gültig | Zwischen P10 und P90 lagen weniger Preise als die vorgesehenen 80 %, die Bänder waren also zu schmal. Eine Bilanzgruppe schätzt mit dem Band ihr Preisrisiko ab und muss sich darauf verlassen können. Die Kalibrierung misst, wie oft und wie weit die Preise der letzten Wochen ausserhalb lagen, und verschiebt P10 und P90 getrennt um diesen Betrag. P50 bleibt unverändert. Deshalb haben wir entschieden, das Gradient Boosting kalibriert zu verwenden |
| 19 | `regime_mixture` | Nicht übernommen | B2 | verworfen | Ist die Regelzone short, gilt der hohe Preis A, ist sie long, der tiefe Preis B. Das Modell schätzt zuerst die Wahrscheinlichkeit für short und sagt den Preis dann je Richtung getrennt vorher. Die Richtung entsteht aber aus Prognosefehlern der Bilanzgruppen und aus dem Intraday-Handel, also nach 11:00 am Vortag, und ist dann kaum vorhersagbar. Deshalb haben wir entschieden, das Modell nicht zu übernehmen |
| 20 | `quantile_lasso` | Nicht übernommen, kein Sequenzmodell | B2 bis B4 | verworfen | Das Modell prüft, ob Preisniveau und Systembilanz der Vortage helfen. Dasselbe Modell wurde dafür mit und ohne diese Merkmale auf denselben Validierungstagen verglichen. Mit den Vortagsdaten war es nicht besser. Deshalb haben wir entschieden, es nicht zu übernehmen und kein Sequenzmodell zu bauen, das auf genau diese Vergangenheit setzt |
| 21 | `exploration/bandit` | Nicht weiterverfolgt | bestehende Modelle | verworfen | Der Bandit wählt laufend das beste Modell. Die Modelle unterscheiden sich aber zu wenig, um daraus einen Vorteil zu ziehen. Deshalb haben wir entschieden, den Ansatz nicht weiterzuverfolgen |
| 22 | `time_router` | Nicht übernommen | bestehende Modelle | verworfen | Jede Tageszeit sollte ihr bestes Modell erhalten. Welches Modell wann besser ist, blieb aber nicht stabil. Deshalb haben wir entschieden, den Ansatz nicht zu übernehmen |
| 23 | alle Modelle | B2 als Standard-Feature-Set | B2 | gültig | Nur die Sonnenprognose hat in den Tests geholfen. Deshalb haben wir entschieden, alle Modelle auf B2 aufzubauen. B3 und B4 wurden nur im `quantile_lasso` geprüft, die Day-Ahead-Preise im `gbm_day_ahead` (Entscheid 24) |
| 24 | `gbm_day_ahead` | Nicht übernommen | `B2_DA` | verworfen | Die Day-Ahead-Preise von D−1 (D6) sind um 11:00 bekannt und zeigen das aktuelle Preisniveau am Markt. Dasselbe Gradient Boosting wurde dafür mit und ohne diese Preise auf denselben Validierungstagen verglichen. Mit den Preisen war es nicht besser, auch nicht zusammen mit Last, Solar und Wind (D7). Deshalb haben wir entschieden, das Modell nicht zu übernehmen und bei B2 zu bleiben |
| 25 | `calibrated_bands` | Finales Modell vor dem Test festgelegt und danach nicht gewechselt | B2 | gültig | Wer nach dem Test das beste Modell wählt, macht den Test wieder zur Auswahl, und dessen Zahl wäre zu optimistisch. Im Test war das Quantil-LASSO mit Daten der Vortage gesichert besser, aber nur auf 61 Tagen im Herbst mit steigendem Preisniveau und als eines von zehn verglichenen Modellen. Deshalb haben wir entschieden, das kalibrierte Gradient Boosting vor dem Test festzulegen und danach nicht zu wechseln |
| 26 | Explainability (`evaluation/explain.py`) | Merkmale über alle Validierungstage mischen | B2 | gültig | Für die Permutation Importance wird eine Merkmalsgruppe gemischt und der Anstieg des Pinball-Loss gemessen. Innerhalb eines Tages sind Wochenende und Feiertage konstant, Mischen hätte dort nie eine Wirkung. Deshalb haben wir entschieden, über alle Validierungstage zu mischen, wobei jede Zeile bei ihrem Tagesmodell bleibt |
