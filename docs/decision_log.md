# **Decision Log**

## **1. Ausgangslage**

### **Auftrag**

Das Modul verlangt eine Prognose der Schweizer Ausgleichsenergiepreise mit einem Konfidenzmass pro Vorhersage. Mit dem Coach wurde der Rahmen dafür festgelegt.

- **Zielgrösse:** Ausgleichsenergiepreis pro Viertelstunde, im Einpreissystem derselbe Preis für beide Richtungen
- **Zeitpunkt:** am Vortag um 11:00
- **Horizont:** alle 96 Viertelstunden des Liefertags
- **Datenbasis:** nur ab 01.01.2026 (Einpreissystem)

Datenquellen, Merkmale, Methode, Metrik und Validierung waren dem Team überlassen. Diese Entscheide stehen in diesem Log.

### **Begriffe**

- **D:** Liefertag
- **D−1:** Vortag, an dem um 11:00 die Prognose entsteht
- **D−2:** Tag davor, letzter Tag mit bekannten Swissgrid-Daten
- **Konfidenzmass:** Band von P10 bis P90, in dem der Preis mit 80 % Wahrscheinlichkeit liegt
- **short und long:** der Regelzone fehlt Strom (short) oder sie hat Überschuss (long)
- **Status:** gültig, angepasst (ersetzt einen früheren Entscheid), verworfen oder offen

### **Datensätze**

| ID | Datensatz | Quelle |
|---|---|---|
| D1 | Ausgleichsenergiepreis (Zielgrösse) | Swissgrid |
| D2 | Regelzonenbilanz | Swissgrid |
| D3 | Wetterprognosen an sechs Standorten | ECMWF |
| D4 | Feiertage und PV-Leistung je Kanton | Kantone, BFE |
| D5 | Stauseen | BFE |
| D6 | Day-Ahead-Preise | Energy-Charts (anstelle von ENTSO-E) |
| D7 | Last- und Erzeugungsprognosen | Energy-Charts (anstelle von ENTSO-E) |

### **Feature-Sets**

| Set | Inhalt | Datensätze |
|---|---|---|
| B1 | Kalender | D4 |
| B2 | B1 plus Sonnenprognose | D3, D4 |
| B3 | B2 plus Preisniveau bis D−2 | D1, D3, D4 |
| B4 | B3 plus Systembilanz bis D−2 und Bewölkung | D1 bis D4 |
| B5 | B4 plus Day-Ahead-Preise | D1 bis D4, D6 |
| B6 | B5 plus Last | D1 bis D4, D6, D7 |

## **2. Daten und Merkmale**

| ID | Entscheid | Status | Daten | Begründung |
|---|---|---|---|---|
| 1 | Swissgrid-Daten nur bis Ende D−2 | angepasst | D1, D2 | Zuerst nahmen wir Daten bis D−1 10:30 an. Swissgrid aktualisiert aber nur einmal täglich, und ein fester Lag würde für späte Viertelstunden Werte nach 11:00 verwenden. Deshalb haben wir entschieden, nur Daten bis Ende D−2 zu nutzen und die Grenze als festen Zeitpunkt zu setzen |
| 2 | Wetterprognose an sechs PV-Standorten | gültig | D3 | Gemessenes Wetter wäre am Vortag nicht bekannt, die Sonne wirkt über die PV-Produktion, und übrige Wettervariablen bringen nichts zusätzlich. Deshalb haben wir entschieden, archivierte Prognosen der Strahlung an sechs Standorten mit viel PV-Leistung zu nutzen |
| 3 | Feiertage als Anteil der betroffenen Kantone | gültig | D4 | Nur wenige Feiertage gelten in der ganzen Schweiz. Deshalb haben wir entschieden, pro Tag einen Anteil zu rechnen und nicht nur Ja oder Nein |
| 4 | Stauseedaten in keinem Modell | verworfen | D5 | Der Füllstand wird nur einmal pro Woche gemeldet. Er ist damit für alle Viertelstunden einer Woche derselbe Wert und kann nicht erklären, warum der Preis von Viertelstunde zu Viertelstunde schwankt. Deshalb haben wir entschieden, die Datenquelle zu verwerfen und in keinem Modell hinzuzufügen |
| 5 | Day-Ahead-Preise und Last über Energy-Charts | offen | D6, D7 | folgt nach #64 |

## **3. Metrik und Referenz**

