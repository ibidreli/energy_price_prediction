# Reflexion

> Stand: 2026-12-05. Zahlen der neuen Pipeline aus PR #58 (#51), Validierung 01.04. bis 31.08.2026, 152 Tage, identische Viertelstunden. Wird nach dem Test (#53) und der Auswertung von ENTSO-E (#37) ergänzt und beim Umbau von `docs/` (#42) zu `06_reflection.md`. Die Reflexion des Testlaufs steht eigenständig in [`test_evaluation.md`](test_evaluation.md) (14.12.2026).

## 1. Negative Ergebnisse

Mehrere Ansätze haben ihr vorab festgelegtes Ziel verfehlt. Wir dokumentieren sie, weil sie zeigen, wo die Grenzen einer Prognose am Vortag liegen.

### Kalender allein schlägt die Referenz nicht

- Baseline B1 erreicht einen Pinball-Loss von 3.309 gegenüber 3.301 der Referenz
- Erst mit der Sonnenprognose (B2) liegt die Baseline darunter (3.248), der Vorsprung ist aber nicht gesichert (−0.053, 95 %: −0.105 bis +0.003)
- Die Quantile der letzten 56 Tage je Viertelstunde sind ein starker Massstab, weil sie Tagesprofil und aktuelles Preisniveau schon enthalten

### Das Regime-Modell wird nicht übernommen

