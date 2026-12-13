# Datengrundlage

> Stand der Erhebung: 2026-10-04; Stauseen ergänzt und geprüft am 12.10.2026. Alle Zahlen in diesem Dokument sind aus den Daten gemessen und lassen sich mit `make data` und `make figures` reproduzieren. Wo etwas eine Vermutung ist, steht es ausdrücklich so da.

> Verfügbarkeitsstatus: Am 22.10.2026 wurde im Projekt bestätigt, dass Swissgrid-Daten
> täglich bis Ende D−2 am Prognosezeitpunkt D−1 11:00 verfügbar sind. Der Laptop-Task
> wurde getestet, jedoch gingen die dabei erzeugten Abrufdaten wegen eines Scriptfehlers
> verloren. Im Projekt wurde entschieden, die Daten weiter zu verwenden: Die verfügbaren
> Indizien sprechen dafür, dass sie zum Prognosezeitpunkt bekannt waren. Diese Entscheidung
> ist von der fehlenden erhaltenen Logserie zu unterscheiden. Details stehen in
> [Prüfung des Laptop-Tasks](#prüfung-des-laptop-tasks).

## Kurzfassung

| Quelle | Was sie sagt | Zeitraum | Um 11:00 am Vortag bekannt? |
|---|---|---|---|
| **Ausgleichsenergiepreis** (Swissgrid, final) | die Zielgrösse | 01.01. bis 31.10.2026 (Sep/Okt nur für den Testlauf #53) | nur Vergangenheit, siehe Regel unten |
| **Regelzonenbilanz** (Swissgrid) | ob in der Schweiz Strom fehlte oder zu viel da war | 01.01. bis 12.12.2026 (Snapshot 13.12.) | bis Ende D−2; im Projekt am 22.10.2026 bestätigt |
| **Wetterprognosen** (ECMWF, 6 Standorte) | Sonne, Wolken, Temperatur, Wind, Niederschlag für den Liefertag | Liefertage 01.01. bis 31.10.2026 | ja, Lauf von D−2 18 UTC |
| **Feiertage** (alle 26 Kantone) | arbeitsfreie Tage | 2026 und 2027 | ja, gesetzlich festgelegt |
| **Stauseen** (BFE) | verfügbare Speicherenergie | Wochenwerte 04.01. bis 04.10.2026 | nur rechtzeitig beobachtete Snapshots, siehe [Abschnitt 6](#6-stauseen-bfe) |
| Last, Erzeugung, Day-Ahead-Preise (Energy-Charts, optional ENTSO-E) | erwarteter Verbrauch, Solar und Wind, Marktpreis von D−1 | Abruf ab Merge von #37, Historie ab 01.01.2026 | Preise bis D−1 ja; Prognosen **in Prüfung**, siehe [Abschnitt 7](#7-last-erzeugung-und-day-ahead-preise-energy-charts-und-entso-e) |

![Abdeckung der Daten](figures/coverage.png)

Die wichtigsten Befunde:

1. **Die Systembilanz erklärt den Preis sehr gut** (Rangkorrelation −0.77). Negative Preise gibt es *nur*, wenn die Schweiz zu viel Strom hat.
2. **Die Wetterprognose hängt mit negativen Preisen zusammen, aber nur mässig** (Rangkorrelation 0.45 auf Tagesebene).
3. **Sechs Wetterstandorte decken die Photovoltaik gut ab.** Mehr Standorte im Mittelland bringen kaum neue Information, weil deren Prognosen fast identisch sind.

---

## 1. Die Regel gegen Datenlecks

Die Prognose wird am Vortag (D−1) um 11:00 für alle Viertelstunden des Liefertags (D) erstellt (siehe [Meeting-Protokoll](meetings/2026-10-01_owner.md)). Ein Datenpunkt darf nur verwendet werden, wenn er **zu diesem Zeitpunkt nachweislich publiziert war**. Für jede Quelle gilt deshalb eine eigene Grenze:

```mermaid
gantt
    title Was um 11 Uhr am Vortag bekannt ist (Sommerzeit)
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H.%M
    tickInterval 6hour

    section Swissgrid
    Daten von D−2 vollständig            :done, cab, 2026-07-14 00:00, 24h
    Datei-Update, einmal beobachtet 03.21 :milestone, upd, 2026-07-15 03:21, 0m

    section Wetter ECMWF
    Lauf D−2 18 UTC gestartet            :milestone, run, 2026-07-14 20:00, 0m
    Lauf spätestens verfügbar            :milestone, avail, 2026-07-15 02:00, 0m

    section Prognose
    Ausgabe um 11 Uhr an D−1             :crit, milestone, issue, 2026-07-15 11:00, 0m
    Liefertag D mit 96 Viertelstunden    :active, day, 2026-07-16 00:00, 24h
```

*Das Datum ist ein Platzhalter, es zählen die Uhrzeiten. In der Winterzeit liegen die Swissgrid- und ECMWF-Zeiten eine Stunde früher; die Reserve bis 11:00 ist dann eine Stunde grösser.*

| Quelle | Grenze | Beleg |
|---|---|---|
| Swissgrid (Preis und Bilanz) | Daten bis **D−2, 24:00** | Tägliche Verfügbarkeit um D−1 11:00 am 22.10.2026 durch den Nutzer im Projekt bestätigt. Der bisher archivierte Einzelbeleg stammt vom 04.10.2026, 01:21 UTC (03:21 Schweizer Zeit), mit Daten bis 03.10., 23:45. Der frühere Widerspruch zur Webseite („on a weekly basis“) und die Prüfung sind unten historisch dokumentiert. Eine Echtzeit-Datei mit 30 Minuten Verzug wird weiterhin nicht vorausgesetzt. |
| Wetter | Lauf **D−2, 18 UTC** | Laut Open-Meteo sind Läufe globaler Modelle 4 bis 6 Stunden nach dem Start abrufbar. Mit 6 Stunden gerechnet bleiben bis 11:00 **9 Stunden Reserve im Sommer und 10 im Winter**, an jedem Tag 2026, auch an den Umstellungstagen. Das prüft der Test `test_every_run_of_2026_is_available_at_least_9_hours_before_issue`. |
| Feiertage | keine | durch kantonales Recht Jahre im Voraus festgelegt |
| Stauseen | letzter tatsächlich vor D−1, 11:00 abgerufener Wochenbericht | `latest_reservoir_report` prüft Abrufzeit und Berichtswoche; historische Publikationszeiten sind nicht belegt. Details in [Abschnitt 6](#6-stauseen-bfe). |
| Last, Erzeugung, Day-Ahead-Preise (Energy-Charts, ENTSO-E) | Prognosen für **D**, tatsächliche Last bis **D−2**, Day-Ahead-Preise bis **D−1**, nie der Preis von D | Im Live-Zeitraum nur, was unser Job bis D−1, 11:00 abgerufen hatte, getrennt pro Quelle. In der Historie nur Reihen, deren Verfügbarkeit die Live-Prüfung belegt hat. `known_at_issue_entsoe`, Details in [Abschnitt 7](#7-last-erzeugung-und-day-ahead-preise-energy-charts-und-entso-e). |

**Korrektur gegenüber früher:** Im ersten Entwurf stand „Daten bis D−1, 10:30“. Das ist nicht belegbar und gilt nicht mehr.

### Regel für Merkmale: Grenze statt fester Abstand

Die Grenze für Swissgrid-Daten ist ein **Zeitpunkt** (Ende von D−2), kein fester Abstand zur Zielviertelstunde. Wie weit man zurückgreifen muss, hängt deshalb von der Zielviertelstunde ab:

| Zielviertelstunde | jüngster erlaubter Wert | Abstand |
|---|---|---|
| D 00:00 | D−2 23:45 | 24 h 15 min |
| D 11:00 | D−2 23:45 | 35 h 15 min |
| D 23:45 | D−2 23:45 | 48 h |

Ein fester Abstand ist darum falsch. Beispiel: „35 Stunden zurück“ ergibt für D 23:45 den Wert von D−1 12:45, also einen Wert **nach** der Prognose um 11:00. Für D 11:00 ergibt er D−1 00:00, einen Wert, der um 11:00 noch nicht publiziert war.

**Im Code:** Die Funktion `known_at_issue(tabelle, liefertag)` in `src/energy_price/availability.py` gibt nur die Zeilen zurück, die zum Prognosezeitpunkt bekannt waren. Alle Merkmale aus Swissgrid-Daten werden damit gebildet, nie durch Verschieben um einen festen Lag. Die Tests in `tests/test_availability.py` halten die Grenze fest, auch an den Umstellungstagen.

### Zeitumstellung: Uhrzeiten, die fehlen oder doppelt vorkommen

Merkmale „zur gleichen Uhrzeit“ (`direction_d2`, `direction_d7`, die Preisquantile) suchen in der Vergangenheit dieselbe Schweizer Uhrzeit. Zweimal im Jahr gibt es diese Uhrzeit nicht genau einmal. **Es fehlen dabei keine Daten:** Die Ursache ist allein die Umrechnung von UTC in die Lokalzeit `Europe/Zurich`.

| Umstellung 2026 | Moment | Uhr | Lokaler Tag | Folge für 02:00 bis 02:45 |
|---|---|---|---|---|
| 29.03. (Winter- zu Sommerzeit) | 01:00 UTC | springt von 02:00 auf 03:00 | 92 Viertelstunden | **gibt es nicht** |
| 25.10. (Sommer- zu Winterzeit) | 01:00 UTC | springt von 03:00 zurück auf 02:00 | 100 Viertelstunden | **gibt es zweimal**, zuerst in Sommerzeit (+02:00), dann in Winterzeit (+01:00) |

**Gemessen:**

- **Lückenlos in UTC:** Preise (128'540 Viertelstunden) und Regelzonenbilanz (26'492) liegen durchgehend im 15-Minuten-Raster, ohne Lücke und ohne Duplikat.
- **Fehlende Stunde:** In der Regelzonenbilanz folgt auf 00:45 UTC (01:45+01:00) direkt 01:00 UTC (03:00+02:00). In den Preisdateien haben 26.03.2023, 31.03.2024, 30.03.2025 und 29.03.2026 je 92 Viertelstunden.
- **Doppelte Stunde:** Swissgrid schreibt sie in den XML-Dateien mit eigenem Offset, zum Beispiel `2025-10-26T02:00:00+02:00` und eine Stunde später `2025-10-26T02:00:00+01:00`. Es sind also zwei verschiedene Viertelstunden und keine Duplikate. 29.10.2023, 27.10.2024 und 26.10.2025 haben je 100 Viertelstunden.
- **Beide Durchgänge unterscheiden sich:** Am 26.10.2025 lag der Preis um 02:00 bei 20.87 und eine Stunde später, wieder um 02:00, bei −0.51 ct/kWh; um 02:45 bei −5.41 und −31.75 ct/kWh. Das dient nur als Beleg: Preise aus 2025 fliessen in keine Merkmale ein.

**Nicht gemessen:** Die lokale Regelzonenbilanz beginnt am 01.01.2026 und endet vor dem 25.10.2026. Für die Richtung gibt es daher noch keinen echten Tag mit doppelter Stunde. Die Regel unten ist dafür nur mit synthetischen Daten getestet.

**So behandeln wir es**, festgehalten in `direction_at_clock` in `src/energy_price/features/dataset.py` und in `tests/test_features_dataset.py`:

| Fall | Wert der Richtung | Begründung |
|---|---|---|
| Normale Uhrzeit | +1 long, −1 short | `tsi_mw < 0` ist short, wie in der Auswertung |
| Uhrzeit fehlt am Bezugstag | **0**, „keine Information“ | Ein fehlender Wert würde den ganzen Liefertag entfernen, und zwar für alle Modelle, weil alle auf denselben Viertelstunden verglichen werden |
| Uhrzeit doppelt am Bezugstag | **Mittel beider Richtungen**: −1 oder +1 bei Übereinstimmung, sonst 0 | Beide Durchgänge sind echte Beobachtungen derselben Uhrzeit. Sie teilen sich auch in der Referenz einen Slot |
| Bezugstag ganz ohne Daten | fehlend | Das ist eine echte Datenlücke und keine Folge der Uhr |

| Liefertag | Merkmal | Bezugstag | Betroffen |
|---|---|---|---|
| 31.03.2026 | `direction_d2` | 29.03. (kurz) | 02:00 bis 02:45 erhalten 0 |
| 05.04.2026 (Validierung) | `direction_d7` | 29.03. (kurz) | 02:00 bis 02:45 erhalten 0 |
| 27.10.2026 (Test) | `direction_d2` | 25.10. (lang) | 02:00 bis 02:45 erhalten das Mittel |
| 01.11.2026 | `direction_d7` | 25.10. (lang) | 02:00 bis 02:45 erhalten das Mittel |

**Tagesmerkmale** (`price_mean_d2`, `tsi_mean_d2`, `short_share_d2`) brauchen keine Sonderregel: Sie mitteln über alle Viertelstunden des Tages, also 92, 96 oder 100. Die **Preisquantile** rechnen wie die Referenz, nach einem kurzen Tag also mit einem Wert weniger für 02:xx und nach einem langen Tag mit einem mehr. Am **Liefertag 25.10.** erhalten beide Durchgänge von 02:xx dieselben Merkmale, weil sie dieselbe Uhrzeit haben.

### Mindesthistorie der Preis- und Bilanzmerkmale

Es zählen nur Daten ab 01.01.2026 (Owner-Entscheid Einpreissystem), auch wenn `BG-AEP` schon ab Juli 2025 publiziert ist. Die Quantile brauchen mindestens **28 Tage** (`MIN_HISTORY_DAYS`), das Fenster wächst danach bis auf 56 Tage. Vier volle Wochen enthalten jeden Wochentag gleich oft und lassen rund 3 Werte jenseits von P10 und P90.

| Merkmal | Erster Liefertag mit Wert |
|---|---|
| `price_mean_d2`, `tsi_mean_d2`, `short_share_d2`, `direction_d2` | 03.01.2026 |
| `direction_d7` | 08.01.2026 |
| `price_mean_7d` | 09.01.2026 |
| `price_q10_56d`, `price_q50_56d`, `price_q90_56d` | 30.01.2026 |

Damit beginnt das Training von `B3` und `B4` am 30.01.2026, das von `B1` und `B2` weiterhin am 01.01.2026. Beim ersten Fit der Validierung (Ursprung 01.04.) sind das 60 statt 89 Tage. Ein Vergleich mit `B2` beruht also nicht auf identischen Trainingszeilen.

**Unvollständige Tage:** Ohne vollständigen D−2 bleiben alle Merkmale der betroffenen Quelle leer. `price_mean_7d` braucht alle 7 Tage und `direction_d7` den vollständigen D−7, beide mitteln nie über weniger Tage. Die Quantile lassen einen unvollständigen Tag innerhalb des Fensters dagegen ganz weg und rechnen weiter, solange mindestens 28 ganze Tage bleiben. Nur in diesem Fall weichen sie von der Referenz ab, die auch die vorhandenen Viertelstunden eines solchen Tages verwendet. Von Januar bis August 2026 sind alle Preistage vollständig, die Abweichung kommt also bisher nicht vor.

### Bekanntes Restrisiko: Swissgrid überschreibt Werte

Für Januar bis August ist der Preis in der Swissgrid-Datei **zu 100 % identisch mit dem finalen Monatspreis**. Swissgrid ersetzt die provisorischen Werte also später durch finale. Um 11:00 hätte man aber nur provisorische Werte gekannt. Das betrifft jedes Merkmal aus vergangenen Preisen, egal ob aus den Monatsdateien (`balance_prices.parquet`) oder aus der Regelzonenbilanz (`price_ct_kwh`). Ob Swissgrid auch die Systembilanz (`tsi_mw`) nachträglich ändert, ist unbekannt. Selbst die Einhaltung der Grenze aus dem vorherigen Abschnitt verhindert diesen Effekt nicht: Ein Rückblick mit diesen Daten ist darum leicht zu optimistisch. Gemessen für September und Oktober (#53, 13.12.2026): Der Snapshot vom 04.10. wich bei 10 von 2880 Septemberpreisen ab (max. 1.5 ct/kWh), der Snapshot vom 15.11. bei 8 von 2980 Oktoberpreisen (max. 0.39 ct/kWh). Für die übrigen Monate ist die Grösse **noch nicht gemessen**. Darum speichern wir jede Version als Snapshot (siehe [Abschnitt 3](#3-swissgrid-regelzonenbilanz)): Der Snapshot vom 04.10. enthält für September und Oktober noch provisorische Werte. Sobald die finalen Septemberpreise publiziert sind (bis zum 15. Arbeitstag im Oktober), lässt sich der Unterschied direkt vergleichen.

---

## 2. Ausgleichsenergiepreis

Die Zielgrösse, bereits mit dem Repo geliefert (`data/ausgleichpreis/`, Aufbereitung in `src/energy_price/data/swissgrid.py`, beschrieben im [README](../README.md#data)). Seit 2026 gilt **ein** Preis pro Viertelstunde (`aep_ct_kwh`), vorher zwei (`long_ct_kwh`, `short_ct_kwh`). Gemäss Owner-Entscheid verwenden wir nur 2026: 29'184 Viertelstunden, final bis 31.10.2026. September und Oktober sind die Testperiode und gehen in keinen Entwicklungslauf ein (`development_inputs`).

**Beleg der Finalität für September und Oktober (#53, geprüft am 13.12.2026):**

| Monat | Datei | `printedAt` | gleich wie Snapshot 13.12.2026? | provisorische Werte im älteren Snapshot |
|---|---|---|---|---|
| September | `2026/swissgrid-prices-for-imbalance-energy-260901-261001.*` | 19.10.2026 | ja, alle 2880 Viertelstunden | 10 (Snapshot 04.10.) |
| Oktober | `2026/swissgrid-prices-for-imbalance-energy-261001-261101.*` | 18.11.2026 | ja, alle 2980 Viertelstunden | 8 (Snapshot 15.11.) |

Swissgrid ersetzt provisorische Preise bis zum 15. Arbeitstag des Folgemonats. Der Snapshot der Regelzonenbilanz vom 13.12.2026 (`control-area-balance-2026_2026-12-13T15-13-02Z.csv`, Quelle siehe [Abschnitt 3](#3-swissgrid-regelzonenbilanz)) liegt weit danach und enthält dieselben Preise wie die Monatsdateien. Die Monatsdateien sind also final. Geprüft wurde der Snapshot, nicht ein neuer Download der Monatsdateien.

Wie der Preis berechnet wird, erklärt [overview.md](overview.md).

---

## 3. Swissgrid Regelzonenbilanz

### Was das ist

Die Schweiz ist **eine Regelzone**, vorstellbar als ein grosses Becken, in das alle einspeisen und aus dem alle entnehmen. Die **Systembilanz** (*Total System Imbalance*, TSI) sagt für jede Viertelstunde, ob in diesem Becken Strom fehlte oder zu viel da war:

| TSI | Bedeutung | Swissgrid ruft ab | Preis |
|---|---|---|---|
| **negativ** (short) | Strom fehlt | positive Regelenergie | A, eher hoch |
| **positiv** (long) | zu viel Strom | negative Regelenergie | B, eher tief, oft negativ |

Die Vorzeichen-Konvention steht so auf der Swissgrid-Webseite und ist in unseren Daten bestätigt: Median-Preis **18.9 ct/kWh bei short**, **5.6 ct/kWh bei long**.

### Was in der Datei steht

`control-area-balance-2026.csv`, eine Zeile pro Viertelstunde, Werte in MW (Viertelstundenmittel). Swissgrid bezeichnet sie als „indicative estimates calculated from real-time systems“.

| Spalte | Bedeutung |
|---|---|
| `tsi_mw` | Systembilanz, siehe oben |
| `afrr_pos_mw`, `afrr_neg_mw` | abgerufene automatische Regelenergie (Sekundärregelung) |
| `mfrr_sa_pos_mw`, `mfrr_sa_neg_mw` | abgerufene manuelle Regelenergie, geplante Aktivierung (Tertiärregelung) |
| `mfrr_da_pos_mw`, `mfrr_da_neg_mw` | manuelle Regelenergie, direkte Aktivierung. **2026 durchgehend 0** |
| `igcc_import_mw`, `igcc_export_mw` | Ausgleich über den europäischen Netzregelverbund (in der Datei „NRV“) |
| `frce_pos_mw`, `frce_neg_mw` | verbleibende Regelabweichung (*Frequency Restoration Control Error*) |
| `price_ct_kwh` | Ausgleichsenergiepreis (für abgeschlossene Monate identisch mit dem finalen Preis) |

### Was sie mit dem Preis zu tun hat

![Systembilanz und Preis](figures/tsi_vs_price.png)

*Die Grafik vergleicht Systembilanz und Preis **derselben** Viertelstunde, um den Mechanismus zu zeigen. Für ein Modell ist das verboten: Die Bilanz der Zielviertelstunde ist um 11:00 am Vortag unbekannt (siehe [Regel für Merkmale](#regel-für-merkmale-grenze-statt-fester-abstand)).*

- Anteil short: 54.7 % der Viertelstunden 2026.
- **Negative Preise: 0.0 % bei short, 23.4 % bei long.** Ab +400 MW sind es 85 %.
- Rangkorrelation TSI und Preis: **−0.77**.
- **Beobachtung, keine Erklärung:** Die auf der Swissgrid-Webseite genannten Knappheitsschwellen (−1200 MW / +1000 MW) wurden 2026 nie erreicht; die TSI lag zwischen −1072 und +792 MW. Die 43 Viertelstunden mit Preisen unter −100 ct/kWh hatten eine TSI von im Median +335 MW. Die Extrempreise kommen demnach aus den Preisen der abgerufenen Regelenergie, nicht aus der Knappheitskomponente. Ob die Schwellen auf der Webseite für 2026 noch gelten, ist offen.

**Wozu wir sie brauchen:** Die Bilanz *des Liefertags* kennt niemand um 11:00. Aber ihre Muster bis D−2 (wie oft war das System zu welcher Tageszeit short, wie stark schwankt es gerade) sind erlaubte Merkmale.

### Wie sie gespeichert wird

Weil sich die Datei nachträglich ändert, wird **jede neue Version als Snapshot** abgelegt: `data/control_area_balance/snapshots/control-area-balance-2026_<Abrufzeit UTC>.csv`. `manifest.csv` hält für jeden Snapshot Abrufzeit, `Last-Modified`, SHA-256-Prüfsumme und Zeitraum fest. Ist der Inhalt unverändert, wird nichts gespeichert. Erster Snapshot: 2026-10-04, 13:47:09 UTC, 26'492 Viertelstunden.

`fetch_log.csv` protokolliert zusätzlich **jeden** Abruf, auch wenn sich nichts geändert hat: Zeitpunkt, `Last-Modified`, letzter Zeitstempel in der Datei und `days_behind`, also wie viele Tage der letzte vollständige Tag hinter dem Abruftag liegt.

### Prüfung des Laptop-Tasks

Der tägliche Abruf mit `make fetch-cab` um 10:30 auf Lucas Laptop wurde über macOS
`launchd` mit dem Label `ch.fhnw.energy-price.fetch-cab` getestet. Bei einem Fehler
im Script gingen die dabei erzeugten Abrufdaten verloren. Im aktuellen Checkout ist
die tägliche Serie deshalb nicht mehr vollständig nachvollziehbar:

- `data/control_area_balance/snapshots/fetch_log.csv` enthält genau einen Eintrag,
  vom 04.10.2026 um 17:21 Schweizer Zeit. Er weist Daten bis 03.10.2026, 23:45 aus
  (`days_behind = 1`).
- Eine tägliche Logserie vom 05. bis 18.10. ist nicht eingecheckt, weil die Taskdaten
  durch den Scriptfehler verloren gingen.
- Das `launchd`-Manifest und ein eigener Shell-Task sind nicht im Repository vorhanden.
- `src/energy_price/data/fetch_swissgrid.py` protokolliert jeden ausgeführten Abruf
  im Log und speichert geänderte Dateien als Snapshots. Der Code allein belegt nicht,
  dass der Task täglich lief oder vor 11:00 endete.

Am 22.10.2026 wurde die tägliche Verfügbarkeit bis Ende D−2 im Projekt bestätigt.
Die Entscheidung ist, die Swissgrid-Daten gemäss dieser Grenze weiter zu verwenden,
weil die verfügbaren Indizien dafür sprechen, dass sie zulässig sind. Der verlorene
Task-Log bedeutet, dass die tägliche Serie nicht mehr nachträglich aus diesem Checkout
reproduziert werden kann. Die Projektentscheidung und der erhaltene Einzelabruf sind
die dokumentierte Grundlage; ein vollständiger Abrufnachweis liegt nicht vor.

### Bereinigung zukünftiger Zeilen

Die Quelldateien und Snapshots dürfen Zeilen enthalten, die relativ zu einem
bestimmten Liefertag noch in der Zukunft liegen. Die Aufbereitung entfernt diese
Zeilen nicht global aus den Rohdaten, sondern begrenzt Swissgrid-Merkmale je
Liefertag: `known_at_issue(frame, day)` in `src/energy_price/availability.py`
behält nur Zeitstempel vor D−1 00:00 Schweizer Zeit. Damit gelangen weder Daten
von D−1 noch vom Liefertag D in Swissgrid-Features. Die Regel wird in
`tests/test_availability.py` geprüft.

Für Wettermerkmale wird der archivierte ECMWF-Lauf D−2 18 UTC gewählt. Die
Aufbereitung ordnet Wetterwerte dem passenden Liefertag zu, statt zukünftige
Läufe über Zeitstempel hinweg einzumischen. Stausee-Merkmale werden über
`latest_reservoir_report` zusätzlich nach Abrufzeit begrenzt. Diese Prüfungen
schützen die Modellmerkmale; sie ersetzen keinen nachträglichen Abruflog-Audit,
da die Laptop-Task-Logs durch den Scriptfehler verloren gingen.

---

## 4. Wetterprognosen an sechs Standorten

### Warum Wetter

Wenn die Sonne anders scheint als prognostiziert, liefern PV-Anlagen mehr oder weniger als geplant. Die Bilanzgruppen weichen von ihren Fahrplänen ab, und die Systembilanz entsteht. **Photovoltaik ist dabei der entscheidende Faktor:** Laut BFE-Register sind 8'829 MW PV installiert, aber nur 110 MW Windkraft. Darum sind Strahlung und Bewölkung die wichtigsten Variablen.

### Woher: archivierte Prognosen, nicht gemessenes Wetter

Für einen ehrlichen Rückblick braucht es das Wetter, **das um 11:00 prognostiziert war**, nicht das, das tatsächlich eintrat. Quelle ist das Modell **ECMWF IFS** (9 km Auflösung) über die [Open-Meteo Single Runs API](https://open-meteo.com/en/docs/single-runs-api). Diese liefert einzelne, archivierte Modellläufe, für ECMWF ab März 2024.

Zwei bequemere Wege von Open-Meteo wurden bewusst **verworfen**, weil sie lecken würden:

| API | Problem |
|---|---|
| Historical Forecast API | setzt die ersten Stunden *jedes* Laufs zusammen, also Prognosen von kurz vor der Zielzeit |
| Previous Runs API | rechnet „24 h vor der Zielzeit“. Für 23:45 am Liefertag wäre das ein Lauf von 23:45 am Vortag, lange nach 11:00 |

Die MeteoSwiss-Modelle (ICON-CH1/CH2, 1 bis 2 km) wären feiner, sind im Archiv aber erst ab April 2026 vorhanden. Für Januar bis März fehlen sie, getestet am 15.01.2026.

### Warum genau diese sechs Standorte

**Schritt 1: Wo steht die PV?** Grundlage ist das amtliche [BFE-Register aller Produktionsanlagen](https://data.geo.admin.ch/ch.bfe.elektrizitaetsproduktionsanlagen/) mit 337'455 PV-Anlagen, Leistung und Koordinaten. 1.7 % der Leistung haben keine Koordinaten und bleiben aussen vor.

**Schritt 2: Wie viele Standorte?** Ein leistungsgewichtetes k-Means sucht für 1 bis 12 Standorte die Punkte, die der PV-Leistung im Mittel am nächsten sind.

![Nutzen weiterer Standorte](figures/site_count.png)

| Standorte | mittlere Distanz der PV-Leistung zum nächsten Standort | Anteil PV innerhalb 25 km |
|---|---|---|
| 1 | 75 km | 8 % |
| 3 | 41 km | 21 % |
| **6** | **27 km** | **50 %** |
| 9 | 21 km | 65 % |
| 12 | 18 km | 80 % |

Von 1 auf 6 Standorte sinkt die Distanz um 48 km, von 6 auf 12 nur noch um 9 km. Die Kurve hat keinen scharfen Knick; **sechs ist eine Abwägung**, gestützt auf drei weitere Gründe:

1. **Das Wettermodell rechnet in 9-km-Zellen,** und benachbarte Standorte im Mittelland haben fast identische Prognosen. Die Korrelation der täglichen Strahlungsprognose liegt zwischen den fünf Mittelland-Standorten bei **0.93 bis 0.99**. Ein siebter Standort im Mittelland würde praktisch dieselbe Zahl noch einmal liefern.
2. **Das Tessin ist anders:** Mit den anderen korreliert es nur zu **0.85 bis 0.90**, weil die Alpensüdseite oft anderes Wetter hat. Deshalb bleibt Vira als eigener Standort, obwohl er nur 5 % der Leistung vertritt.
3. **Wenig Trainingsdaten:** Für 2026 gibt es rund 240 Liefertage mit Preis. Jeder Standort bringt 15 Variablen mal 25 Stunden. Mehr Standorte hiessen viel mehr Merkmale bei gleich wenig Tagen, also mehr Risiko für Überanpassung.

![Korrelation zwischen den Standorten](figures/site_correlation.png)

**Schritt 3: Vom Schwerpunkt zur Gemeinde.** Ein Schwerpunkt kann im See liegen; das passierte beim Genfersee. Jeder Schwerpunkt wird deshalb auf die nächstgelegene Gemeinde mit PV-Anlagen verschoben. Daher die eher kleinen Orte: Sie sind die Mitte der PV-Leistung ihrer Region, nicht die grössten Städte.

![PV-Karte mit Standorten](figures/pv_map_sites.png)

| Standort | Kanton | vertritt | PV-Anteil | Gitterzelle von Open-Meteo |
|---|---|---|---|---|
| Hedingen | ZH | Zürich, Aargau, Luzern, Zug | 27 % | 47.276, 8.382, 503 m |
| Waldstatt | AR | Ostschweiz | 18 % | 47.417, 9.295, 838 m |
| Neuenegg | BE | Bern, Freiburg | 17 % | 46.924, 7.293, 537 m |
| Holderbank SO | SO | Jurasüdfuss, Basel | 17 % | 47.346, 7.807, 652 m |
| Rivaz | VD | Genfersee, Wallis | 15 % | 46.503, 6.790, 447 m |
| Vira (Gambarogno) | TI | Alpensüdseite | 5 % | 46.081, 8.871, 230 m |

Open-Meteo wählt die nächste *Land*-Zelle: Rivaz liegt auf 447 m, also über dem Genfersee (372 m). Die Zelle für Vira liegt rund 7 km südlich am Lago Maggiore.

Die Standortwahl ist reproduzierbar (`make sites`) und lässt sich mit `N_SITES` in `src/energy_price/data/pv_sites.py` ändern.

### Was gespeichert ist

- **Rohdaten:** `data/weather/ecmwf_ifs/run_<Lauf>.json`, ein unverändertes API-Ergebnis pro Lauf mit Abfrage-URL und Abrufzeit. 304 Läufe, 19 MB. Die 26 Läufe 04.10. bis 29.10. (Liefertage 06.10. bis 31.10.) wurden am 07.11. aus demselben Archiv geholt und für #53 vom Branch `exp/25-hourly-model-selection` übernommen.
- **Aufbereitet:** `data/processed/weather_forecasts.parquet`. Pro Liefertag und Standort 25 Stundenwerte von D 00:00 bis D+1 00:00, am kurzen Tag im März 24.

| Variable | Einheit | Art |
|---|---|---|
| `shortwave_radiation` (Globalstrahlung), `direct_radiation`, `diffuse_radiation`, `direct_normal_irradiance` | W/m² | Mittel der vorangehenden Stunde |
| `sunshine_duration` | s | Summe der vorangehenden Stunde |
| `precipitation` (mm), `snowfall` (cm) | | Summe der vorangehenden Stunde |
| `cloud_cover`, `cloud_cover_low`, `_mid`, `_high` | % | Momentwert |
| `temperature_2m` (°C), `relative_humidity_2m` (%) | | Momentwert |
| `wind_speed_10m`, `wind_speed_100m` | km/h | Momentwert |

Weil Strahlung und Niederschlag die *vorangehende* Stunde beschreiben, ist der Wert von D+1 00:00 enthalten: Er gehört zur letzten Stunde von D.

### Lücken im Archiv

| Was | Betroffen | Umgang |
|---|---|---|
| `snow_depth` | fehlt an 219 von 278 Tagen | heruntergeladen, aber **nicht verwendet** |
| Strahlung, Sonnenscheindauer, Wind 10 m, Luftfeuchte | 24.06.2026, alle Standorte | bleibt leer |
| Luftfeuchte | 12.06.2026, alle Standorte | bleibt leer |

Die Lücken werden bewusst **nicht** mit Werten aus anderen Läufen gefüllt. Ein späteres Modell soll gezielt damit umgehen. Die Liste steht in `data/processed/weather_missing.csv`.

### Erster Blick: Wetter und negative Preise

![Strahlung und negative Preise](figures/radiation_vs_negative.png)

| Viertel der Tage nach Strahlungsprognose | Anteil negativer Preise | Median-Preis |
|---|---|---|
| trübste 25 % | 5 % | 14.1 ct/kWh |
| zweites Viertel | 10 % | 15.3 ct/kWh |
| drittes Viertel | 13 % | 14.5 ct/kWh |
| sonnigste 25 % | 15 % | 10.9 ct/kWh |

Ein Zusammenhang ist da, aber er ist **mässig** (Rangkorrelation 0.45 über 242 Tage). Ein Teil davon ist Saison: Innerhalb einzelner Monate schwankt die Korrelation zwischen −0.28 (März) und +0.36 (Februar). Die Wetterprognose allein wird den Preis also nicht erklären. Ob sie *zusammen* mit der Systembilanz hilft, ist eine Frage für die Modellierung.

---

## 5. Feiertage

Feiertage sind in der Schweiz **kantonal**: Nur 4 von 24 Feiertagen 2026 gelten in allen 26 Kantonen.

![Feiertage 2026](figures/holidays_2026.png)

- **Quelle:** Python-Paket [`holidays`](https://pypi.org/project/holidays/) 0.105, nur die Kategorie „public“ (gesetzliche Feiertage), deutsche Namen. Gespeichert in `data/meta/holidays_ch.csv` (Datum, Kanton, Name), 2026 und 2027.
- **Geprüft:** Die beweglichen Feiertage 2026 stimmen mit dem Osterdatum (5. April) überein: Karfreitag 3.4., Ostermontag 6.4., Auffahrt 14.5., Pfingstmontag 25.5., Fronleichnam 4.6.
- **Nicht enthalten:** Brückentage, Schulferien und nicht gesetzliche Bräuche, zum Beispiel der Berchtoldstag in Zürich (in 6 anderen Kantonen ist er gesetzlich und enthalten).

Für ein Modell bietet sich an, pro Tag zu zählen, wie viele Kantone frei haben, oder wie viel Prozent der PV-Leistung in Kantonen mit Feiertag liegt (`pv_capacity_by_canton.csv`).

---

## 6. Stauseen: BFE

Wöchentliche [BFE-Stauseedaten](https://www.bfe.admin.ch/de/fuellungsgrad-speicherseen),
abgerufen direkt aus der [offiziellen CSV](https://www.bfe-ogd.ch/ogd17/ogd17_fuellungsgrad_speicherseen.csv).
Die Quelle liefert **GWh**; unsere Tabelle rechnet in **TWh** (Division durch 1000).
Ältere Energy-Charts-Snapshots bleiben für die beobachtete Historie erhalten.

### Was enthalten die Daten?

| Grösse | Bedeutung |
|---|---|
| `reference_date` | Referenzsonntag des Wochenberichts |
| `region` | Wallis, Graubünden, Tessin, übrige Schweiz und berechnetes Schweizer Total |
| `stored_twh`, `capacity_twh` | gespeicherte Energie und maximale Kapazität in TWh |
| `filling_pct` | Füllungsgrad: `100 * stored_twh / capacity_twh` |
| `fetched_at_utc` | Zeitpunkt, an dem wir diese Version tatsächlich abgerufen haben |

### Ablauf und Dateien

```bash
make fetch-reservoirs   # aktuelles Jahr; geänderte Rohantwort als Snapshot speichern
make data              # Parquet-Tabelle aufbereiten
make figures-reservoirs # die beiden Grafiken unten neu erzeugen
```

| Pfad | Inhalt |
|---|---|
| `src/energy_price/data/reservoir.py` | Download, Prüfung, Berechnungen und Auswahl zur Prognosezeit |
| `data/reservoirs/snapshots/reservoirs-<Jahr>_<Abrufzeit UTC>.json` | CSV-Text in einem JSON-Snapshot mit Abrufmetadaten; ältere Versionen enthalten Energy-Charts-JSON |
| `data/reservoirs/snapshots/manifest.csv` | eine Zeile pro gespeicherter Version |
| `data/reservoirs/snapshots/fetch_log.csv` | jeder Abruf, auch ohne Änderung |
| `data/processed/reservoir_filling.parquet` | eine Zeile pro Snapshot, Woche und Region |

### Speicherinhalt und regionale Füllungsgrade

Die Grafiken verwenden pro Quelljahr den neuesten gespeicherten Snapshot.
Die Snapshot-Versionen werden deshalb nicht doppelt gezählt. Das ist eine Datenübersicht;
für historische Prognosen gilt zusätzlich die Verfügbarkeitsprüfung weiter unten.

![Schweizer Speicherinhalt und Kapazität](figures/reservoir_energy.png)

Der Schweizer Inhalt fällt bis zum 19.04. auf **1.051 TWh** und steigt danach bis
zum 20.09. auf **6.639 TWh**. Der letzte Bericht vom 04.10. enthält **6.572 TWh**.

![Füllungsgrad der vier Regionen und der Schweiz](figures/reservoir_filling.png)

Die Prozentwerte machen Regionen mit unterschiedlichen Kapazitäten vergleichbar.
Die saisonalen Verläufe unterscheiden sich; ein Nutzen für die Preisprognose ist noch nicht gemessen.

### Unsere gespeicherten Snapshots

| Abruf (Schweizer Zeit) | Quelle | Wochen | Letzter Referenzsonntag | Schweizer Inhalt | Füllungsgrad |
|---|---|---|---|---|---|
| [08.10.2026, 17:36](../data/reservoirs/snapshots/reservoirs-2026_2026-10-08T15-36-12-947780Z.json) | Energy-Charts | 39 | 27.09.2026 | 6.588 TWh | 74.1 % |
| [12.10.2026, 18:07](../data/reservoirs/snapshots/reservoirs-2026_2026-10-12T16-07-18-428013Z.json) | Energy-Charts | 39 | 27.09.2026 | 6.588 TWh | 74.1 % |
| [12.10.2026, 19:17](../data/reservoirs/snapshots/reservoirs-2026_2026-10-12T17-17-15-433908Z.json) | BFE direkt | 40 | 04.10.2026 | 6.572 TWh | 73.9 % |

Zwischen den zwei Energy-Charts-Versionen änderte sich nur das Metadatenfeld `date`.
Der direkte BFE-Abruf liefert dagegen einen zusätzlichen Wochenbericht. Die Tabelle
enthält **590 Zeilen** (195 + 195 + 200); der neueste Stand allein hat 200 Zeilen.

### Aktueller Stand und Verfügbarkeit

Bei jedem Abruf wird die Originalquelle mit dem letzten gespeicherten Stand verglichen:
Die Ausgabe unterscheidet **neue Wochen**, **revidierte Werte** und **unveränderte Werte**.
Zusätzlich wird das Alter des Referenzsonntags in Kalendertagen angegeben. `unchanged`
bedeutet eine identische Rohantwort; ein Abruf garantiert keine neue Berichtswoche.
Aktuell ist der BFE-Bericht vom 04.10. beim Abruf am 12.10. acht Kalendertage alt.
Die CSV enthält die gesamte Historie; beim Aufbereiten wird das angefragte Jahr ausgewählt.
Für Prognosen wählt `latest_reservoir_report(table, delivery_day)` nur Versionen,
die an **D−1 um 11:00** bereits abgerufen waren. Historische Publikationszeiten
sind nicht belegt.

---

## 7. Last, Erzeugung und Day-Ahead-Preise (Energy-Charts und ENTSO-E)

> Stand 24.11.2026 ([#37](https://github.com/ibidreli/energy_price_prediction/issues/37)): Der Abruf ist eingerichtet. Die Verfügbarkeitsprüfung beginnt mit dem ersten geplanten Lauf. Bis zum Entscheid gelten alle Prognosen in der Historie als **nicht belegt**.

### Warum

H8 in [`eda.md`](eda.md) erklärt das Kippen der Systembilanz innerhalb der Stunde mit der Steigung der Residuallast (Verbrauch minus PV). Den Anteil des Verbrauchs konnte die EDA nicht prüfen, weil Lastdaten fehlten. Ausserdem gilt laut Preisformel der Swissix-Day-Ahead-Preis, wenn weder aFRR noch mFRR abgerufen wurden ([`overview.md`](overview.md), Bilanzgruppenvorschriften v3.2, Ziffer 7.1). Der Preis von D−1 ist um 11:00 bekannt und einen Tag jünger als alle Swissgrid-Daten.

### Zwei Quellen für dieselben Daten

Das Issue sah die ENTSO-E-Transparenzplattform vor. Deren API verlangt aber einen Token, den ENTSO-E erst nach einer Anfrage per E-Mail freischaltet. Darum ist die Hauptquelle **Energy-Charts** (Fraunhofer ISE, [api.energy-charts.info](https://api.energy-charts.info)), deren API ohne Konto und ohne Schlüssel funktioniert. Massgebend sind die Daten, nicht die Quelle:

| Quelle | Schlüssel | Ordner | Läuft |
|---|---|---|---|
| Energy-Charts | keiner | `data/entsoe/energy_charts/` | immer |
| ENTSO-E-API | Token (`ENTSOE_API_TOKEN`) | `data/entsoe/entsoe_api/` | nur, wenn das Repository-Secret gesetzt ist |

Herkunft und Lizenz stehen im Feld `license` jeder Antwort (Stand 25.11.2026):

- **Preise:** „CC BY 4.0 from Bundesnetzagentur | SMARD.de“. Laut API-Dokumentation übernimmt Energy-Charts sie für CH, DE-LU, FR, IT-North und AT unverändert von SMARD; die Preise selbst stammen aus der Day-Ahead-Auktion.
- **Lastprognose, Solar- und Windprognose, tatsächliche Last:** „CC BY 4.0, attribution: energy-charts.info“. Die ursprüngliche Quelle nennen weder die Antwort noch die API-Dokumentation. Vermutlich ist es die ENTSO-E-Transparenzplattform, belegt ist das nicht.

Kommt der Token später, läuft die ENTSO-E-API zusätzlich. So lässt sich auch messen, ob ENTSO-E früher publiziert als Energy-Charts.

### Was abgerufen wird

Schweiz, Preise zusätzlich für die Nachbarzonen. Last und Erzeugung in MW, Preise in EUR/MWh.

| Reihe (`series`) | Energy-Charts | ENTSO-E-API | Benötigt für Liefertag D |
|---|---|---|---|
| `load_day_ahead` | `public_power_forecast`, `production_type=load`, stündlich | A65, Prozess A01 | Prognose für D |
| `solar_day_ahead` | `public_power_forecast`, `production_type=solar`, stündlich | A69, Produktionstyp B16 | Prognose für D |
| `wind_day_ahead` | `public_power_forecast`, `production_type=wind_onshore`, stündlich | A69, B18 und B19 | Prognose für D |
| `load_actual` | `public_power`, Reihe `load`, stündlich | A65, Prozess A16 | Werte bis D−2 |
| `load_week_ahead` | **gibt es nicht** | A65, Prozess A31 (Minimum und Maximum pro Tag) | Prognose für D, nur als Rückfall |
| `price_day_ahead` | `price`, Zonen CH, DE-LU, FR, IT-North, AT | A44 | Preise bis D−1 |

- **Preise:** Die Auktion für D−1 lief an D−2 (CH Schluss 11:00, Resultat ab 11:10). **Der Preis von D ist ausgeschlossen**, er erscheint erst an D−1 um 11:10.
- **Auflösung:** Der CH-Preis ist bis 03.11.2026 stündlich, ab 04.11.2026 viertelstündlich. Die Nachbarzonen sind das ganze Jahr viertelstündlich. Eine Energy-Charts-Antwort über den Wechsel meldet im Kopf `PT1H`, enthält aber Viertelstundenzeilen. Der Parser leitet die Dauer jeder Zeile deshalb aus dem Abstand zu den Nachbarzeilen ab und füllt dabei nie eine fehlende Viertelstunde.
- **Wochenprognose:** Sie fehlt bei Energy-Charts. Im Issue ist sie nur ein möglicher Rückfall; der andere Rückfall, die tatsächliche Last bis D−2, ist vorhanden.

### Warum die Verfügbarkeit belegt werden muss

- Die EU-Regel (Verordnung 543/2013) verlangt die Publikation spätestens zwei Stunden vor Auktionsschluss. Die Schweiz ist an diese Verordnung **nicht gebunden**, und Energy-Charts übernimmt die Daten mit eigener Verzögerung.
- Keine der Quellen sagt, **wann** ein Wert publiziert wurde. `createdDateTime` (ENTSO-E) und `generated_at` (Energy-Charts) sind der Zeitpunkt der Antwort, nicht der Publikation.
- Beleg ist deshalb allein unsere eigene, gespeicherte Abrufzeit, analog zu `latest_reservoir_report` (Abschnitt 6).
- **Erster Hinweis, noch kein Beleg:** Bei einem Testabruf am 24.11.2026 um 13:56 lag die Lastprognose für den 25.11. vollständig vor, die Solar- und Windprognose für den 25.11. noch nicht.

### Wie abgerufen wird

- **Planung:** Der Job [`.github/workflows/fetch-entsoe.yml`](../.github/workflows/fetch-entsoe.yml) läuft auf GitHub Actions, nicht auf einem Laptop, täglich um 08:17, 09:17, 10:17, 10:37 und 15:17 Schweizer Zeit, bis mindestens Februar 2027. Die Zeiten sind in UTC geplant und gelten bis zur Sommerzeit am 28.03.2027. Geplante Läufe starten bei GitHub oft verspätet. Darum liegt der letzte Lauf vor 11:00 mit Reserve bei 10:37 statt 10:45. Gezählt wird die **protokollierte** Abrufzeit, nicht die geplante.
- **Was ein Lauf holt:** jede Reihe für den Vortag, den Abruftag und den Folgetag. Für die Prognose, die an D−1 ausgegeben wird, sind das D−2 (tatsächliche Last), D−1 (Preise) und D (Prognosen). Bei Energy-Charts deckt eine Anfrage alle drei Tage ab, bei der ENTSO-E-API ist es eine Anfrage pro Tag.
- **Ratenbegrenzung:** Energy-Charts antwortete am 24.11.2026 nach etwa einem Dutzend schneller Anfragen mit `429 Too Many Requests`. Der Abruf wartet darum 8 Sekunden zwischen den Anfragen und wiederholt eine gebremste Anfrage nach 1 und nach 2 Minuten. Ein Live-Lauf braucht so gut eine Minute.
- **Snapshots:** Ändern sich die Werte gegenüber dem letzten Snapshot derselben Reihe und desselben Zeitraums, wird die Rohantwort unter `<quelle>/snapshots/` gespeichert. `manifest.csv` hält dazu Abrufzeit, Prüfsummen, Zeitraum und die URL **ohne Token** fest. Verglichen wird eine Prüfsumme der Werte (`data_sha256`), nicht der Rohbytes, weil beide Quellen den Zeitpunkt der Antwort mitschicken.
- **Log:** `fetch_log.csv` hat eine Zeile pro Anfrage und Tag, auch für erfolglose und unveränderte Anfragen. `status` ist `ok`, `no_data` (noch nichts publiziert), `http_error`, `network_error`, `parse_error` oder `no_token`. `complete` sagt, ob alle 92, 96 oder 100 Viertelstunden des Tags vorliegen. Der Job committet Snapshots und Log und wird danach rot, wenn eine Anfrage fehlgeschlagen ist. GitHub schickt dann eine E-Mail.
- **Ohne Abhängigkeiten:** Die Abrufmodule `fetch_energy_charts.py` und `fetch_entsoe.py` brauchen nur die Standardbibliothek (Tests in `tests/test_fetch_*.py`). So kann kein neues Paket-Release den Job über die Monate brechen.
- **Historie:** Die Historie ab 01.01.2026 wird einmalig nach `<quelle>/backfill/` geladen, in Monatsblöcken. Dazu im Actions-Tab „Run workflow“ mit `history_from = 2026-01-01` starten oder lokal `make fetch-energy-charts-history`. Ein Testabruf für Januar 2026 lieferte alle neun Reihen vollständig.

### Prüfung der Verfügbarkeit: vorab festgelegtes Kriterium

Das Kriterium steht hier, bevor die erste Messung vorliegt, damit es nicht nachträglich an die Daten angepasst wird. Es gilt pro Quelle und Reihe:

> Eine Reihe gilt als um D−1 11:00 verfügbar, wenn sie an **mindestens 7 Liefertagen** geprüft wurde und an **jedem** geprüften Tag ein Lauf mit protokollierter Abrufzeit **vor 11:00** den benötigten Tag **vollständig** enthielt: D für Prognosen, D−2 für die tatsächliche Last, D−1 für Preise. Geprüft ist ein Tag, an dem mindestens eine Anfrage vor 11:00 eine Antwort der Quelle erhielt (`ok` oder `no_data`). Schon ein geprüfter Tag ohne vollständige Daten verfehlt das Kriterium, denn „meistens verfügbar“ reicht für eine Prognose, die jeden Tag um 11:00 abgegeben wird, nicht.

Tage ohne Antwort vor 11:00 (Lauf verspätet oder ausgefallen, Netzwerkfehler) sagen nichts über die Quelle. Sie werden eigens ausgewiesen (`checked = False`) und zählen nicht zu den 7 Tagen. Im Live-Zeitraum haben solche Liefertage keine Werte. `make entsoe-availability` wertet die Logs beider Quellen aus. Es schreibt pro Quelle, Reihe, Zone und Liefertag eine Zeile nach `data/entsoe/availability.csv` und gibt pro Reihe aus, ob das Kriterium erfüllt ist (`meets_criterion`).

- **Erfüllt die Day-Ahead-Lastprognose das Kriterium**, wird sie verwendet: im Live-Zeitraum ab Abrufzeit, in der Historie als übertragene, dokumentierte Annahme.
- **Erfüllt sie es nicht**, gilt der Rückfall: die tatsächliche Last bis D−2 oder, über die ENTSO-E-API, die Wochenprognose für D, sofern diese das Kriterium erfüllt.

### Einrichtung

1. Den Workflow auf `main` mergen: Geplante Läufe starten nur vom Default-Branch. Für Energy-Charts braucht es sonst nichts.
2. Einmal „Run workflow“ ohne Eingabe für einen Testlauf starten, dann einmal mit `history_from = 2026-01-01` für die Historie.
3. Optional, für die ENTSO-E-API: Konto auf der Transparency Platform anlegen und eine E-Mail an transparency@entsoe.eu mit dem Betreff „Restful API access“ senden. Nach der Freischaltung lässt sich der Token in den Kontoeinstellungen erzeugen. Ihn im Repository unter *Settings → Secrets and variables → Actions* als `ENTSOE_API_TOKEN` hinterlegen; lokal kommt er nur in `.env`. Ab dann läuft der zweite Abruf von selbst mit.

### Auswahl zur Prognosezeit

`make data` baut aus den Snapshots beider Quellen `data/processed/entsoe.parquet`. Die Tabelle enthält jede gespeicherte Version, eine Zeile pro Viertelstunde, mit der Quelle in der Spalte `provider`. Stündliche Werte und die täglichen Minimum- und Maximumwerte der Wochenprognose gelten für jede ihrer Viertelstunden. Liefert eine Antwort dieselbe Reihe in zwei Auflösungen, gilt die feinere. Die ENTSO-E-Antwort A69 wird in `solar_day_ahead` und `wind_day_ahead` aufgeteilt, damit beide Quellen dieselben Reihen haben.

Was für den Liefertag D bekannt war, wählt `known_at_issue_entsoe(tabelle, liefertag)` in `src/energy_price/data/entsoe.py`, getrennt für jede Quelle:

| Zeitraum | Regel |
|---|---|
| immer | nie ein späterer Tag als erlaubt: Prognosen bis D, tatsächliche Last bis D−2, Preise bis D−1 (`LATEST_DAY`). Der Preis von D ist damit ausgeschlossen, auch wenn ein Snapshot ihn enthielte. |
| Live-Zeitraum der Quelle (ab ihrem ersten Live-Snapshot vor D−1, 11:00) | nur Live-Snapshots mit Abrufzeit bis D−1, 11:00, je Wert der neueste. Revisionen nach 11:00 bleiben unberücksichtigt. Fehlt ein solcher Snapshot, bleibt der Wert leer. Die Historie füllt die Lücke **nicht**, weil sie später geladen wurde. |
| Historie | nur Reihen, die `HISTORY_RULES[quelle]` erlaubt, je Wert der früheste Download. Bis zum Entscheid sind das nur die Day-Ahead-Preise: Die Auktion für D−1 schliesst an D−2, also vor jeder Prognose für D. Last- und Erzeugungsprognosen bleiben in der Historie leer. |

**Bekanntes Restrisiko, wie bei Swissgrid:** Die Historie zeigt den heutigen Stand. Hat die Quelle Werte nachträglich korrigiert, kannte man um 11:00 eine andere Version. Wie gross das ist, lässt sich erst messen, wenn die Live-Tage später neu geladen und mit den Snapshots verglichen werden.

### Merkmale

`features.dataset.entsoe_features` bildet pro Liefertag aus der Auswahl die Spalten `ENTSOE_COLUMNS` (MW, EUR/MWh). Es nutzt eine Quelle, `ENTSOE_PROVIDER = "energy_charts"`, damit nie zwei Quellen in einer Spalte gemischt werden. Belegt die ENTSO-E-API ihre Verfügbarkeit, genügt es, diese Konstante umzustellen. `features.design` fasst die Spalten in Blöcke:

| Block | Spalten | Set |
|---|---|---|
| `day_ahead_prices` | CH-Preis von D−1 zur gleichen Uhrzeit; CH-Tagesmittel von D−1; Abstand des CH-Tagesmittels zu DE-LU, FR, IT-Nord und AT; alle pro 100 EUR/MWh | B5 = B4 + `day_ahead_prices`; `B2_DA` = B2 + `day_ahead_prices` (#64) |
| `load_forecast` | Day-Ahead-Lastprognose für D in GW; ihre Änderung über die Stunde × Position, als Gegenstück zur Strahlung für den Verbrauchsanteil von H8; Mittel der tatsächlichen Last von D−2 | B6 = B5 + `load_forecast` |
| `residual_load` | Last − Solar − Wind und ihre Änderung über die Stunde × Position | noch in keinem Set: Am 24.11. um 13:56 und um 16:48 fehlte die Solar- und Windprognose für den Folgetag noch, sie könnte das Kriterium verfehlen |

- **Tagesmittel** gibt es nur für vollständige Tage, nie ein Mittel über einen Teil des Tages.
- **Zeitumstellung:** Eine Uhrzeit, die D−1 nicht hat (02:xx nach dem kurzen Tag), erhält das Tagesmittel von D−1. Bei der doppelten Stunde des langen Tags gilt das Mittel beider Durchgänge, wie bei `direction_at_clock`.
- **Reihenfolge der Sets:** B5 nimmt zuerst die Preise auf, weil sie sicher bekannt sind. Die Auktion für D−1 schliesst an D−2, und die Historie darf die Preise verwenden. Mit dem Backfill ab 01.01.2026 hat B5 deshalb dieselben Tage wie B4. Die Last kommt erst in B6, weil ihre Verfügbarkeit um 11:00 noch offen ist.
- **Bis zum Entscheid** fehlen in der Historie die Lastspalten. B6 hat deshalb vor dem Live-Zeitraum keine vollständigen Tage. Die Modelle bleiben deshalb ohne Last. Die Day-Ahead-Preise nutzt [`gbm_day_ahead`](../src/energy_price/models/gbm_day_ahead/README.md) mit `B2_DA` (#64). Ein Vergleich von B5 und B6 mit B4 gehört in ein eigenes Experiment-Issue, das den Holdout September/Oktober nicht berührt.
- **Tests:** `tests/test_entsoe.py` und `tests/test_features_entsoe.py` halten die Grenze fest. Dazu gehören die Abrufzeit 11:00:00 gegenüber 11:00:01, ein Störtest mit den Preisen von D, die Lücke im Live-Zeitraum, getrennte Live-Zeiträume der beiden Quellen und beide Umstellungstage.

---

## 8. Ablauf und Dateien

```mermaid
flowchart LR
    SG[Swissgrid] -->|make fetch-cab| CAB[(snapshots/*.csv)]
    OM[Open-Meteo ECMWF] -->|make fetch-weather| WX[(ecmwf_ifs/*.json)]
    BFECSV[BFE Original-CSV] -->|make fetch-reservoirs| RES[(reservoirs/snapshots/*.json)]
    EC[Energy-Charts API] -->|GitHub Actions, täglich| ENT[(entsoe/energy_charts/snapshots/*.json)]
    ENTSOE[ENTSO-E API, mit Token] -.->|GitHub Actions, täglich| ENTX[(entsoe/entsoe_api/snapshots/*.xml)]
    ENT --> DATA
    ENTX --> DATA
    BFE[BFE-Register] -->|make sites| SITES[(weather_sites.csv)]
    SITES --> OM
    PY[python-holidays] -->|make holidays| HOL[(holidays_ch.csv)]
    AEP[(ausgleichpreis/*.xml)] --> DATA
    CAB --> DATA[make data]
    WX --> DATA
    RES --> DATA
    DATA --> PQ[(data/processed/*.parquet)]
    PQ -->|make figures| FIG[docs/figures]
```

| Pfad | Inhalt | im Git |
|---|---|---|
| `data/ausgleichpreis/` | Swissgrid-Preise, monatlich | ja |
| `data/control_area_balance/snapshots/` | Regelzonenbilanz, jede Version mit `manifest.csv` | ja, die Versionen lassen sich später nicht mehr herunterladen |
| `data/weather/ecmwf_ifs/` | Wetterprognosen, ein JSON pro Lauf | ja, falls das Archiv verschwindet |
| `data/reservoirs/snapshots/` | Stausee-Wochenberichte, alle beobachteten Versionen mit Metadaten | ja, für Revisionen und beobachtete Verfügbarkeit |
| `data/entsoe/<quelle>/snapshots/` | Live-Abruf von Last, Erzeugung und Day-Ahead-Preisen, `<quelle>` ist `energy_charts` oder `entsoe_api`: jede geänderte Rohantwort, `manifest.csv`, `fetch_log.csv` | ja, committet vom geplanten Job; die Abrufzeit ist der Verfügbarkeitsbeleg |
| `data/entsoe/<quelle>/backfill/` | Historie ab 01.01.2026, einmalig geladen | ja |
| `data/meta/` | Standorte, PV pro Kanton, Standort-Kurve, Feiertage | ja |
| `data/external/` | BFE-Register (18 MB) | nein, `make sites` lädt es neu |
| `data/processed/` | aufbereitete Tabellen | nein, `make data` baut sie neu |

| Befehl | Wirkung |
|---|---|
| `make fetch` | holt neue Swissgrid-, Wetter- und Stauseedaten (Netzwerk) |
| `make fetch-reservoirs` | holt die Schweizer Stauseedaten des aktuellen Kalenderjahres (Europe/Zurich); andere Jahre mit `RESERVOIR_YEARS="2025 2026"` |
| `make fetch-energy-charts` | ein Abruf von Last, Erzeugung und Preisen bei Energy-Charts, ohne Schlüssel; nur zum Testen, die Live-Reihe schreibt der geplante Job |
| `make fetch-energy-charts-history` | lädt die Energy-Charts-Historie ab `ENTSOE_FROM` (Standard 01.01.2026) |
| `make fetch-entsoe-api`, `make fetch-entsoe-api-history` | dasselbe direkt bei ENTSO-E, braucht `ENTSOE_API_TOKEN` |
| `make entsoe-availability` | wertet die Abruf-Logs beider Quellen gegen das Kriterium aus Abschnitt 7 aus |
| `make sites` | berechnet die Standorte neu aus dem BFE-Register |
| `make holidays` | schreibt die Feiertage neu |
| `make data` | baut alle Tabellen in `data/processed/` |
| `make figures` | erzeugt die Grafiken dieses Dokuments |

## 9. Offene Punkte

1. **Laptop-Task dokumentieren:** Die Ausführung wurde getestet, die Logdaten gingen wegen eines Scriptfehlers verloren. Die Projektentscheidung ist, die Daten aufgrund der verfügbaren Indizien weiter zu verwenden; die erhaltene Evidenz bleibt entsprechend begrenzt.
2. **Korrekturen von Swissgrid messen,** sobald passende frühere Snapshots verfügbar sind. Mit dem aktuellen Checkout lässt sich die Differenz provisorischer und finaler Werte nicht vollständig auswerten.
3. **Knappheitsschwellen klären:** Gelten die Werte von der Swissgrid-Webseite (−1200 / +1000 MW) für 2026? Frage an den Owner oder an Swissgrid.
4. **Last, Erzeugung, Day-Ahead-Preise (#37):** Verfügbarkeitsprüfung nach dem Kriterium in [Abschnitt 7](#7-last-erzeugung-und-day-ahead-preise-energy-charts-und-entso-e) auswerten und den Entscheid hier festhalten. Den Abruf bis mindestens Februar 2027 überwachen und Revisionen messen. Dazu die Live-Tage später neu laden und mit den Snapshots vergleichen.
5. **Historische Stausee-Verfügbarkeit belegen:** archivierte BFE-/Energy-Charts-Versionen und Publikationszeitpunkte suchen, bevor die neuen Werte im Backtest ab Januar als Merkmale verwendet werden.
