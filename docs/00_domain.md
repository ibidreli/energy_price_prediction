# Domänenkenntnisse

## 1. Ausgangslage

Stromproduktion und Verbrauch müssen in jedem Moment zusammenpassen. Die Marktteilnehmer erstellen deshalb Prognosen und handeln die Energie im Voraus. In der Lieferzeit weichen Einspeisung und Entnahme trotzdem vom Plan ab. Typische Gründe sind:

- Wolken über der Photovoltaik
- unerwarteter Verbrauch
- ein Kraftwerksausfall

Swissgrid hält die Netzfrequenz stabil und aktiviert dazu bei Bedarf flexible Anlagen. Die Abweichungen der Bilanzgruppen werden danach mit dem Ausgleichsenergiepreis abgerechnet. Seit 2026 gilt dabei:

- Eine Bilanzgruppe erhält Geld, wenn ihre Abweichung das Netz stabilisiert
- Sie zahlt, wenn ihre Abweichung das Netz destabilisiert
- Die konkrete Rechnung hängt von Mengenrichtung, Systemzustand und Preisvorzeichen ab

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Regelzone | Gebiet, in dem Swissgrid Produktion und Verbrauch im Gleichgewicht hält, hier die Schweiz |
| Bilanzgruppe (BG) | Rechnerische Zusammenfassung von Produzenten, Verbrauchern und Handel |
| Bilanzgruppenverantwortlicher (BGV) | Verantwortet Prognose, Fahrplan und Abrechnung einer Bilanzgruppe |
| Fahrplan | Gemeldete geplante Energie pro Viertelstunde |
| Abweichung | Differenz zwischen tatsächlicher und geplanter Energie einer Bilanzgruppe |
| Systembilanz | Summe aller Abweichungen in der Regelzone |
| short und long | Der Regelzone fehlt Strom (short) oder sie hat Überschuss (long) |
| Regelleistung | Bereitgehaltene Reserve, bezahlt wird die Bereitschaft |
| Regelenergie | Tatsächlich abgerufene Reserve. Positive erhöht die Einspeisung, negative senkt sie |
| aFRR und mFRR | Sekundär- und Tertiärregelenergie, automatisch beziehungsweise manuell abgerufen |
| Ausgleichsenergie | Energie, die einer Bilanzgruppe wegen ihrer Abweichung verrechnet wird |
| Ausgleichsenergiepreis | Preis pro Viertelstunde für diese Energie, unsere Zielgrösse |
| Day-Ahead und Intraday | Handel für den Folgetag mit Auktion bis 11:00 und kurzfristiger Handel bis kurz vor der Lieferung |
| Einpreissystem | Seit 2026 gilt pro Viertelstunde ein Preis für alle Bilanzgruppen |
| D, D−1 und D−2 | Liefertag, Vortag mit der Prognose um 11:00 und der Tag davor mit den letzten bekannten Swissgrid-Daten |
| Konfidenzmass | Band von P10 bis P90, in dem der Preis mit 80 % Wahrscheinlichkeit liegt |

## 3. Akteure

| Akteur | Rolle | Interesse |
|---|---|---|
| Swissgrid | Betreibt das Übertragungsnetz, hält die Regelzone im Gleichgewicht, ruft Regelenergie ab, berechnet und veröffentlicht den Ausgleichsenergiepreis | sicherer Betrieb zu tragbaren Kosten |
| Bilanzgruppen und BGV | Prognostizieren Produktion und Verbrauch, melden Fahrpläne, handeln und tragen das Risiko ihrer Abweichung | kleine oder systemdienliche Abweichungen, verlässliche Preisprognose |
| Produzenten | Liefern Energie, bei PV und Wind abhängig vom Wetter | planbare Erlöse, gute Prognosen |
| Anbieter von Regelenergie | Halten flexible Leistung bereit und liefern sie auf Abruf (Kraftwerke, Pumpspeicher, Batterien) | Erträge aus Vorhaltung und Abruf |
| Verteilnetzbetreiber und Lieferanten | Beliefern Kunden, messen die Mengen und ordnen sie den Bilanzgruppen zu | Versorgung, Datenqualität, kalkulierbare Kosten |
| ElCom und BFE | Aufsicht über den Markt und Energiepolitik des Bundes | Versorgungssicherheit, Transparenz, wirksame Anreize |

## 4. Prozess und Preis

