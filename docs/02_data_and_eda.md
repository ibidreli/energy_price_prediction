# Daten und explorative Analyse

Dieses Dokument führt von den Rohdaten bis zu den Merkmalen der Modelle. Kapitel 1 bis 4 beschreiben die Daten, Kapitel 5 die Analyse und Kapitel 6 die Merkmale, die daraus entstanden sind. Jeder Schritt der Analyse nennt die Frage, das Ergebnis und die Folge für das Modell.

## 1. Datensätze

| ID | Datensatz | Quelle | Wozu wir ihn brauchen | Am Vortag um 11:00 bekannt |
|---|---|---|---|---|
| D1 | Ausgleichsenergiepreis pro Viertelstunde | Swissgrid | unsere Zielgrösse | bis Ende D−2 |
| D2 | Regelzonenbilanz | Swissgrid | zeigt, ob der Regelzone Strom fehlte (short) oder zu viel da war (long) | bis Ende D−2 |
| D3 | Wetterprognosen an sechs Standorten | ECMWF | die Sonne bestimmt die PV-Produktion | ja, Prognoselauf von D−2 18 UTC |
| D4 | Feiertage und PV-Leistung je Kanton | Kantone, BFE | an arbeitsfreien Tagen ist der Verbrauch tiefer | ja |
| D5 | Stauseen, Füllstand pro Woche | BFE | Hinweis auf die verfügbare Speicherenergie | Zeitpunkt der Publikation nicht belegt |
| D6 | Day-Ahead-Preise der Schweiz und der Nachbarländer | Energy-Charts (anstelle von ENTSO-E) | Preisniveau am Strommarkt | Preise von D−1 ja |
| D7 | Last- und Erzeugungsprognosen | Energy-Charts (anstelle von ENTSO-E) | erwarteter Verbrauch, Solar und Wind | nein, erst ab Mitternacht des Liefertags |

Verwendet werden nur Daten ab 01.01.2026, weil seit 2026 das Einpreissystem gilt. D1 war vom Modul vorgegeben, D2 bis D7 haben wir selbst gesucht.

![Abdeckung der Daten](figures/coverage.png)

## 2. Regel gegen Data Leakage

Die Prognose entsteht am Vortag (D−1) um 11:00 für alle Viertelstunden des Liefertags (D). Ein Merkmal darf nur enthalten, was zu diesem Zeitpunkt bekannt war. Sonst sieht das Modell im Rückblick besser aus, als es im Betrieb wäre.

```mermaid
gantt
    title Was am Vortag um 11 Uhr bekannt ist (Sommerzeit)
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H.%M
    tickInterval 6hour

    section Swissgrid
    Daten von D−2 vollständig         :done, cab, 2026-07-14 00:00, 24h

    section Wetter
    Prognoselauf D−2 18 UTC verfügbar :milestone, run, 2026-07-15 02:00, 0m

    section Prognose
    Ausgabe um 11 Uhr an D−1          :crit, milestone, issue, 2026-07-15 11:00, 0m
    Liefertag D mit 96 Viertelstunden :active, day, 2026-07-16 00:00, 24h
```

*Das Datum ist ein Platzhalter, es zählen die Uhrzeiten.*

Die Grenze für Swissgrid-Daten ist ein fester Zeitpunkt (Ende D−2) und kein fester Abstand zur Zielviertelstunde.

| Zielviertelstunde | Jüngster erlaubter Wert | Abstand |
|---|---|---|
| D 00:00 | D−2 23:45 | 24 h 15 min |
| D 11:00 | D−2 23:45 | 35 h 15 min |
| D 23:45 | D−2 23:45 | 48 h |

- Ein fester Abstand wäre falsch. „35 Stunden zurück“ ergibt für D 23:45 den Wert von D−1 12:45, also einen Wert nach der Prognose
- Beim Wetter zählt nur der Prognoselauf von D−2 18 UTC, kein gemessenes Wetter
- Für D6 und D7 protokolliert ein geplanter Abruf, wann die Werte vorliegen (`make entsoe-availability`). An allen geprüften Liefertagen (13. bis 16.12.2026) waren die Preise von D−1 vor 11:00 vollständig, die Last-, Solar- und Windprognosen für D erschienen erst um Mitternacht des Liefertags
- Die Auswahl übernimmt `known_at_issue()` in `src/energy_price/availability.py`, geprüft in `tests/test_availability.py`
- Bekannte Einschränkung: Wir rechnen mit den finalen Preisen. Am Vortag waren die jüngsten Preise erst provisorisch, der Rückblick ist deshalb leicht zu optimistisch