Details in [`regime_mixture`](../src/energy_price/models/regime_mixture/README.md) (#16).

- In der neuen Pipeline 3.252, gegenüber B2 +0.004 (95 %: −0.017 bis +0.032), also nicht besser als die Baseline
- Mit bekannter Richtung der Regelzone läge der Pinball-Loss 39 % unter der Referenz. Am Vortag ist die Richtung aber kaum vorhersagbar (AUC 0.62), das Modell nutzt nur rund 7 % der möglichen Verbesserung (alte Pipeline, Diagnose in der neuen Pipeline noch offen)
- Der wichtigste Treiber des Preises, der Sprung zwischen Preis A und Preis B, ist um D−1 11:00 also weitgehend Zufall

### Preise und Systembilanz bis D−2 helfen nicht

Details in [`quantile_lasso`](../src/energy_price/models/quantile_lasso/README.md) (#27).

- Das Quantil-LASSO mit Preisniveau bis D−2 (`B3`) ist mit 3.264 und MAE 9.879 schlechter als dasselbe Modell nur mit Kalender und Sonne (3.256, MAE 9.779)
- Die Vergangenheit des Preises trägt am Vortag kaum Information. Das spricht auch gegen ein Sequenzmodell
- **Nach dem Test (#53) gilt das nur für die Validierung:** Im September und Oktober, als das Preisniveau stark stieg, war genau dieses Modell (`quantile_lasso_d2`) mit 2.814 das beste. Die Erklärung ist eine Vermutung nach dem Test ([Testevaluierung](test_evaluation.md#73-im-oktober-stieg-das-preisniveau))

### Der Bandit wird nicht weiterverfolgt

Details in [`bandit`](exploration/bandit/README.md) (#21).

- Laufend zwischen den Modellen zu wählen bringt keinen Vorteil (3.207 gegenüber 3.163 des Gradient Boosting, alte Pipeline). Der Bandit wählte fast zufällig
- Die zusätzliche Komplexität ist nicht gerechtfertigt

### Eine feste Modellwahl pro Tageszeit bringt keinen gesicherten Vorteil

Details in #25.

- Der feste Gewinner pro Stunde war 0.99 % schlechter als das Gradient Boosting, pro Viertelstunde 0.52 % (alte Pipeline)
- Die Unterschiede zwischen den Modellen je Tageszeit sind zu klein und zu wenig stabil, um sie vorab auszunutzen

## 2. Grenzen

### Kurze Datenbasis

- Das Einpreissystem gilt erst seit 01.01.2026. Januar bis März dienen nur dem Training, April bis August der Validierung, September und Oktober dem Test
- Der Test umfasst zwei statt der empfohlenen mindestens zwölf Monate (Lago et al. 2021). Alle Ergebnisse stammen aus Frühling bis Herbst, ob sie im Winter mit wenig Sonne gelten, ist offen

### Die Validierungszahlen sind optimistisch

- Jedes `CHOSEN` ist das beste von bis zu 48 Kandidaten auf denselben Tagen
- Die alte Pipeline zeigt, wie gross dieser Effekt ist. Das Regime-Modell lag im Tuning 3.7 % vor der Referenz und im Test 0.8 % dahinter, das Gradient Boosting fiel von 4.05 % auf 1.20 %
- Eine unverzerrte Zahl liefert erst der einmalige Test auf September und Oktober (#53). Er bestätigt den Effekt: Das kalibrierte Gradient Boosting hält seinen Skill zur Referenz (4.1 %), sein Vorsprung auf B2 schrumpft aber auf 0.3 % und ist nicht mehr gesichert ([Testevaluierung](test_evaluation.md))

### Die Unterschiede sind klein

- Das beste Modell, das kalibrierte Gradient Boosting, liegt 3.4 % unter der Referenz (−0.111, 95 %: −0.172 bis −0.050) und 1.8 % unter B2. Nur hier und beim unkalibrierten Gradient Boosting schliessen beide Intervalle die Null aus
- Der Median ist kaum besser zu treffen. Der MAE sinkt von 9.943 (Referenz) nur auf 9.773, der Gewinn liegt vor allem bei P10 und P90

### Die Prognosequalität nimmt über den Sommer ab

- Ohne Kalibrierung fällt die Abdeckung von rund 80 % im Mai auf 73 bis 74 % im August, der Pinball-Loss steigt
- Im August liegen B2 und das Regime-Modell sogar über der Referenz
- Die Ursache ist nicht geklärt

### Rückblick statt echter Betrieb

- Bewertet wird mit finalen Preisen. Um 11:00 wären nur provisorische Preise bekannt gewesen, der Rückblick ist deshalb leicht zu optimistisch
- Die EDA hat Systembilanz und Wetter aus September und Oktober betrachtet, nie aber Preise. Der Test heisst deshalb „Testperiode mit Vorbehalt“

### Der Markt hat sich während des Projekts verändert

- Seit dem Liefertag 04.11.2026 wird der Schweizer Day-Ahead-Markt in Viertelstunden gehandelt
- Das systematische Kippen der Systembilanz innerhalb der Stunde (H8) lag vorher mit 38.6 MW über der Rauschgrenze (32.2 MW), nachher mit 18.8 MW darunter (23.0 MW). Das Profil hängt mit dem vorherigen nicht mehr zusammen (Korrelation −0.25)
- Die Fenster sind mit 9 und 11 Tagen kurz, und auch der Test liegt noch vor der Umstellung. Trifft der Effekt zu, beschreiben unsere Modelle teilweise einen Markt, den es so nicht mehr gibt

### Fehlende Informationen

- Last- und Erzeugungsprognosen sowie Day-Ahead-Preise von ENTSO-E sind erhoben, aber noch nicht ausgewertet (#37)
- Was die Richtung bestimmt, entsteht erst nach D−1 11:00 (Intraday-Handel, aktuelle Systembilanz)

## 3. Lehren

### Eine zu optimistische Auswertung muss man selbst finden

- Die erste Pipeline wählte auf April und Mai, verglich auf Juni bis August und trainierte wöchentlich neu. Der Abfall vom Tuning zum Test zeigte, dass diese Zahlen zu optimistisch waren, und Juni bis August waren durch wiederholte Vergleiche nicht mehr blind
- Wir haben die Pipeline deshalb auf ein tägliches Walk-forward mit gesperrter Testperiode umgebaut (#36), nach den Empfehlungen von Lago et al. (2021)

### Vorab festgelegte Kriterien schützen vor Schönfärben

- Auswahlregel, Raster und `CHOSEN` wurden vor den Läufen festgelegt, die Testperiode ist im Code gesperrt und wird genau einmal ausgewertet
- Nur deshalb sind die verfehlten Ziele sichtbar und die Testzahlen glaubwürdig

### Eine einfache Referenz ist der wichtigste Massstab

- Ohne die Referenz hätten wir B1 und B2 als Erfolg gewertet
- Jedes Modell wird gegen dieselbe Referenz, dieselben Viertelstunden und dieselben Metriken bewertet

### Die Unsicherheit ist das eigentliche Ergebnis

- Der Median ist am Vortag kaum besser zu treffen als mit der Referenz
- Der Mehrwert liegt in verlässlichen Bändern. Die Kalibrierung hebt die Abdeckung von 76.1 % auf 80.3 %, ohne P50 zu verändern, und senkt dabei den Pinball-Loss. Je Monat schwankt sie allerdings noch zwischen 78 % und 84 %
- Für eine Bilanzgruppe zählt genau das, nämlich wie gut P10 und P90 ihr Preisrisiko abbilden

### Zusammenarbeit

- Ein Issue und ein Pull Request pro Arbeit mit Review haben die Qualität gesichert
- Die Dokumentation lag zu lange verteilt und teils widersprüchlich vor (`metric.md` und `evaluation.md`). Wir hätten früher ein gemeinsames Schema festlegen sollen
- Gestapelte Pull Requests haben den Umbau beschleunigt, das Zusammenführen aber unübersichtlich gemacht. Ein früher gemeinsamer Integrations-Branch mit klarem Weg nach `main` wäre einfacher gewesen

## 4. Ausblick

- ENTSO-E (#37) vor dem Freeze auswerten, weil danach kein Modell mehr geändert wird
- ~~Den Test auf September und Oktober genau einmal laufen lassen (#53)~~ erledigt am 13.12.2026, [Testevaluierung](test_evaluation.md)
- Den Wert der Richtung für das Regime-Modell in der neuen Pipeline nachrechnen
- Prüfen, ob die Muster nach der Umstellung auf Viertelstunden stabil bleiben
- Für eine kurzfristige Prognose die Richtung mit Intraday-Daten schätzen. Dort liegt das grösste Potenzial (39 %)