| ID | Entscheid | Status | Daten | Begründung |
|---|---|---|---|---|
| 6 | Prognose als Quantile P10, P50 und P90 | gültig | D1, D2 | Der Preis ist entweder hoch (Strom fehlt) oder tief (Strom im Überschuss), selten dazwischen. Ein Mittelwert mit Standardabweichung würde genau diesen seltenen Bereich vorhersagen. Deshalb haben wir entschieden, drei Quantile auszugeben. P50 ist die Prognose, und das Band von P10 bis P90, in dem der Preis mit 80 % Wahrscheinlichkeit liegt, ist das Konfidenzmass |
| 7 | Band von 80 % | gültig | D1 | Ein Band von 95 % wird von wenigen Extrempreisen bestimmt. Mit Daten aus nur einem Jahr gibt es davon zu wenige, um die Grenzen verlässlich zu schätzen und danach zu prüfen, ob das Band stimmt. Deshalb haben wir entschieden, das engere Band von 80 % zu wählen, bei dem genug Preise ausserhalb liegen, um beides zu können |
| 8 | Pinball-Loss als Hauptmetrik | angepasst | D1 | Zuerst nannte ein zweites Dokument den MAE als Hauptmetrik. Der MAE bewertet aber nur P50 und sagt nichts darüber, ob das Band stimmt. Deshalb haben wir entschieden, die Modelle nach dem Pinball-Loss zu wählen, der alle drei Quantile bewertet, und MAE, Abdeckung und Bandbreite zur Einordnung auszuweisen |
| 9 | Referenz aus den letzten 56 Tagen | angepasst | D1 | Zuerst war der Median der letzten Woche geplant. Die EDA zeigte, dass eine Woche zu wenige Werte liefert. Deshalb haben wir entschieden, die Quantile derselben Viertelstunde aus 56 Tagen als Referenz zu nehmen, die jedes Modell schlagen muss |
| 10 | Ein Modell gilt nur bei gesichertem Vorsprung als besser | gültig | D1 | Die Modelle liegen nahe beieinander. Ein kleiner Vorsprung im Durchschnitt kann Zufall sein, etwa wegen weniger besonders guter Tage. Deshalb haben wir entschieden, zusätzlich zu prüfen, ob ein Modell über die einzelnen Tage hinweg verlässlich besser ist, und nur dann von einem gesicherten Vorsprung zu sprechen |

## **4. Validierung und Pipeline**

| ID | Entscheid | Status | Daten | Begründung |
|---|---|---|---|---|
| 11 | Tägliches Walk-forward | angepasst | alle | Das Modell soll nie Daten sehen, die am Prognosezeitpunkt noch nicht bekannt waren. Zuerst trainierten wir nur wöchentlich neu. Deshalb haben wir entschieden, jeden Liefertag D einzeln nachzustellen.<br>1) Training mit allen Daten bis Ende D−2<br>2) Prognose für die 96 Viertelstunden von D<br>3) Einen Tag weiterrücken und wiederholen |
| 12 | Testperiode September und Oktober, einmalig ausgewertet | angepasst | alle | Zuerst diente Juni bis August als Test. Diese Monate wurden aber mehrfach für Vergleiche benutzt, und die Ergebnisse waren zu optimistisch (jede Einstellung war die beste von vielen Kandidaten auf denselben Tagen). Deshalb haben wir entschieden, September und Oktober für Auswahl und Vergleich technisch zu sperren und erst nach Abschluss aller Modelle genau einmal auszuwerten |
| 13 | Trainingsfenster als Einstellung pro Modell | angepasst | alle | Zuerst gab es nur zwei feste Varianten. Alte Daten können einen Markt beschreiben, den es so nicht mehr gibt, kurze Fenster enthalten zu wenig. Deshalb haben wir entschieden, die Länge des Fensters pro Modell auf der Validierung zu wählen |
| 14 | Vergleich auf identischen Viertelstunden | gültig | alle | An einzelnen Tagen fehlen Eingangsdaten, etwa die Wetterprognose. Würde jedes Modell auf seinen eigenen Tagen bewertet, wären die Ergebnisse nicht vergleichbar. Deshalb haben wir entschieden, nur Tage zu werten, für die alle Modelle eine vollständige Prognose liefern |
| 15 | Experiment-Tracking mit W&B nicht weiterverfolgt | verworfen | keine | Geplant war, alle Läufe zentral in W&B zu erfassen. Der Aufwand war für ein Projekt dieser Grösse unverhältnismässig, und nur ein Teammitglied (Luca) kannte das Werkzeug |