## 3. Aufbereitung und Datenqualität

- Die Rohdaten liegen unverändert in `data/`
- Jeder Abruf wird als eigene Version gespeichert, weil Swissgrid provisorische Werte später überschreibt
- `make fetch` lädt neue Daten, `make data` baut daraus die Tabellen in `data/processed/`

Beim Einlesen und in der Analyse haben wir die Daten geprüft.

| Befund | Umgang |
|---|---|
| Preis und Regelzonenbilanz sind lückenlos im Raster von 15 Minuten und ohne Duplikate | nichts zu tun |
| Zeitumstellung: Der 29.03. hat 92 Viertelstunden, der 25.10. hat 100 | Merkmale zur gleichen Uhrzeit folgen einer festen Regel, geprüft in Tests |
| Das Wetterarchiv hat an zwei Tagen im Juni Lücken | leer lassen, nicht mit anderen Prognoseläufen füllen |
| Jeder Wetterwert um 00:00 steht zweimal in der Tabelle, einmal pro Prognoselauf | nur die Zeile des passenden Liefertags verwenden, sonst entsteht Data Leakage |
| Der Preis ist stark schief, mit Werten von −688 bis +172 ct/kWh | echte Werte, nicht entfernen. Quantile statt Mittelwert verwenden |
| Dass die Swissgrid-Daten täglich bis Ende D−2 vorliegen, ist im Projekt bestätigt. Ein lückenloser täglicher Abrufnachweis fehlt | als Einschränkung festgehalten |

## 4. Wetter an sechs Standorten

In der Schweiz sind rund 8800 MW Photovoltaik installiert, aber nur rund 110 MW Windkraft. Für Abweichungen vom Fahrplan zählt deshalb vor allem die Sonne.

- Wir verwenden archivierte Prognosen und kein gemessenes Wetter, weil um 11:00 nur die Prognose bekannt war
- Die Standorte stammen aus dem Register aller PV-Anlagen des BFE. Ein Clustering sucht die Punkte, die der installierten PV-Leistung am nächsten liegen
- Sechs Standorte sind eine Abwägung. Im Mittelland sind die Prognosen benachbarter Standorte fast identisch, weitere Standorte bringen kaum neue Information
- Das Tessin bleibt ein eigener Standort, weil die Alpensüdseite oft anderes Wetter hat

| Standort | Vertritt | Anteil der PV-Leistung |
|---|---|---|
| Hedingen (ZH) | Zürich, Aargau, Luzern, Zug | 27 % |
| Waldstatt (AR) | Ostschweiz | 18 % |
| Neuenegg (BE) | Bern, Freiburg | 17 % |
| Holderbank (SO) | Jurasüdfuss, Basel | 17 % |
| Rivaz (VD) | Genfersee, Wallis | 15 % |
| Vira (TI) | Alpensüdseite | 5 % |

![PV-Leistung und Wetterstandorte](figures/pv_map_sites.png)

**Folge für das Modell:** Die Modelle erhalten die Strahlungsprognose als Mittel über die sechs Standorte, gewichtet nach PV-Leistung.

## 5. Explorative Analyse

Die Analyse steht mit Code und allen Grafiken im Notebook [`notebooks/01_exploratory_data_analysis.ipynb`](../notebooks/01_exploratory_data_analysis.ipynb). Sie nutzt nur Januar bis August 2026, weil September und Oktober die Testperiode sind. Die zwölf Hypothesen H1 bis H12 des Notebooks sind hier zu sieben Schritten zusammengefasst.

### 5.1 Systembilanz und Preis

- **Frage:** Wie stark hängt der Preis von der Richtung der Regelzone ab, und lässt sich die Richtung vorhersagen? (H2, H4)
- **Ergebnis:** Die Systembilanz erklärt den Preis am stärksten (Rangkorrelation −0.77). Negative Preise gibt es nur bei long. Extrempreise sind an die Richtung gebunden, sehr tiefe treten nur mittags bei long auf, sehr hohe nur bei short
- **Ergebnis:** Die Richtung von D−2 stimmt nur in 54 % der Viertelstunden mit dem Liefertag überein, Zufall wäre 50 %
- **Folge für das Modell:** Die Systembilanz des Liefertags ist um 11:00 unbekannt und darf kein Merkmal sein. Weil die Richtung offen bleibt, sagen wir ein Band vorher und keinen einzelnen Wert

![Systembilanz und Preis](figures/tsi_vs_price.png)