```mermaid
flowchart TD
    A["Planung<br/>Bilanzgruppen melden Fahrpläne und handeln am Day-Ahead-Markt"] --> B["Lieferung<br/>Einspeisung und Entnahme weichen vom Fahrplan ab"]
    B --> C{"Systembilanz<br/>der Regelzone"}
    C -->|"short, es fehlt Strom"| D["Swissgrid ruft<br/>positive Regelenergie ab"]
    C -->|"long, zu viel Strom"| E["Swissgrid ruft<br/>negative Regelenergie ab"]
    D --> F["Preis A<br/>hoch"]
    E --> G["Preis B<br/>tief, teils negativ"]
    F --> H["Abrechnung<br/>der Abweichung jeder Bilanzgruppe"]
    G --> H
```

| Schritt | Was passiert | Wer |
|---|---|---|
| 1. Planung | Die Bilanzgruppen prognostizieren Produktion und Verbrauch, melden Fahrpläne und handeln am Day-Ahead- und Intraday-Markt | BGV |
| 2. Lieferung | Tatsächliche Einspeisung und Entnahme weichen vom Fahrplan ab. Die Summe aller Abweichungen ergibt die Systembilanz | alle Bilanzgruppen |
| 3. Ausgleich | Swissgrid ruft positive oder negative Regelenergie ab und vergütet die Anbieter | Swissgrid, Anbieter von Regelenergie |
| 4. Preis | Aus den Abrufen entsteht der Ausgleichsenergiepreis der Viertelstunde. Swissgrid veröffentlicht die Preise monatlich | Swissgrid |
| 5. Abrechnung | Swissgrid rechnet die Abweichung mit den BGV ab, diese geben Kosten und Erträge intern weiter. Endkunden sehen den Preis nicht direkt | Swissgrid, BGV |

Seit 2026 gilt pro Viertelstunde ein Preis für alle Bilanzgruppen (Einpreissystem). Die Grafik zeigt, wie sich die Preise in unseren Daten auf die beiden Richtungen der Regelzone verteilen. Bei short liegt der Preis im Median bei 18.9 ct/kWh, bei long bei 5.6 ct/kWh.

![Preis je Richtung der Regelzone](figures/eval_price_by_direction.png)

| Angabe zur Grafik | Inhalt |
|---|---|
| Zeitraum | 01.01. bis 31.08.2026, 243 Liefertage mit 23'324 Viertelstunden (12'752 short, 10'572 long). September und Oktober fehlen, weil sie die Testperiode sind |
| Preis | Ausgleichsenergiepreise von Swissgrid, Monatsdateien in [`data/ausgleichpreis/2026/`](../data/ausgleichpreis/2026) |
| Richtung | Regelzonenbilanz von Swissgrid, Abruf vom 04.10.2026 in [`control-area-balance-2026_2026-10-04T13-47-09Z.csv`](../data/control_area_balance/snapshots/control-area-balance-2026_2026-10-04T13-47-09Z.csv). Short gilt, wenn die Systembilanz unter 0 liegt |
| Darstellung | Histogramm der Viertelstunden. Preise unter −40 und über 50 ct/kWh sind am Rand gesammelt, die gestrichelte Linie ist der Mittelwert aller Preise (11.6 ct/kWh) |
| Erstellt in | Notebook [`01_exploratory_data_analysis.ipynb`](../notebooks/01_exploratory_data_analysis.ipynb), Kapitel 1.4.3 |

- Ist der Preis negativ, kehrt sich die Zahlungsrichtung um
- Die Preise stehen in ct/kWh. Die Regel steht in den [Allgemeinen Bilanzgruppenvorschriften v3.2](https://www.swissgrid.ch/dam/jcr:ff03169a-44db-43b4-9cdf-7770700b4e89/01-Appendix-1-General-BG-Regulations-V3-2-de.pdf) von Swissgrid, Ziffer 7.1

## 5. Einflussgrössen

| Einflussgrösse | Wirkung | Am Vortag um 11:00 bekannt | Im Modell |
|---|---|---|---|
| Systembilanz (short oder long) | stärkster Treiber, bestimmt ob Preis A oder Preis B gilt | nein | nein |
| Regelenergiepreise | bilden den Preis direkt | nein | nein |
| Sonne und PV-Produktion | viel Sonne drückt den Preis bei long, bis zu negativen Preisen | ja, als Prognose | ja |
| Kalender (Uhrzeit, Wochentag, Feiertage) | Tagesprofil von Verbrauch und PV | ja | ja |
| Fahrplanwechsel zur vollen Stunde | die Systembilanz kippt innerhalb der Stunde | ja | ja, als Position in der Stunde |
| Day-Ahead-Preise und Last | allgemeine Marktlage und erwarteter Verbrauch | Preise von D−1 ja, Last nein | geprüft und verworfen |
| Preise und Systembilanz der Vortage | kaum Information über den Liefertag | ja, bis D−2 | geprüft und verworfen |
