# A05.2 — Method

- **Question:** Prezzo e EV.
- **Data:** Ember, MASE/Oil Bulletin.
- **Method:** Panel paese/mese; prezzi carburanti, lag 0–3 mesi, quote BEV/PHEV; effetti paese/tempo compatibili con variazione disponibile.
- **QA / limits:** Campione comune, stagionalità, shock e collinearità; quattro paesi non bastano per inferenza cluster standard affidabile.
- **Phase 2:** ST026. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** ev_price_panel.parquet; coefficients.csv; sensitivity.csv. Figures: Serie allineate, lag e coefficienti.

Record deviations in local RESULTS or run manifest; update method before accepting results.
