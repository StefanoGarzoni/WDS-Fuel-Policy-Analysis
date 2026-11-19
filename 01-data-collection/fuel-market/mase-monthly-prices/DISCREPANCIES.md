# Discrepancy Register — MASE Monthly Fuel Prices

**Source:** [MASE monthly fuel prices](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) · [open data and source methodology](https://sisen.mase.gov.it/dgsaie/open-data)  
**Raw file:** [Historical JSON](raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json)  
**Source units:** Published figures multiplied by 1,000; final national petrol/diesel analysis expressed in EUR/litre.  
**Audit:** Source-wide check of `PREZZO - IVA - ACCISA - NETTO`, tolerance 0.05 in original reported units. Four violations detected in 3,234 source records.

## Confirmed or suspected discrepancies

| ID | Record | Field | Raw value | Expected / verified value | Delta of raw price balance | Status |
| --- | --- | --- | ---: | ---: | ---: | --- |
| MASE-2002-01-PETROL-NETTO | 2002-01, petrol (product 1) | `NETTO` | 285.30 | **285.16** | −0.14 | **RESOLVED: externally verified; derived-data override** |
| MASE-2013-04-FLUIDO-IVA | 2013-04, fuel oil fluid BTZ (product 6) | `IVA` | 323.84 | 87.74 (arithmetic only) | −236.10 | **OPEN: independent numeric source needed** |
| MASE-2013-05-FLUIDO-IVA | 2013-05, fuel oil fluid BTZ (product 6) | `IVA` | 211.80 | 86.17 (arithmetic only) | −125.63 | **OPEN: independent numeric source needed** |
| MASE-2013-Y-FLUIDO-IVA | 2013 annual summary (period 13), fluid BTZ (product 6) | `IVA` | 111.70 | 89.38 (arithmetic only) | −22.32 | **OPEN: independent numeric source needed** |

Differences are `PREZZO - (NETTO + IVA + ACCISA)`. Computed candidates are **not independently verified values** and MUST NOT be automatically substituted into official data.

### Resolution 1 — Petrol, January 2002

- **Original source key:** `ANNO=2002, CODICE_MESE=1, CODICE_PRODOTTO=1`.
- **Original observed:** `PREZZO=992.39, IVA=165.40, ACCISA=541.83, NETTO=285.30`.
- **Independent historical corroboration:** [Italian Parliament, Camera dei Deputati / Senato della Repubblica, Appendix B1.14, January 2002 gasoline](https://documenti.camera.it/_dati/leg14/lavori/documentiparlamentari/indiceetesti/011/003v3/INTERO.pdf), reporting industrial component **285.16** and final pump price **992.39** in the source's historical price units.
- **Arithmetic validation:** `285.16 + 165.40 + 541.83 = 992.39` exactly.
- **Action:** verified correction in [corrections.json](corrections.json); the pipeline applies **NETTO 285.30 → 285.16 only to derived exports** with a strict match on year, month, product and original value. The raw JSON is NEVER overwritten.
- **SQL mirror:** [optional guarded SQL fix](apply_verified_corrections_sqlserver.sql) for older databases containing the uncorrected source-unit figure. It is NOT run by the pipeline.
- **Scope:** Outside the 2019–2025 main study; relevant to the full historical dataset.

### Open investigations — Fluid BTZ, 2013

- April: `965.16 - 710.58 - 166.84 = 87.74`.
- May: `947.79 - 694.78 - 166.84 = 86.17`. A 10% VAT calculation rounded from the base may yield 86.16, reinforcing why an independent actual value is needed.
- Annual summary: `983.16 - 726.94 - 166.84 = 89.38`. The [MASE annual public page](https://sisen.mase.gov.it/dgsaie/prezzi-annuali-carburanti?pid=6) has also been indexed with the inconsistent IVA figure, so merely re-downloading the same source does not independently resolve it.
- **Next verification source:** retrieve historical MASE weekly observations or independent ministerial price bulletins and verify the period/IVA rate and aggregation methodology. Secondary trade listings can support, not replace, independent official evidence.
- **Action:** retain raw records; flag as unresolved in validation reports. These product-6 observations are not exported into the petrol/diesel analytical CSV.

## Discrepancy policy

1. Detect and document all discrepancies in this file, including later source revisions and quality issues.
2. Gather an independent dated primary source, confirm product, period, units and exact field, then mark **RESOLVED / VERIFIED** with full URL and reasoning.
3. Add an exact-match item to `corrections.json` only after verification. No silent imputation or arithmetic-only changes.
4. Apply corrections in processed analytical output only; leave `raw/` immutable.
5. Update the report and tests and ensure corrected values can be reproduced from source + manifest.