## **5. Modelle**

| ID | Modell (Code) | Entscheid | Feature-Set | Status | Begründung |
|---|---|---|---|---|---|
| 16 | `baseline_model` | Nur als Vergleich behalten | B1 | verworfen | Der Kalender allein sagt nicht mehr als die Referenz. Deshalb haben wir entschieden, B1 nur als Vergleich zu behalten |
| 17 | `baseline_model` | Als zweiter Massstab neben der Referenz | B2 | gültig | Die Sonnenprognose bringt neue Information. Der Vorsprung auf die Referenz ist klein, das Modell aber einfach erklärbar. Deshalb haben wir entschieden, B2 als zweiten Massstab zu führen |
| 18 | `gbm_quantile` | Als Hauptmodell geführt | B2 | gültig | Die Sonne wirkt je nach Uhrzeit und Saison anders auf den Preis. Ein lineares Modell bildet solche Wechselwirkungen nur ab, wenn man sie von Hand vorgibt, das Gradient Boosting findet sie selbst. Es nutzt dieselben Merkmale wie die Baseline, der Vergleich zeigt also nur die Wirkung der Modellform, und es bleibt erklärbar, weil sich die Wichtigkeit der Merkmale ausweisen lässt. Es schlägt die Referenz gesichert. Deshalb haben wir entschieden, es als Hauptmodell zu führen |
| 19 | `calibrated_bands` | Gradient Boosting kalibriert verwenden | wie Basismodell | gültig | Zwischen P10 und P90 lagen weniger Preise als die vorgesehenen 80 %, die Bänder waren also zu schmal. Eine Bilanzgruppe schätzt mit dem Band ihr Preisrisiko ab und muss sich darauf verlassen können. Die Kalibrierung misst, wie oft und wie weit die Preise der letzten Wochen ausserhalb lagen, und verschiebt P10 und P90 getrennt um diesen Betrag. P50 bleibt unverändert. Deshalb haben wir entschieden, das Gradient Boosting kalibriert zu verwenden |
| 20 | `regime_mixture` | Nicht übernommen | B2 | verworfen | Ist die Regelzone short, gilt der hohe Preis A, ist sie long, der tiefe Preis B. Das Modell schätzt zuerst die Wahrscheinlichkeit für short und sagt den Preis dann je Richtung getrennt vorher. Die Richtung entsteht aber aus Prognosefehlern der Bilanzgruppen und aus dem Intraday-Handel, also nach 11:00 am Vortag, und ist dann kaum vorhersagbar. Deshalb haben wir entschieden, das Modell nicht zu übernehmen |
| 21 | `quantile_lasso` | Nicht übernommen, kein Sequenzmodell | B2 bis B4 | verworfen | Das Modell prüft, ob Preisniveau und Systembilanz der Vortage helfen. Dasselbe Modell wurde dafür mit und ohne diese Merkmale auf denselben Validierungstagen verglichen. Mit den Vortagsdaten war es nicht besser. Deshalb haben wir entschieden, es nicht zu übernehmen und kein Sequenzmodell zu bauen, das auf genau diese Vergangenheit setzt |
| 22 | `exploration/bandit` | Nicht weiterverfolgt | bestehende Modelle | verworfen | Der Bandit wählt laufend das beste Modell. Die Modelle unterscheiden sich aber zu wenig, um daraus einen Vorteil zu ziehen. Deshalb haben wir entschieden, den Ansatz nicht weiterzuverfolgen |
| 23 | `time_router` | Nicht übernommen | bestehende Modelle | verworfen | Jede Tageszeit sollte ihr bestes Modell erhalten. Welches Modell wann besser ist, blieb aber nicht stabil. Deshalb haben wir entschieden, den Ansatz nicht zu übernehmen |
| 24 | alle Modelle | B2 als Standard-Feature-Set | B2 | gültig | Nur die Sonnenprognose hat in den Tests geholfen. Deshalb haben wir entschieden, alle Modelle auf B2 aufzubauen. B3 und B4 wurden nur im `quantile_lasso` geprüft |
| 25 | bestes Modell | Day-Ahead-Preise und Last prüfen | B5, B6 | offen | folgt nach #64 |
| 26 | Endmodell | offen | offen | offen | folgt nach #64 und Test (#53) |
