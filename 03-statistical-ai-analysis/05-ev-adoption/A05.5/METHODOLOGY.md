# A05.5 — Method

- **Question:** Costi per 100 km.
- **Data:** Prezzi elettricità, MIMIT charging, MASE.
- **Method:** Costo energia EUR/100 km = consumo × prezzo; scenari benzina/diesel/BEV con ipotesi esplicite; ricarica domestica/pubblica e soglia di pareggio.
- **QA / limits:** Compatibilità prezzi/unità e tasse; distinguere perdite di ricarica e bande; prezzi offerta non equivalgono a spesa effettiva.
- **Phase 2:** ST026, ST047. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** assumptions.csv; costs_100km.csv; breakeven.csv. Figures: Costi per scenario, sensitivity e break-even.

Record deviations in local RESULTS or run manifest; update method before accepting results.
