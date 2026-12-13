# Modelle: Ergebnisse der alten Pipeline

Diese Ergebnisse stammen aus der ersten Pipeline (Auswahl auf April und Mai, Vergleich auf Juni bis August, wöchentliches Training). Sie wurde durch das tägliche Walk-forward ersetzt, die Zahlen gelten als zu optimistisch. Die gültige Modelldoku steht in [`04_models.md`](../04_models.md).

## Baseline: lineare Quantilregression

> Gewählt auf April und Mai, verglichen auf Juni bis August, wöchentlich neu trainiert, Fenster `expanding` oder 56 Tage. Juni bis August waren nicht mehr blind (#21). Ersetzt durch #36. Stand der Zahlen 20.10.2026, Issue und PR: #6, PR #12, Struktur seit #13 (PR #15).

**Tuning:** April und Mai, Varianten B1 und B2. **Gewählt:** B2. Im Tuning noch 4 % besser als die Referenz, danach nichts mehr angepasst.

| Test Juni bis August, 91 Tage (ohne 24.06.), ct/kWh | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Referenz | **3.20** | 9.92 | **75.2 %** | 26.3 |
| B1 | 3.25 | 9.94 | 73 % | – |
| B2 | 3.23 | **9.81** | 73.6 % | 25.5 |

- **Nicht besser als der Blick in die Vergangenheit:** Pinball-Loss 3.23 statt 3.20, Unterschied unter 1 %. Nur an 53 % der Tage besser als die Referenz, kaum mehr als ein Münzwurf
- **Die Sonne hilft punktuell:** Von 9 bis 16 Uhr und bei negativen Preisen ist B2 besser als die Referenz, abends schlechter. Abends fehlt Information, etwa eine Lastprognose. B2 gegenüber B1 nur leicht besser (3.23 statt 3.25)
- **Die Bänder sind zu schmal:** Coverage 74 % statt 80 %, etwa jede vierte statt jede fünfte Viertelstunde liegt ausserhalb. Der Nutzen liegt im Band P10 bis P90, das aber noch kalibriert werden muss
- **Entscheid:** Bleibt als Massstab, weil das Modell gleich gut wie die Referenz, reproduzierbar, gegen Data Leakage getestet und erklärbar ist. Ein späteres Modell muss einen Pinball-Loss unter 3.20 erreichen

![Pinball-Loss pro Stunde](../figures/baseline_model/test_pinball_by_hour.png)

![Coverage pro Monat](../figures/baseline_model/test_coverage_by_month.png)

## Gradient Boosting mit Quantil-Loss

> Gewählt auf April und Mai, verglichen auf Juni bis August, wöchentlich neu trainiert, Fenster `expanding` oder 56 Tage. Juni bis August waren nicht mehr blind (#21). Ersetzt durch #36. Stand der Zahlen 22.10.2026, Issue und PR: #17, PR #18.

**Tuning April und Mai** (61 Tage, neun wöchentliche Fits, nicht direkt mit dem Test vergleichbar). Gewählt: `expanding`, Lernrate 0.05, 7 Blätter, mindestens 50 Werte pro Blatt. Mehr Blätter und das kurze Trainingsfenster brachten keine Verbesserung.

| Modell | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Referenz | 3.4485 | 9.9821 | 77.60 % | 26.0844 |
| Baseline B2 | 3.3112 | 9.7192 | 78.26 % | 25.8234 |
| Quantile Boosting | **3.3087** | 9.7887 | 76.35 % | 25.6868 |

**Test Juni bis August**, 91 Tage bzw. 8'736 Viertelstunden (ohne 24.06.), Lauf vom 22.10.2026 mit unverändertem `CHOSEN`, 14 wöchentlichen Fits und Commit `161b317`. Der Holdout wurde nicht geöffnet.

| Modell | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Referenz | 3.2018 | 9.9171 | 75.21 % | 26.3184 |
| Baseline B2 | 3.2254 | 9.8063 | 73.60 % | 25.5145 |
| Gradient Boosting | **3.1633** | **9.7923** | 74.08 % | 24.8447 |

**Kleiner Vorteil, vor allem gegenüber der Referenz**
- Im Tuning 4.05 % weniger Loss als die Referenz, aber nur 0.08 % weniger als die lineare Baseline
- Im Test 1.20 % weniger als die Referenz und 1.93 % weniger als B2, an 58.24 % der Testtage besser als die Referenz
- Die MAE-Verbesserung gegenüber B2 ist mit 0.0140 ct/kWh sehr gering. Ein statistisch abgesicherter Vorteil wurde nicht nachgewiesen

**Die Wirkung hängt von der Richtung ab**
- Bei short sinkt der Test-Loss gegenüber B2 von 3.3041 auf 3.0836, bei long steigt er von 3.1360 auf 3.2539
- Im Tuning dasselbe Bild, bei short 2.1935 gegenüber 2.3131 der Baseline, bei long 4.6908 gegenüber 4.5482
- Das Modell löst die Unsicherheit über die Richtung im Netz nicht auf

**Strahlung und Kalender tragen das Modell** (Permutation Importance, Tuning, explorativ)

| Quelle | Anstieg Pinball-Loss | Streuung über Wochen und Wiederholungen |
|---|---|---|
| Strahlung | 0.4318 | 0.1616 |
| Kalender | 0.2926 | 0.1016 |
| Feiertage | 0.0263 | 0.0589 |

- Fünf Permutationen je Quelle und Woche, 45 Messungen pro Quelle. Die Werte zeigen die Abhängigkeit dieses Modells von seinen Eingaben, keine Kausalität

**Die Bänder bleiben zu schmal**
- Coverage im Test 74.08 % statt 80 %, im August nur 68.51 %. Der August-Loss ist mit 3.3153 praktisch gleich wie bei der Referenz (3.3136)
- Boosting löst das Problem zu schmaler Bänder nicht, eine Kalibrierung bleibt nötig (#19)

**Feiertage und Abende bleiben schwierig**
- Nur fünf Testtage fallen unter „PV-Feiertagsanteil > 0“, dort beträgt die Coverage 61.67 %. Im Tuning waren es sechs Tage mit 63.72 %
- Vormittags bis mittags bringt Boosting Vorteile, abends ist die Referenz häufig besser

**Entscheid:** Weiterverfolgen als Kandidat für den gemeinsamen Holdout, weil es die Referenz im vorab definierten Test leicht schlägt. Eine verlässliche Abdeckung von 80 % erreicht es noch nicht, die Kalibrierung wird separat untersucht. W&B-Gruppe `issue-17` mit zehn Tuning-Läufen und drei finalen Testläufen.

![Pinball-Loss pro Stunde](../figures/gbm_quantile/test_pinball_by_hour.png)

![Coverage pro Monat](../figures/gbm_quantile/test_coverage_by_month.png)

## Kalibrierte Bänder

> Gewählt auf April und Mai, verglichen auf Juni bis August, wöchentlich neu trainiert, Fenster `expanding` oder 56 Tage. Juni bis August waren nicht mehr blind (#21). Ersetzt durch #36. Stand der Zahlen 10.11.2026, Issue und PR: #19, PR #24.

Äussere Fits wöchentlich, Fehlerhistorie aus eigenen wöchentlichen Prognosen ab 30. Januar mit mindestens 28 Tagen Training. **Tuning April und Mai**, 61 gemeinsame Tage:

| Variante | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Baseline B2 | 3.311 | 9.72 | 78.3 % | 25.8 |
| B2 kalibriert, 56 Tage, gepoolt | 3.327 | 9.72 | 83.5 % | 29.4 |
| Gradient Boosting | 3.309 | 9.79 | 76.4 % | 25.7 |
| **Boosting kalibriert, 56 Tage, 6-Stunden-Blöcke** | **3.318** | 9.79 | 81.8 % | 30.1 |

Gewählt: B2 mit 56 Tagen gepoolt (keine B2-Variante erfüllte beide Kriterien), Boosting mit 56 Tagen und 6-Stunden-Blöcken (beide Kriterien erfüllt).

**Test Juni bis August**, 91 Tage (8736 Viertelstunden, ohne 24. Juni), ct/kWh:

| Modell | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Referenz | 3.20 | 9.92 | 75.2 % | 26.3 |
| Baseline B2 | 3.23 | 9.81 | 73.6 % | 25.5 |
| B2 kalibriert | 3.17 | 9.81 | **77.7 %** | 26.2 |
| Gradient Boosting | 3.16 | **9.79** | 74.1 % | 24.8 |
| Boosting kalibriert | **3.13** | **9.79** | 77.4 % | 26.6 |

| Variante | Pinball gegenüber Basis | Coverage 78 bis 82 % | Loss höchstens +1 % | Beide erfüllt |
|---|---|---|---|---|
| B2 | −1.58 % | nein | ja | nein |
| Boosting | −1.20 % | nein | ja | nein |

| Coverage nach Monat | Juni | Juli | August |
|---|---|---|---|
| Baseline B2 | 79.6 % | 75.1 % | 66.5 % |
| B2 kalibriert | 78.9 % | 78.0 % | 76.3 % |
| Gradient Boosting | 78.4 % | 75.6 % | 68.5 % |
| Boosting kalibriert | 78.8 % | 77.0 % | 76.7 % |

- **Die Kalibrierung verbessert den Pinball-Loss:** gegenüber der Basis B2 −1.6 %, Boosting −1.2 %, gegenüber der Referenz −0.9 % und −2.4 %. P50 ist exakt identisch zum Basismodell
- **Das Coverage-Ziel wird knapp verfehlt:** im Tuning 83.5 % und 81.8 %, im Test 77.7 % und 77.4 %. Die Korrektur aus den Wochen davor überträgt sich nicht vollständig
- **Die Prognosequalität nimmt über den Sommer ab:** Ohne Kalibrierung fällt die Coverage auf 67 bis 69 % im August, mit Kalibrierung 76 bis 77 %. Der monatliche Pinball-Loss steigt bei B2 von 3.06 über 3.14 auf 3.32, bei Boosting von 3.02 über 3.14 auf 3.22
- **Entscheid:** Erfolgskriterium verfehlt, Ansatz weiterverfolgen. Beide Varianten verbessern den Pinball-Loss und stabilisieren die Coverage im August, verfehlen aber das vorab festgelegte Ziel von 78 bis 82 %. Der Holdout September und Oktober blieb gesperrt

![Coverage nach Monat](../figures/calibrated_bands/test_coverage_by_month.png)

![Pinball-Loss nach Stunde](../figures/calibrated_bands/test_pinball_by_hour.png)

## Regime-Modell short/long

> Gewählt auf April und Mai, verglichen auf Juni bis August, wöchentlich neu trainiert, Fenster `expanding` oder 56 Tage. Juni bis August waren nicht mehr blind (#21). Ersetzt durch #36. Stand der Zahlen 05.11.2026, Issue und PR: #16, PR #29.

**Tuning April und Mai.** Gewählt: B2 mit allen Daten ab 01.01., vor dem Test als `CHOSEN` festgelegt.

| Variante | Pinball-Loss | gegenüber Referenz |
|---|---|---|
| Referenz | 3.449 | – |
| B1, alle Daten ab 01.01. | 3.496 | −1.4 % |
| B1, letzte 56 Tage | 3.732 | −8.2 % |
| **B2, alle Daten ab 01.01.** | **3.323** | **+3.7 %** |
| B2, letzte 56 Tage | 3.664 | −6.3 % |

**Test Juni bis August**, 91 Tage, ct/kWh. Gegenüber der Referenz −0.8 %, an 54 % der Tage besser.

| Modell | Pinball-Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| Referenz | **3.20** | 9.92 | **75.2 %** | 26.3 |
| Baseline B2 | 3.23 | 9.81 | 73.6 % | 25.5 |
| Regime-Modell | 3.23 | **9.80** | 74.9 % | 25.9 |

**Wie viel ist die Richtung wert?** Gleiche wöchentliche Preisteile, nur $p$ getauscht (Test):

| $p$ | Bedeutung | Pinball-Loss | MAE P50 | Brier | AUC |
|---|---|---|---|---|---|
| konstant | Anteil short im Training | 3.321 | 10.30 | 0.249 | 0.50 |
| pro Viertelstunde | Anteil short je Uhrzeit und Position im Training | 3.236 | 9.86 | 0.240 | 0.61 |
| Modell | logistische Regression (`CHOSEN`) | 3.227 | 9.80 | 0.239 | 0.62 |
| bekannte Richtung | tatsächliche Richtung des Liefertags, 0 oder 1 | **1.954** | 5.57 | – | – |
| Referenz | | 3.202 | 9.92 | – | – |

| Pinball-Loss nach tatsächlicher Richtung | long | short |
|---|---|---|
| Referenz | 3.27 | 3.14 |
| Baseline B2 | 3.14 | 3.30 |
| Regime-Modell | 3.19 | 3.26 |

- **Die Trennung in zwei Richtungen ist richtig:** Mit bekannter Richtung sinkt der Pinball-Loss um 39 % unter die Referenz, an 99 % der Tage
- **Die Richtung ist am Vortag nur schwach vorhersagbar:** Brier 0.239 gegenüber 0.250 der naiven Prognose (Anteil short 0.556), AUC 0.62, Treffer bei Schwelle 0.5 59 %. Die Richtung von D−2 stimmt nur in 54 % mit dem Liefertag überein (H2). Von der möglichen Verbesserung nutzt das Modell nur $(3.321 - 3.227)/(3.321 - 1.954) \approx 7\,\%$
- **Das Muster in der Stunde ist echt, aber zu schwach:** Um 17 Uhr steigt P(short) von 0.21 (:00) auf 0.85 (:45), beobachtet 0.34 und 0.74 (H8). Über den Tag gemittelt liegt P(short) nahe beim Grundanteil von 0.55
- **P(short) ist in der Mitte gut kalibriert, an den Rändern zu sicher:** Bei einer Prognose um 0.17 war die Regelzone in 32 % der Fälle short, bei 0.83 in 75 %
- **Tageszeit:** Von 9 bis 15 Uhr Pinball-Loss 4.61 gegenüber 4.84 der Referenz, übrige Stunden 2.66 gegenüber 2.58. Das Modell verliert vor allem bei short. Wie bei der Baseline war das Tuning (+3.7 %) zu optimistisch
- **Entscheid:** Nicht übernommen, weil das Gradient Boosting (Pinball-Loss 3.16) besser ist. Am Vortag um 11:00 ist zu wenig über die Richtung bekannt, um den Sprung zwischen Preis A und Preis B auszunutzen. Für eine kurzfristige Prognose (Intraday-Handel, aktuelle Systembilanz) wäre es der wichtigste Ansatz. Ein Lauf dauerte auf zwei Kernen etwa 20 Minuten

![Pinball-Loss pro Stunde](../figures/regime_mixture/test_pinball_by_hour.png)

![Coverage pro Monat](../figures/regime_mixture/test_coverage_by_month.png)

![Kalibrierung von P(short)](../figures/regime_mixture/test_direction_reliability.png)

## Quantil-LASSO mit Daten bis D−2

> Gewählt auf April und Mai, verglichen auf Juni bis August, wöchentlich neu trainiert, Fenster `expanding`. Juni bis August waren nicht mehr blind (#21). Ersetzt durch #36. Test-Commit `a3fc48e`, Issue #27.

**Tuning April und Mai:** 61 Tage, 5'856 Viertelstunden, neun wöchentliche Fits, Training mit allen Daten bis D−2 (`expanding`). Raster: `feature_set` `B2`, `B3`, `B4` × `alpha` 0.001, 0.003, 0.01, 0.03. Das Raster ist feiner als bei der Baseline (0, 0.01, 0.1), die 0 gewählt hat. Alle Modelle werden auf denselben Viertelstunden bewertet; `gbm_quantile` wird mit seinem unveränderten `CHOSEN` neu gerechnet.

| Modell | Pinball Loss | MAE P50 | Coverage | Intervallbreite |
|---|---|---|---|---|
| `gbm_quantile` | **3.3087** | 9.7887 | 76.35 % | 25.69 |
| Baseline B2 (`alpha` 0) | 3.3112 | **9.7192** | 78.26 % | 25.82 |
| **`B2`, `alpha` 0.001** | 3.3228 | 9.7481 | 78.38 % | 25.62 |
| `B2`, `alpha` 0.003 | 3.3402 | 9.7925 | 78.77 % | 25.23 |
| `B2`, `alpha` 0.01 | 3.3912 | 9.9077 | 77.34 % | 23.78 |
| **`B4`, `alpha` 0.03** | 3.4262 | 9.8947 | 75.50 % | 23.53 |
| `B3`, `alpha` 0.03 | 3.4271 | 9.8946 | 75.41 % | 23.50 |
| Referenz | 3.4485 | 9.9821 | 77.60 % | 26.08 |
| `B4`, `alpha` 0.01 | 3.4519 | 10.0097 | 75.32 % | 25.75 |
| `B3`, `alpha` 0.01 | 3.4681 | 10.0306 | 75.07 % | 25.65 |
| `B2`, `alpha` 0.03 | 3.5336 | 10.2010 | 76.61 % | 22.56 |
| `B3`, `alpha` 0.003 | 3.6047 | 10.0871 | 73.51 % | 26.43 |
| `B4`, `alpha` 0.003 | 3.6105 | 10.1502 | 73.29 % | 26.52 |
| `B3`, `alpha` 0.001 | 3.6343 | 10.1687 | 73.77 % | 27.17 |
| `B4`, `alpha` 0.001 | 3.6465 | 10.2129 | 73.07 % | 27.12 |

Preise, Fehler und Breiten in ct/kWh. Diese Zahlen gelten nur für April und Mai und sind nicht mit den Testwerten vergleichbar.

**`CHOSEN`** wurde am 09.11.2026 vor dem Test festgelegt und wird danach nicht geändert:

| Variante | Setting | Grund |
|---|---|---|
| `quantile_lasso` | `B2`, `alpha` 0.001 | tiefster Pinball Loss im Raster |
| `quantile_lasso_d2` | `B4`, `alpha` 0.03 | tiefster Pinball Loss mit Daten bis D−2 |

Laut Issue sollte `CHOSEN` das beste Setting insgesamt und das beste mit `B2` enthalten. Beides ist hier dasselbe Setting. Damit der Test die Frage nach den Daten bis D−2 trotzdem beantwortet, ist der zweite Eintrag das beste Setting mit solchen Daten. `B4` liegt nur 0.0009 vor `B3` und prüft Preise und Systembilanz zusammen, wie es die Hypothese verlangt.

**Vergleich mit Unsicherheit:** Tägliche Differenz des Pinball Loss, Mittel über 61 Tage, 95-%-Intervall aus einem Block-Bootstrap mit 7-Tage-Blöcken und 5000 Wiederholungen (`evaluation/scores.py`, wie in #21). Unter 0 ist das erste Modell besser.

| Modell | gegen | Differenz | 95-%-Intervall |
|---|---|---|---|
| `B2`, `alpha` 0.001 | Referenz | −0.126 | −0.198 bis −0.041 |
| `B2`, `alpha` 0.001 | Baseline B2 | +0.012 | −0.006 bis +0.035 |
| `B2`, `alpha` 0.001 | `gbm_quantile` | +0.014 | −0.028 bis +0.060 |
| `B4`, `alpha` 0.03 | Referenz | −0.022 | −0.062 bis +0.041 |
| `B4`, `alpha` 0.03 | `B2`, `alpha` 0.001 | +0.103 | +0.041 bis +0.164 |
| `B4`, `alpha` 0.03 | `B2`, `alpha` 0.001, ohne Karfreitag und Ostermontag | +0.074 | +0.026 bis +0.120 |
| `B3`, `alpha` 0.03 | `B2`, `alpha` 0.001 | +0.104 | +0.042 bis +0.166 |

**Welche Merkmale das Modell nutzt:** Anteil der neun wöchentlichen Fits, in denen ein Merkmal einen Koeffizienten ungleich 0 behält (`reports/quantile_lasso/tune_surviving_features.csv`). Das beschreibt, was das Modell verwendet, nicht was den Preis verursacht. Korrelierte Merkmale können sich gegenseitig ersetzen.

| Merkmal in `B4`, `alpha` 0.03 | P10 | P50 | P90 |
|---|---|---|---|
| P50 derselben Viertelstunde über 56 Tage | 0 | 1.00 | 0 |
| P10 derselben Viertelstunde über 56 Tage | 1.00 | 0.44 | 0 |
| P90 derselben Viertelstunde über 56 Tage | 0 | 0 | 0 |
| Tagesmittel an D−2 | 0.78 | 0.89 | 0 |
| Mittel der letzten 7 Tage | 0 | 0.22 | 0.67 |
| mittlere TSI an D−2 | 0 | 0 | 0.33 |
| Anteil short an D−2, Richtung an D−2 und D−7 | 0 | 0 | 0 |
| Bewölkung | 0 | 0 | 0 |
| Strahlung | 1.00 | 0.44 | 0 |
| Strahlungsänderung × Position | 0.89 | 1.00 | 0 |
| Wochenende | 1.00 | 0 | 0 |
| Feiertagsanteil | 0.78 | 0 | 0 |
| 23 Stunden-Dummies, 24 Verlaufs-Merkmale | 0 | 0 | 0 |

`B3` mit `alpha` 0.03 nutzt dieselben Merkmale; einziger Unterschied ist das Tagesmittel an D−2, das bei P90 in einem von neun Fits bleibt. `B2` mit `alpha` 0.001 behält dagegen fast alle Merkmale in fast allen Fits, Wochenende, Feiertag und beide Strahlungsmerkmale in allen neun.

**Erkenntnisse aus dem Tuning**
- **Auf April und Mai helfen die Daten bis D−2 nicht.** Das Tuning wählt `B2`. `B4` ist um 0.103 schlechter, das Intervall liegt ganz über 0, auch ohne die zwei Ostertage. Gegenüber der Referenz ist bei `B4` kein Vorteil belegt (Intervall schliesst 0 ein), bei `B2` schon.
- **Systembilanz und Bewölkung werden fast nie genutzt.** Bewölkung, Anteil short und Richtung bleiben in keinem Fit. Die mittlere TSI bleibt nur in drei von neun Fits bei P90. `B4` ist dadurch praktisch `B3`.
- **Mit Preismerkmalen ersetzt das LASSO den Tagesverlauf durch die Quantile der Referenz.** Bei `alpha` 0.03 fallen alle Stunden- und Verlaufs-Merkmale weg, P50 stützt sich auf den Median derselben Viertelstunde über 56 Tage. Diese Quantile enthalten den Tagesverlauf bereits (Schlussfolgerung, nicht gemessen). Das Modell ist damit nahe an der Referenz plus einer Korrektur durch Strahlung und Tagesniveau, und genau so liegt es auch: −0.022 gegenüber der Referenz.
- **Mit schwacher Strafe überanpassen `B3` und `B4` vermutlich.** Bei `alpha` 0.001 liegen beide bei 3.63 bis 3.65, schlechter als die Referenz. Sie haben mehr Merkmale bei weniger Trainingstagen. Auch ohne die Ostertage bleibt `B3` mit `alpha` 0.001 um 0.10 hinter `B2` (3.2356 zu 3.1355).
- **Beide gewählten Settings liegen am Rand des Rasters.** `B2` am unteren (`alpha` 0.001, die Baseline mit 0 ist noch etwas besser), `B3` und `B4` am oberen (0.03). Ein stärkeres `alpha` könnte `B3` und `B4` noch verbessern. Das wurde nicht geprüft; das Raster aus dem Issue bleibt unverändert.
- **Gegenüber der Baseline bringt das LASSO mit `B2` nichts Neues:** +0.012, Intervall schliesst 0 ein.

**Ungleicher Trainingsbeginn und Ostern:** `B3` und `B4` beginnen am 30.01., `B2` am 01.01. Um das zu trennen, rechnet `diagnostics.py` zusätzlich `B2` ab dem 30.01. Diese Variante wird nur berichtet, nie ausgewählt.

| Pinball Loss April und Mai | alle 61 Tage | ohne 03.04. und 06.04. |
|---|---|---|
| `B2`, `alpha` 0.001, ab 01.01. | 3.3228 | 3.1355 |
| `B2`, `alpha` 0.001, ab 30.01. | 3.6936 | nicht gerechnet |
| `B4`, `alpha` 0.03 | 3.4262 | 3.2098 |

Der spätere Beginn macht `B2` scheinbar stark schlechter. Die Ursache ist fast nur Ostern:

- 99.6 % des Unterschieds stammen aus fünf Tagen, fast alles aus Karfreitag (03.04., +8.95) und Ostermontag (06.04., +12.79). Der Median der täglichen Differenz liegt bei +0.013.
- Ohne Januar fehlen im Training die grossen Feiertage 01.01. und 02.01. Der Koeffizient des Feiertagsanteils im ersten Fit (01.04.) springt bei P10 von −11.9 auf +29.7. Das Modell sagt an Ostern deshalb zu hohe Preise voraus. Bei `B3` und `B4` mit `alpha` 0.001 ist es dasselbe (+27.5 und +24.9), bei `alpha` 0.03 ist der Koeffizient im ersten Fit 0.
- Im letzten Fit (27.05.) ist der Koeffizient auch mit Trainingsbeginn 30.01. wieder negativ.
- Mit dem besten `alpha` für `B2` ab dem 30.01. (0.01, Pinball 3.4613) ist der Unterschied von `B4` klein: −0.035, Intervall −0.180 bis +0.072.

Der ungleiche Beginn erklärt den Rückstand von `B3` und `B4` also nur zu einem kleinen Teil. Im Test ist der Effekt fast verschwunden, weil das Training dann Ostern enthält: `B2` ab dem 30.01. liegt dort nur 0.006 hinter `B2` ab dem 01.01. (3.2229 zu 3.2165). Der Feiertagseffekt wird nicht nachträglich korrigiert: Eine Änderung nach Sichtung der Tuning-Ergebnisse wäre eine Anpassung an genau diese Ergebnisse.

**Ergebnis (Test Juni bis August):** Lauf vom 12.11.2026 mit dem unveränderten `CHOSEN`, 14 wöchentliche Fits, Commit `a3fc48e` mit sauberem Git-Stand, Daten `60431b5b921f`. 91 Tage, 8'736 Viertelstunden, für alle Modelle dieselben (der 24.06. fehlt wegen unvollständiger Wetterdaten). Referenz, Baseline B2 und `gbm_quantile` ergeben dieselben Werte wie in ihren eigenen Läufen.

| Modell | MAE P50 | Pinball Loss | Coverage | Intervallbreite |
|---|---|---|---|---|
| `gbm_quantile` | 9.7923 | **3.1633** | 74.08 % | 24.84 |
| Referenz | 9.9171 | 3.2018 | 75.21 % | 26.32 |
| `quantile_lasso` (`B2`, `alpha` 0.001) | 9.8001 | 3.2165 | 74.53 % | 25.38 |
| Baseline B2 | 9.8063 | 3.2254 | 73.60 % | 25.51 |
| `quantile_lasso_d2` (`B4`, `alpha` 0.03) | 9.9533 | 3.2668 | 75.17 % | 24.54 |

Preise, Fehler und Breiten in ct/kWh. `quantile_lasso` ist an 59.3 % der Tage besser als die Referenz, `quantile_lasso_d2` an 40.7 %.

| Modell | gegen | Differenz | 95-%-Intervall |
|---|---|---|---|
| `quantile_lasso` | Referenz | +0.015 | −0.055 bis +0.092 |
| `quantile_lasso` | Baseline B2 | −0.009 | −0.017 bis −0.003 |
| `quantile_lasso` | `gbm_quantile` | +0.053 | +0.026 bis +0.093 |
| `quantile_lasso_d2` | Referenz | +0.065 | +0.023 bis +0.114 |
| `quantile_lasso_d2` | `quantile_lasso` | +0.050 | +0.005 bis +0.091 |
| `quantile_lasso_d2` | `quantile_lasso`, ab 30.01. trainiert | +0.044 | −0.004 bis +0.086 |
| `quantile_lasso_d2` | `gbm_quantile` | +0.103 | +0.069 bis +0.146 |

![Pinball Loss pro Stunde](../figures/quantile_lasso/test_pinball_by_hour.png)

![Coverage pro Monat](../figures/quantile_lasso/test_coverage_by_month.png)

Aufgeteilt (`reports/quantile_lasso/test_breakdowns.csv`), Pinball Loss:

| | Referenz | Baseline B2 | `quantile_lasso` | `quantile_lasso_d2` |
|---|---|---|---|---|
| long | 3.270 | 3.136 | 3.170 | 3.308 |
| short | 3.142 | 3.304 | 3.257 | 3.231 |
| Juni | 3.086 | 3.062 | 3.060 | 3.157 |
| Juli | 3.198 | 3.159 | 3.150 | 3.225 |
| August | 3.314 | 3.445 | 3.429 | 3.412 |
| 9 bis 15 Uhr (Mittel der Stunden) | 4.771 | 4.609 | 4.611 | 4.742 |
| übrige Stunden | 2.556 | 2.656 | 2.642 | 2.660 |

**Genutzte Merkmale im Test** (Anteil der 14 Fits, `test_surviving_features.csv`): `quantile_lasso_d2` nutzt wieder keine Stunden-, Verlaufs-, Systembilanz- oder Bewölkungsmerkmale. P50 stützt sich in allen Fits auf den Median derselben Viertelstunde über 56 Tage, P10 auf deren P10. **P90 hat in den ersten 7 Fits kein einziges Merkmal** und ist damit für alle Viertelstunden gleich; ab Mitte Juli nutzt es nur das P90 über 56 Tage. `quantile_lasso` behält 46 bis 50 der 51 Merkmale.

**Einordnung**
- **Schlägt das Modell die Referenz? Nein.** `quantile_lasso` liegt 0.015 über der Referenz, das Intervall schliesst 0 ein; `quantile_lasso_d2` ist klar schlechter (Intervall ganz über 0). Wie bei der Baseline und dem Regime-Modell war das Tuning zu optimistisch: Dort lag `B2` 0.126 unter der Referenz.
- **Helfen Daten bis D−2? Nein, nicht in diesem Modell.** `quantile_lasso_d2` ist um 0.050 schlechter als `quantile_lasso`, das Intervall liegt ganz über 0. Mit gleichem Trainingsbeginn ist der Rückstand ähnlich gross (+0.044), das Intervall schliesst 0 knapp ein. Ein Vorteil der neuen Merkmale zeigt sich in keinem der beiden Vergleiche.
- **Wo `B4` hilft, hilft es wenig.** Bei short (3.231 zu 3.257), im August und an Feiertagen ist `quantile_lasso_d2` besser als `quantile_lasso`, bei long und im Juni deutlich schlechter. Das passt dazu, dass es die Referenz nachbildet: Die Referenz ist bei short und im August ebenfalls besser.
- **Die Strafe ist für `B4` zu grob.** `alpha` 0.03 ist auf dem Rand des Rasters gewählt und gilt für alle drei Quantile gleich. Bei P90 bleibt zeitweise nur der Achsenabschnitt übrig. Ein `alpha` pro Quantil oder ein feineres Raster wäre ein anderes Experiment; ob es die Merkmale bis D−2 retten würde, ist offen.
- **Kleine Strafe statt keiner bringt etwas, aber wenig.** `quantile_lasso` ist 0.009 besser als die Baseline B2, das Intervall liegt ganz unter 0. Das sind 0.3 %, und der Abstand zur Referenz bleibt.
- **Coverage weiter unter 80 %:** 74.5 % und 75.2 %, im August 67 % und 70 %.

**Grenze der Aussage:** Getestet ist ein lineares Modell mit einer gemeinsamen Strafe. Ein nichtlineares Modell könnte die Daten bis D−2 anders nutzen, etwa im Zusammenspiel mit der Uhrzeit. Vergangene Preise sind in unseren Daten final, um 11:00 wären sie provisorisch gewesen; das hätte die Merkmale vermutlich eher noch schlechter gemacht (Schlussfolgerung, Korrekturen nicht gemessen). Der Test ist nicht blind, Juni bis August wurden schon für andere Modelle ausgewertet.

**Entscheid:** nicht in den Pool von #25 aufgenommen, weil kein Setting die Referenz schlägt. Die Merkmale bis D−2 werden nicht als Kandidat für andere Modelle empfohlen. Das ist ein schwacher Hinweis gegen ein Sequenzmodell wie ein LSTM: Die Information der letzten Tage, die ein solches Modell nutzen würde, bringt hier im linearen Fall nichts. `CHOSEN` wird anhand dieses Tests nicht geändert.

## Bandit über die Modelle: explorative Architekturprüfung

### Ablauf in der neuen Pipeline

Die Prüfung teilt die Validierung (01.04. bis 31.08.2026) selbst auf und verweigert jeden Tag ausserhalb davon (`check_validation`). Konzept der Pipeline: [`03_evaluation_and_pipeline.md`](evaluation_pipeline_detail.md#trainingspipeline-tägliches-walk-forward).

```mermaid
gantt
    title Bandit-Prüfung innerhalb der Validierung 2026
    dateFormat YYYY-MM-DD
    todayMarker off
    axisFormat %b
    tickInterval 1month
    section Validierung
    fit-spans, Einstellungen wählen      :active, 2026-04-01, 2026-06-01
    evaluate-spans, CHOSEN auswerten     :active, 2026-06-01, 2026-09-01
    section Test
    nie verwendet                        :crit, 2026-09-01, 2026-11-01
```

| Schritt | Tage | schreibt nach `results/` |
|---|---|---|
| `make bandit-exploration STEP=fit-spans` | 01.04. bis 31.05. | `fit_selection.csv` (Einstellung je Strategie) |
| `make bandit-exploration STEP=evaluate-spans` | 01.06. bis 31.08. | `evaluate_results.csv`, `evaluate_persistence.csv`, `evaluate_bandit_shares.csv`, `evaluate_strategies.png` |

Die Arme (Referenz, B1, B2, `gbm_quantile`) entstehen im täglichen Walk-forward mit dem `CHOSEN` der Modelle. Mit der neuen Pipeline ist die Prüfung noch nicht gerechnet, die Zahlen unten stammen aus der alten.

| | Standardablauf | Diese Prüfung |
|---|---|---|
| Start | `make select MODEL=<name>` | `make bandit-exploration STEP=fit-spans\|evaluate-spans` |
| Reihenfolge | Hypothese vor dem Test | Hypothese nach dem Vorlauf |
| Testperiode | einmal am Schluss (#53) | keine, nur Validierungstage |

> Stand 05.11.2026. Alte Pipeline: Auswahl auf April und Mai, Test auf Juni bis August, Modelle wöchentlich neu trainiert. Die Dateien `results/tune_*` und `results/test_*` gehören dazu. In der neuen Pipeline heissen die Schritte `fit-spans` und `evaluate-spans`, die festen Gewinner `*_from_fit`.

#### 1. Hypothese

Ein Bandit kann pro Viertelstunde laufend das beste bestehende Modell wählen und so `gbm_quantile` im Pinball-Loss schlagen (3.1633, Juni bis August).

**Kriterium:** Pinball-Loss tiefer als `gbm_quantile`, und das 95-%-Intervall der täglichen Differenz liegt ganz unter 0 (Block-Bootstrap über Tage, Blöcke von 7 Tagen, 5000 Wiederholungen).

#### 2. Herleitung

- **Herkunft der Idee:** ein Vortrag von CH Media. Dort verteilt ein Bandit mit Thompson Sampling den Traffic live auf mehrere Empfehlungs-Blends, weil sich die Nachfrage mit der Nachrichtenlage ändert
- **Übertragung:** Kein Modell ist zu jeder Tageszeit das beste. Mittags hilft die Sonne, abends ist oft die Referenz besser (`gbm_quantile`, `baseline_model`)
- **Grenzen der Aussage:** Diese Prüfung wich vom damaligen Standardablauf ab: Die Modelle wurden wöchentlich neu trainiert, der Bandit entschied täglich mit Fehlern bis D−2, und die Hypothese entstand erst nach dem Vorlauf. Der Vergleich mit den regulären Modellen war deshalb nicht gleichwertig

#### 3. Vorgehen

1. Der [Vorlauf](../exploration/bandit/vorlauf) mit fünf Modellen, inklusive Regime-Modell, wertete die Testmonate am 05.11.2026 aus
2. Erst danach wurden Frage und Kriterium festgehalten, und danach entstand diese versionierte Fassung mit vier Modellen. Der Test ist deshalb **nicht blind**, die Einstellungen stammen aber nur aus April und Mai

Die Arme sind die Prognosen von Referenz, B1, B2 und Gradient Boosting aus dem gemeinsamen Backtest. Jede Entscheidung für den Liefertag D nutzt nur Fehler bis D−2.

| Strategie | Was sie tut |
|---|---|
| `thompson_bandit` | Der eigentliche Bandit: pro Viertelstunde ein Modell per Thompson Sampling, lernt nur vom gewählten Modell, jedes Modell behält mindestens 5 % |
| `thompson_bandit_no_floor` | Gleich, ohne Mindestanteil |
| `thompson_full_info` | Thompson Sampling, sieht aber die Fehler aller Modelle |
| `follow_leader_slot` | Pro Viertelstunde das Modell mit dem tiefsten bisherigen Fehler, ohne Zufall |
| `hedge_global`, `hedge_hour`, `hedge_slot` | Gewichtetes Mittel aller Modelle, Gewichte pro Quantil und pro Tag, Stunde oder Viertelstunde, alte Fehler verblassen |
| `slot_winner_from_tune`, `hour_winner_from_tune` | Fester Gewinner pro Viertelstunde oder Stunde aus April und Mai |
| `mean_all` | Einfaches Mittel aller Modelle |

Einstellungen: [`tune_selection.csv`](../exploration/bandit/results/tune_selection.csv). Thompson wird über 200 Seeds gemittelt.

#### 4. Erkenntnisse

**Der Bandit lernt praktisch nichts**
- Die Anteile bleiben nahe bei je 25 %, er wählt also fast zufällig
- Sein Intervall liegt ganz über 0, er ist klar schlechter als das Gradient Boosting und schlägt auch die Referenz nicht

**Das Problem des Bandits haben wir nicht**
- Ein Bandit ist nötig, wenn nur die Rückmeldung des gewählten Arms sichtbar ist
- Hier prognostizieren alle Modelle, und alle Fehler werden bekannt („Prediction with Expert Advice“). Exploration kostet Genauigkeit und bringt keine zusätzliche Information

**Zu wenig Rückmeldung pro Entscheid**
- CH Media verteilt alle 10 Minuten neu
- Hier gibt es pro Viertelstunde eine Beobachtung am Tag, erst nach rund zwei Tagen bekannt, bei stark streuenden Verlusten

**Das „perfekte Modell pro Slot“ ist überwiegend Rauschen**
- Die −14.55 % setzen voraus, dass der Preis schon bekannt ist
- Gewinner pro Viertelstunde sind kaum stabil, und aus April und Mai übernommen sind sie schlechter als das Einzelmodell

**Die laufende Gewichtung ist kein gesicherter Gewinn**
- Alle Intervalle schliessen 0 ein
- Die beste Variante ist instabil. Im Vorlauf lag die Gewichtung pro Stunde vorn (−0.46 %), hier die pro Viertelstunde (−0.45 %)
- Der Bandit war auch im Vorlauf klar schlechter (+1.5 %)

**Die Coverage bleibt zu tief**
- Auch die Gewichtungen erreichen nur rund 76 % statt 80 %. Dafür sind die kalibrierten Bänder vorgesehen (#19)

**Grenzen:** nur eine Saison und ein Dutzend verglichene Strategien ohne Korrektur für Mehrfachtests. Ein kleiner Nutzen laufender Gewichte in einer anderen Saison oder mit unterschiedlicheren Modellen ist damit nicht ausgeschlossen.

#### 5. Outcome

Test Juni bis August, 91 Tage. Differenz zu `gbm_quantile`, das auch auf April und Mai das beste Einzelmodell war. Alle Werte: [`test_results.csv`](../exploration/bandit/results/test_results.csv).

| Strategie | Pinball-Loss | MAE P50 | Differenz | 95-%-Intervall (ct/kWh) | Coverage |
|---|---|---|---|---|---|
| Thompson-Bandit ohne Minimum | 3.207 | 9.851 | +1.37 % | +0.030 bis +0.059 | 74.0 % |
| **Thompson-Bandit, 5 % Minimum** | **3.207** | **9.855** | **+1.37 %** | **+0.030 bis +0.059** | **74.0 %** |
| Referenz | 3.202 | 9.917 | +1.22 % | −0.011 bis +0.095 | 75.2 % |
| Thompson, alle Fehler sichtbar | 3.201 | 9.838 | +1.18 % | +0.024 bis +0.052 | 74.1 % |
| Fester Gewinner pro Stunde aus April/Mai | 3.195 | 9.805 | +0.99 % | +0.019 bis +0.053 | 73.2 % |
| Fester Gewinner pro Viertelstunde aus April/Mai | 3.180 | 9.787 | +0.52 % | +0.005 bis +0.031 | 73.9 % |
| Mittel aller Modelle | 3.167 | 9.787 | +0.11 % | −0.011 bis +0.020 | 75.7 % |
| **Gradient Boosting allein** | **3.163** | **9.792** | | | **74.1 %** |
| Gewichte für den ganzen Tag | 3.159 | 9.782 | −0.13 % | −0.019 bis +0.012 | 76.2 % |
| Gewichte pro Stunde | 3.155 | 9.772 | −0.27 % | −0.025 bis +0.007 | 75.9 % |
| Laufend bester pro Viertelstunde | 3.151 | 9.770 | −0.38 % | −0.050 bis +0.017 | 75.1 % |
| Gewichte pro Viertelstunde | 3.149 | 9.760 | −0.45 % | −0.033 bis +0.004 | 76.0 % |
| *Gewinner pro Viertelstunde im Nachhinein* | 3.109 | 9.708 | −1.72 % | nicht erreichbar | 75.0 % |
| *Bestes Modell für jede einzelne Prognose* | 2.703 | 8.207 | −14.55 % | nicht erreichbar | 80.7 % |

![Differenz zum Gradient Boosting pro Strategie](../exploration/bandit/results/test_strategies.png)

Stabilität der Gewinner ([`test_persistence.csv`](../exploration/bandit/results/test_persistence.csv)) und Anteile im Bandit ([`test_bandit_shares.csv`](../exploration/bandit/results/test_bandit_shares.csv)):

| Prüfung | Wert |
|---|---|
| Anteile im Bandit im Test | Referenz 24.7 %, B1 23.5 %, B2 25.8 %, Boosting 26.1 % (Gleichverteilung wäre 25 %) |
| Gleicher Gewinner pro Viertelstunde, April/Mai gegen Test | 32 % (Zufall wäre etwa 25 %) |
| Gleicher Gewinner, ungerade gegen gerade Testtage | 40 % |
| Gewinner auf den jeweils anderen Testtagen gewählt | nur −0.27 % statt −1.72 % im Nachhinein |
| Tage für 80 % Power beim Vergleich Boosting gegen Referenz in einer Viertelstunde | Median 651, vorhanden sind 91 |