*Die Grafik vergleicht Systembilanz und Preis derselben Viertelstunde. Sie erklärt den Mechanismus, als Merkmal ist dieser Wert nicht erlaubt.*

### 5.2 Tagesprofil und Saison

- **Frage:** Hat der Preis ein typisches Tagesprofil? (H1, H7)
- **Ergebnis:** Ja. Der Median ist am späten Vormittag am tiefsten und am Abend am höchsten. Die Streuung ist am Nachmittag rund dreimal so gross wie in der Nacht
- **Ergebnis:** Das Profil hängt von der Saison ab. Das Mittagsloch mit negativen Preisen gibt es nur von April bis August
- **Folge für das Modell:** Die Uhrzeit ist in jedem Feature-Set enthalten. Die Referenz rechnet die Quantile pro Viertelstunde des Tages und nur aus den letzten 56 Tagen, damit sie der Saison folgt

![Tagesprofil des Preises](figures/eda_daily_profile.png)

### 5.3 Muster innerhalb der Stunde

- **Frage:** Warum ist die erste Viertelstunde einer Stunde öfter short? (H1, H8)
- **Ergebnis:** Fahrpläne wechseln zur vollen Stunde in Stufen, Verbrauch und PV ändern sich gleitend. Die Systembilanz kippt deshalb innerhalb jeder Stunde. Um 17 Uhr ist die Regelzone um :00 zu 30 % short und um :45 zu 79 %
- **Ergebnis:** Die Richtung des Kippens hängt von der Uhrzeit ab und folgt der steigenden oder fallenden Sonne (Rangkorrelation 0.47). Den Anteil des Verbrauchs konnten wir ohne Lastdaten nicht prüfen
- **Folge für das Modell:** Die Position der Viertelstunde in der Stunde ist ein Merkmal, getrennt pro Uhrzeit (B1). Dazu kommt die Änderung der Sonnenprognose über die Stunde (B2)
- **Einschränkung:** Seit dem 04.11.2026 wird der Schweizer Day-Ahead-Markt in Viertelstunden gehandelt. Erste Daten deuten darauf hin, dass das Muster seither schwächer ist

![Systembilanz innerhalb der Stunde](figures/eda_within_hour.png)

### 5.4 Sonne und Preis

- **Frage:** Wirkt die Sonne über die Richtung der Regelzone oder direkt auf den Preis? Helfen weitere Wettervariablen? (H3, H9, H10)
- **Ergebnis:** Die Sonnenprognose hängt mit der Richtung praktisch nicht zusammen (−0.08), mit dem Preis bei long aber deutlich (−0.58). Die Sonne bestimmt also das Preisniveau und nicht die Richtung
- **Ergebnis:** Bewölkung macht die Systembilanz unruhiger, das Preisband aber nicht breiter. Temperatur, Wind, Feuchte und Niederschlag tragen bei gleicher Uhrzeit und Strahlung nichts bei
- **Folge für das Modell:** Die Strahlungsprognose ist das wichtigste Wettermerkmal (B2). Die Bewölkung wird nur in B4 geprüft, die übrigen Wettervariablen lassen wir weg

![Strahlung, Systembilanz und Preis](figures/eda_radiation_tsi.png)

### 5.5 Feiertage

- **Frage:** Verhalten sich die Preise an Feiertagen anders? (H6)
- **Ergebnis:** Feiertage verhalten sich wie verstärkte Sonntage. Der Median liegt bei 8.4 statt 13.6 ct/kWh an Werktagen, und 26 % statt 8 % der Preise sind negativ
- **Ergebnis:** Gesichert ist das nicht. Es sind nur fünf Tage, und vier davon liegen im sonnigen Frühling
- **Folge für das Modell:** Feiertage sind kantonal, nur 4 von 24 gelten in allen Kantonen. Das Merkmal ist deshalb der Anteil der PV-Leistung in Kantonen mit Feiertag (B1)

![Preis nach Tagtyp](figures/eda_day_types.png)

### 5.6 Was nicht geholfen hat

| Idee | Ergebnis | Folge |
|---|---|---|
| Preise von 2025 als zusätzliche Trainingsdaten (H5) | deutlich anders verteilt, im Juli und August 36 % statt 11 % negative Preise | nur Daten ab 2026, das stützt die Vorgabe des Moduls |
| Preise der Vortage (H11) | schwacher Zusammenhang mit dem Liefertag (Rangkorrelation 0.16) | als B3 geprüft, kein Mehrwert |
| Richtung der Regelzone an den Vortagen (H2) | kaum besser als Zufall | als B4 geprüft, kein Mehrwert |
| Weitere Wettervariablen (H10) | kein Beitrag neben der Strahlung | weggelassen |
| Stauseen | nur ein Wert pro Woche, von Tag zu Tag kaum Veränderung | in keinem Modell |

