# Reflexion

> Stand 16.12.2026, nach dem einmaligen Test (#53). Die Punkte in Abschnitt 2 haben wir gemeinsam im Team besprochen. Alle Zahlen im Detail stehen in der [Testevaluierung](05_test_evaluation.md).

## Kurzfassung

- Unser finales Modell, das kalibrierte Gradient Boosting, schlägt im Test auf September und Oktober die Referenz gesichert, mit einem Skill von 4.1 %. Gegenüber der einfachen Baseline B2 ist es nicht besser, obwohl es auf der Validierung klar vorne lag.
- Der Mehrwert liegt im Band zwischen P10 und P90, kaum im Median. Ohne die Kalibrierung hätte das Boosting die Referenz im Test nicht geschlagen.
- Anders machen würden wir vor allem fünf Dinge: früher Wissen über die Domäne aufbauen, die Auswertung vor dem ersten Modell festlegen, ein realistisches Ziel setzen, einen roten Faden halten und W&B konsequent nutzen oder weglassen.

## 1. Wo wir am Ende stehen

Am ersten Projekttag haben wir festgehalten, woran wir ein gutes Ergebnis erkennen. Gemessen daran haben wir unser Ziel zum Teil erreicht:

| Unser Kriterium vom 01.10.2026 | Was wir erreicht haben | |
|---|---|---|
| Reproduzierbare Prognosen | Jeder Schritt läuft mit einem Befehl, der Test ist mit einem Protokoll belegt | erreicht |
| Im Test sinnvolle Baselines schlagen | Referenz gesichert geschlagen (−0.123 ct/kWh, 95 %: −0.178 bis −0.045), B2 nicht | teilweise |
| Kalibrierte Unsicherheit | 77.6 % der Preise liegen im Band statt 80 %, im Oktober nur 71 % | knapp verfehlt |
| Erklären, wann das Modell versagt | Wir wissen, worauf es sich stützt (vor allem die Strahlung) und wo es schwach ist (short-Viertelstunden, steigendes Preisniveau) | teilweise |

Die wichtigste Erkenntnis aus dem Test ist für uns der Unterschied zur Validierung. Dort war unser Modell gesichert besser als B2, im Test nicht mehr. Ein Vorsprung, den man auf denselben Tagen findet, auf denen man auch ausgewählt hat, ist weniger wert, als er aussieht.

## 2. Was wir anders machen würden

### 2.1 Wir kannten die Domäne nicht

Keiner von uns hatte vorher mit Ausgleichsenergie zu tun. Begriffe wie Regelzone, Bilanzgruppe oder Einpreissystem mussten wir uns erst erarbeiten, und vieles haben wir erst unterwegs richtig verstanden. Ein Beispiel ist die Frage, welche Daten am Vortag um 11 Uhr vorliegen. Am Anfang gingen wir davon aus, dass die Swissgrid-Daten bis kurz vor der Prognose verfügbar sind. Erst am 22.10., also nach drei Wochen, war belegt, dass wir uns nur auf Daten bis Ende D−2 verlassen können. Und dass ausgerechnet der wichtigste Treiber des Preises, die Richtung der Regelzone, am Vortag kaum vorhersagbar ist, haben wir erst mit dem Regime-Modell gesehen.

**Beim nächsten Mal** würden wir die ersten Wochen gezielt in die Domäne investieren, vor allem in die Frage, was zum Zeitpunkt der Prognose bekannt ist, und offene Fragen früh gesammelt dem Owner stellen.

### 2.2 Die Struktur mussten wir uns selbst geben

Der Auftrag liess vieles offen: Datenquellen, Merkmale, Methode, Metrik und Validierung waren uns überlassen. Richtlinien gab es wenige, eine Struktur für das Vorgehen mussten wir selbst aufbauen. Das sieht man am Verlauf. Sechs Grundentscheide zu Daten, Metrik und Pipeline haben wir unterwegs angepasst, darunter die Hauptmetrik, die Referenz und die Testperiode ([Decision Log](06_decision_log.md)). Unsere erste Pipeline war zu optimistisch, Mitte November haben wir sie neu gebaut (#36). Für die Zusammenarbeit hatten wir schon früh klare Regeln mit Kanban und einer Definition of Ready und Done, für die Auswertung fehlte so etwas lange.

**Beim nächsten Mal** würden wir zuerst festlegen, wie wir bewerten: Perioden, Metrik, Referenz und gesperrte Testperiode. Erst danach käme das erste Modell.

### 2.3 Ein realistisch erreichbares Ziel

Unsere Fragen zu Beginn waren gross. Wir wollten richtungsspezifische Preise vorhersagen, Extrempreise verstehen und Regimewechsel erkennen. Mit der Zeit wurde klar, dass vieles davon am Vortag nicht möglich ist, weil die Richtung der Regelzone erst nach der Prognose entsteht. Wie gross diese Lücke ist, zeigt ein Vergleich aus der alten Pipeline: Wäre die Richtung bekannt, läge der Pinball-Loss 39 % unter der Referenz. Erreicht haben wir im Test 4 %.

**Beim nächsten Mal** würden wir früh ein messbares Ziel setzen, etwa die Referenz mit einem verlässlichen 80-%-Band zu schlagen, und jeden Ansatz daran messen. Genau das ist am Ende unser Ergebnis geworden, nur auf einem längeren Weg.

### 2.4 Der rote Faden kam spät

Wir haben viele Ideen parallel verfolgt: ein Regime-Modell, ein Quantil-LASSO mit Daten der Vortage, einen Bandit, eine Modellwahl pro Tageszeit und zuletzt die Day-Ahead-Preise. Hinter jedem Ansatz stand jemand aus dem Team, der ihn vorangetrieben und dokumentiert hat. Das hat uns weitergebracht, aber das Gesamtbild ging dabei manchmal verloren. Die Dokumentation lag lange verteilt in den Modellordnern und in `docs/`, erst kurz vor der Abgabe haben wir sie in eine durchgehende Struktur gebracht (#42). Dabei sind sich parallele Änderungen in die Quere gekommen.

**Beim nächsten Mal** würden wir früh festlegen, welche Geschichte der Schlussbericht erzählt, und jede neue Idee mit einer Hypothese und einem Abbruchkriterium daran binden.

### 2.5 Weights & Biases: ganz oder gar nicht

W&B haben wir am 11.10. eingerichtet, und der Code unterstützt es bis zum Testlauf. Wirklich genutzt haben wir es aber nur punktuell, zuletzt für die 12 Runs des Testlaufs. Nicht alle im Team kannten das Werkzeug, und der Aufwand schien uns für ein Projekt dieser Grösse zu hoch. So liegen unsere Ergebnisse heute an zwei Orten, grösstenteils als Dateien im Repository und zum Teil in W&B. Einen gemeinsamen Überblick über alle Läufe hatten wir nie.

**Beim nächsten Mal** würden wir uns zu Beginn festlegen: entweder alle Läufe konsequent in W&B, mit einer Einführung für alle, oder bewusst ohne.

## 3. Was nicht funktioniert hat

Einige Ansätze haben ihr Ziel verfehlt. Wir halten sie fest, weil sie zeigen, wo die Grenzen einer Prognose am Vortag liegen.

- **Nur Kalender (B1):** nicht besser als die Referenz, im Test sogar gesichert schlechter.
- **Regime-Modell:** Es schätzt zuerst die Richtung der Regelzone, die ist am Vortag aber kaum vorhersagbar. Im Test war es gesichert schlechter als B2.
- **Bandit und Modellwahl pro Tageszeit:** Die Modelle unterscheiden sich zu wenig, um laufend oder je Stunde das beste zu wählen.
- **Preise der Vortage und Day-Ahead-Preise:** Auf der Validierung brachten beide keinen Gewinn, weder im Quantil-LASSO (B3) noch im Gradient Boosting (#64).

Beim letzten Punkt gibt es eine Wendung, die wir noch nicht erklären können. Im Test lagen genau die Modelle mit Preisen der Vortage und mit Day-Ahead-Preisen vorne, vor allem im Oktober, als das Preisniveau stark anstieg. Wir haben trotzdem nicht gewechselt. Das finale Modell war vor dem Test festgelegt, und eine Auswahl nach dem Test hätte die Zahl geschönt. Ob das Preisniveau wirklich hilft, müsste man auf neuen Daten prüfen ([Testevaluierung, Abschnitt 7.4](05_test_evaluation.md#74-zwei-kontextmodelle-sind-besser-wir-wechseln-trotzdem-nicht)).

## 4. Grenzen

- **Kurze Datenbasis:** Das Einpreissystem gibt es erst seit Januar 2026. Der Test umfasst 61 Tage in einem Herbst, wie das Modell im Winter mit wenig Sonne abschneidet, wissen wir nicht.
- **Rückblick statt Betrieb:** Gerechnet haben wir mit finalen Preisen und archivierten Wetterprognosen. Im echten Betrieb wären am Vortag nur provisorische Preise bekannt.
- **Der Markt hat sich verändert:** Seit dem 04.11.2026 wird der Day-Ahead-Markt in Viertelstunden gehandelt. Das könnte Muster verändern, auf die sich unsere Modelle stützen.
- **Das Preisniveau stieg im Herbst:** Im Oktober lagen 21 % der Preise über P90 statt 10 %. Unsere Bänder lagen zu tief.

## 5. Was wir mitnehmen

- **Zu gute Zahlen muss man selbst finden.** Niemand sagt einem, dass die Validierung zu optimistisch ist. Bei uns zeigte es erst der Einbruch der ersten Pipeline im Test, danach haben wir die ganze Auswertung umgebaut.
- **Vorher festlegen, was zählt.** Weil das finale Modell vor dem Test im Protokoll stand, gab es nach dem Test kein Umentscheiden mehr. So ist unsere Testzahl ehrlich.
- **Eine einfache Referenz ist der wichtigste Massstab.** Ohne sie hätten wir manches Modell als Erfolg gewertet, das in Wirklichkeit nichts bringt.
- **Zusammenarbeit:** Issues, Pull Requests und Reviews haben die Qualität gesichert. Gestapelte Pull Requests und parallele Umbauten der Doku haben das Zusammenführen gegen Ende aber mühsam gemacht.

## 6. Wie es weitergehen könnte

- Prüfen, ob Informationen über das aktuelle Preisniveau wirklich helfen, mit einer neuen Auswahl und einem Test auf Daten ab November 2026
- Das Modell im Winter testen und prüfen, ob die Muster nach der Umstellung auf Viertelstunden bestehen bleiben
- Die Richtung der Regelzone kurz vor der Lieferung mit Intraday-Daten schätzen. Dort sehen wir das grösste Potenzial, allerdings nicht mehr für eine Prognose am Vortag

Details und Zahlen stehen in der [Testevaluierung](05_test_evaluation.md), in der [Explainability](04_models.md#explainability-des-finalen-modells) und im [Decision Log](06_decision_log.md).
