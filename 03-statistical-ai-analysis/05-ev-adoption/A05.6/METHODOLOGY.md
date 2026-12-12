# A05.6 - Method

- **Question:** how does EV adoption differ across Italian territories, and does it relate to charging infrastructure and income?
- **Planned method:** regional comparison at the common granularity; ACI, Motus-E and income where available; rates with a declared denominator. No imputation to force coverage; stock is not new registrations.
- **What was actually done:** a coverage audit of the delivered DB (`scripts/run_a056_coverage.py`, `outputs/coverage.csv`). The planned analysis was not run because the required variables are missing.
- **Missing inputs:** (1) ACI passenger-car stock by fuel exists at region level only for hybrid ("IBRIDE", 2018-2025, 20 regions) and total; electric ("ELETTRICITA") is national only (2019-2025). (2) Ember/IEA registrations are country level (Italy as one area). (3) No regional income or GDP table. (4) Eurostat regional charging points (NUTS, 134 Italian geographies) cover 2023-2025 only. Motus-E in the DB holds charging observations, not regional vehicles.
- **Not done on purpose:** substituting regional hybrid stock for BEV, or the residual category "con altre alimentazioni", which are different quantities and would not answer the question.
- **Phase 2:** ST011, ST044, ST048. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **To unblock:** add regional BEV stock (e.g. ACI by region and fuel, electric) and regional income to the DB through the data-collection phase, or accept a reduced hybrid-based description (a different question).