![Preise 2025 und 2026](figures/eda_2025_vs_2026.png)

### 5.7 Stabilität und Länge der Vergangenheit

- **Frage:** Bleiben die Zusammenhänge über die Monate gleich, und wie viel Vergangenheit hilft? (H11, H12)
- **Ergebnis:** Im Frühling gibt es einen Bruch. Von Januar bis März sind 4 bis 7 % der Preise negativ, von April bis Juli 13 bis 17 %. Ab April sind die Zusammenhänge stabil
- **Ergebnis:** Quantile aus den letzten 56 Tagen treffen besser als kürzere Fenster und besser als alle Daten seit Januar. Sie decken aber nur 75 % statt der gewünschten 80 % ab
- **Folge für das Modell:** Die Referenz nutzt 56 Tage. Das Trainingsfenster ist bei jedem Modell eine Einstellung. Zu schmale Bänder werden nachträglich kalibriert (`calibrated_bands`)

![Quantile aus der Vergangenheit](figures/eda2_past_windows.png)

### Wichtigste Erkenntnisse

- Die Richtung der Regelzone treibt den Preis am stärksten, lässt sich am Vortag aber kaum vorhersagen
- Die Sonne bestimmt das Preisniveau, nicht die Richtung
- Die Systembilanz kippt innerhalb jeder Stunde, die Position der Viertelstunde ist deshalb ein gutes Merkmal
- Extrempreise und Unsicherheit hängen von Uhrzeit und Saison ab
- Vergangene Preise sagen wenig über den Liefertag

## 6. Von der Analyse zu den Feature-Sets

B1 bis B6 bauen aufeinander auf, `B2_DA` und `B2_ENTSOE` setzen direkt auf B2 auf. Die letzte Spalte zeigt, welcher Schritt der Analyse das Set begründet.

| Set | Inhalt | Datensätze | Begründung |
|---|---|---|---|
| B1 | Kalender: Uhrzeit, Position in der Stunde, Wochenende, Feiertage | D4 | Tagesprofil (5.2), Muster in der Stunde (5.3), Feiertage (5.5) |
| B2 | B1 plus Sonnenprognose und ihre Änderung über die Stunde | D3, D4 | die Sonne bestimmt das Preisniveau (5.4) und die Richtung des Kippens (5.3) |
| B3 | B2 plus Preisniveau bis D−2 | D1, D3, D4 | Prüfung, ob vergangene Preise helfen (5.6) |
| B4 | B3 plus Systembilanz bis D−2 und Bewölkung | D1 bis D4 | Prüfung, ob die Richtung der Vortage und die Bewölkung helfen (5.4, 5.6) |
| B5 | B4 plus Day-Ahead-Preise von D−1 | D1 bis D4, D6 | jüngste bekannte Information zum Preisniveau am Markt |
| B6 | B5 plus Lastprognose | D1 bis D4, D6, D7 | Anteil des Verbrauchs am Muster in der Stunde (5.3) |
| B2_DA | B2 plus Day-Ahead-Preise von D−1 | D3, D4, D6 | Prüfung, ob das Preisniveau am Markt allein hilft, ohne die Daten bis D−2 |
| B2_ENTSOE | B2 plus Day-Ahead-Preise, Last, Solar und Wind | D3, D4, D6, D7 | Obergrenze, weil Last, Solar und Wind um 11:00 noch nicht bekannt sind |

- B2 ist das Standard-Set der Modelle, siehe [`05_decision_log.md`](05_decision_log.md)
- B3 und B4 wurden im Quantil-LASSO geprüft und brachten keinen Mehrwert. Das passt zur Analyse, nach der die Vortage wenig über den Liefertag sagen
- `B2_DA` und `B2_ENTSOE` wurden im Gradient Boosting geprüft und brachten keinen Mehrwert, siehe [`04_models.md`](04_models.md#gradient-boosting-mit-day-ahead-preisen)
- Definiert sind die Sets in `src/energy_price/features/design.py`
- Die Ergebnisse der Modelle stehen in [`04_models.md`](04_models.md)

## Ältere Unterlagen

- [Ausführliche Fassung dieser Doku](archive/data_eda_detail.md) mit allen Quellen, Prüfungen und Hypothesen im Detail
