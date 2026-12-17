# Explainability des finalen Modells

> Worauf sich das gelieferte Modell [`calibrated_gbm_quantile`](04_models.md#kalibrierte-bänder) stützt und ob das zur EDA passt (#65). `make explain` vom 13.12.2026 auf Commit `9142706` (sauberer Stand, Daten `d4727f315c1d`), 22 Minuten mit 12 Kernen. Ergebnisse in `reports/explain/` (nicht versioniert), `explain_run_info.json` mit Commit und Daten. Das finale Modell bleibt nach #64 unverändert, die Day-Ahead-Preise aus #37 brachten keinen Gewinn.

## Was erklärt wird

- **Modell:** `calibrated_gbm_quantile`. Je Validierungstag das `window_mean` der Basis [`gbm_quantile`](04_models.md#gradient-boosting) (Mittel aus `expanding`, `rolling_56d` und `rolling_90d`) plus die Korrektur von P10 und P90 dieses Tages. Identisch mit `CalibratedQuantileModel.predict`, Pinball ohne Mischen 3.190 wie in `compare`
- **Daten:** nur Validierungstage 01.04. bis 31.08.2026, 152 Tage, 14'592 Viertelstunden. Keine Zeile ab 01.09. wird gelesen, die Testperiode folgt erst mit #53
- **Nicht Teil:** SHAP, Testperiode, Änderungen am Modell

## Vorgehen

- **Permutation Importance je Quantil:** Die Rohspalten einer Gruppe werden gemeinsam gemischt, 5 Wiederholungen. Gemessen wird der Anstieg des Pinball-Loss von P10, P50 und P90 sowie ihres Mittels
- **Gemischt über alle Validierungstage:** Jede Zeile bleibt bei ihrem Tagesmodell, die gemischten Werte stammen aber aus allen 152 Tagen. Innerhalb eines Tages wären Wochenende und Feiertage konstant und hätten nie eine Wirkung (Entscheid Luca, 13.12.2026)
- **Gruppen nach den Merkmalsblöcken von B2:** Die Position in der Stunde ist von der Uhrzeit getrennt, damit H8 prüfbar ist
- **Partial Dependence der Strahlung:** nur Tagesviertelstunden (`radiation > 0`), Raster vom 5. bis 95. Perzentil, `radiation_change` bleibt unverändert, gemittelt über alle Tagesmodelle

## Ergebnisse

| Gruppe | Spalten | P10 | P50 | P90 | Mittel |
|---|---|---|---|---|---|
| Strahlung (ECMWF) | `radiation`, `radiation_change` | **+0.768** (+28.7 %) | **+0.358** (+7.3 %) | **+0.166** (+8.3 %) | **+0.431** (+13.5 %) |
| Position in der Stunde | `position` | +0.117 (+4.4 %) | +0.336 (+6.9 %) | +0.030 (+1.5 %) | +0.161 (+5.0 %) |
| Tagtyp | `weekend`, `holiday_pv_share` | +0.228 (+8.5 %) | +0.035 (+0.7 %) | +0.044 (+2.2 %) | +0.102 (+3.2 %) |
| Uhrzeit | `hour` | +0.036 (+1.4 %) | +0.142 (+2.9 %) | +0.041 (+2.0 %) | +0.073 (+2.3 %) |

Werte in ct/kWh, in Klammern relativ zum Pinball ohne Mischen (P10 2.680, P50 4.887, P90 2.004, Mittel 3.190). Streuung über die Wiederholungen höchstens 0.018, die Reihenfolge ist stabil.

![Permutation Importance je Quantil](figures/calibrated_bands/explain_importance.png)

![Partial Dependence der Strahlung](figures/calibrated_bands/explain_radiation_pdp.png)

- **Strahlung trägt am meisten, vor allem das untere Band.** In der Partial Dependence fällt P10 von +2 ct/kWh bei wenig Sonne auf rund −17 ct/kWh ab etwa 550 W/m². P50 bleibt bis etwa 500 W/m² bei 13 ct/kWh und sinkt dann auf 7, P90 sinkt ab etwa 600 W/m² von 25 auf 17. **Passt zu H3** ([`02_data_and_eda.md`](02_data_and_eda.md#54-sonne-und-preis)): Die Strahlung hängt deutlich mit dem Preis zusammen (Mittagsloch, negative Preise bei viel Sonne)
- **Position in der Stunde ist für P50 fast so wichtig wie die Strahlung** (+6.9 % gegen +7.3 %), für die Bänder kaum. **Passt zu H8:** Das Kippen der Bilanz innerhalb der Stunde verschiebt den mittleren Preis
- **Tagtyp wirkt fast nur auf P10** (+8.5 %). Vermutung: Am Wochenende und an Feiertagen ist die Last tiefer, negative Preise bei Sonne werden wahrscheinlicher
- **Uhrzeit allein trägt wenig.** Vermutung: Das Tagesprofil steckt zum grossen Teil schon in der Strahlung und in der Position
- **Day-Ahead-Preise sind nicht im Modell.** Ihren Beitrag zeigt der Vergleich in [`gbm_day_ahead`](04_models.md#gradient-boosting-mit-day-ahead-preisen) (#64): gleiche Hyperparameter und Tage, B2 plus Preise von D−1 ergibt +0.035 Pinball (95 %: −0.029 bis +0.101), also keinen Gewinn. Das Weglassen eines ganzen Blocks misst das direkter als das Mischen

## Vorbehalte

- Gemessen wird, worauf sich das Modell stützt, nicht was den Preis verursacht
- Korrelierte Gruppen teilen sich die Wirkung, die Werte addieren sich nicht
- `hour` und `position` stecken auch in `trend_*` und in `radiation_change × position`, ihre Gruppen enthalten diese Wechselwirkungen
- Beim Mischen der Strahlung bekommen auch Nachtviertelstunden Sonnenwerte, der Anstieg enthält also auch Zeilen ausserhalb der Daten

## Belege

- **Code:** `src/energy_price/evaluation/explain.py`, `src/energy_price/models/shared/window_mean.py`, `src/energy_price/models/shared/importance.py`
- **Tests:** `tests/test_explain.py` (keine Zeile ab 01.09., Tagesmodell gleich `CalibratedQuantileModel.predict`), `tests/test_window_mean_model.py` (Prognose exakt das Mittel der Fenstermodelle)
- **Ergebnisse:** `reports/explain/` (nicht versioniert): `explain_importance.csv`, `explain_importance_repeats.csv`, `explain_radiation_pdp.csv`, `explain_run_info.json`. Grafiken in `docs/figures/calibrated_bands/explain_*.png`

```bash
python -m energy_price.evaluation.explain --days 2026-04-01 2026-04-07 --out reports/explain_smoke   # Probelauf, überschreibt den finalen Lauf nicht
make explain JOBS=4   # alle Validierungstage, anderes Modell mit EXPLAIN=<Ordner>:<Variante>
```
