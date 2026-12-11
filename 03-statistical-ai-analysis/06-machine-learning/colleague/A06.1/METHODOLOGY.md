# A06.1 — Method

- **Question:** Benchmark domanda/EV.
- **Data:** A04/A05.
- **Method:** Benchmark domanda e EV: baseline naive/lineare, ridge e alberi; split per date condivise, tuning solo su training/validation, test finale.
- **QA / limits:** Nessun leakage; feature disponibili al cutoff se previsione; confronto a parità di target/sample; campioni piccoli.
- **Phase 2:** ST040 (protocollo). [Synthesis](../../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** metrics.csv; predictions.csv; split_manifest.json. Figures: Actual-vs-estimated, errori e confronto modelli.

Record deviations in local RESULTS or run manifest; update method before accepting results.
