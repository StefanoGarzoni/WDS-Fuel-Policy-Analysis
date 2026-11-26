# Discrepancy Register — electricity-prices

**Audit status: pending original acquisition.** The following are source-scope checks, not confirmed raw-data defects.

| ID | Issue / risk | Evidence / decision | Status |
| --- | --- | --- | --- |
| ELEC-001 | Historic methodology and consumption codes | [Eurostat methodology](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm): method changes from 2007-S2. Keep old standard-consumer tariffs separate from new consumption bands. | Verify on raw data |
| ELEC-002 | Historical coverage / companion dataset overlap | [nrg_pc_204](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) browser reports pre-2007 periods. Check original `nrg_pc_204` and historical `nrg_pc_204_h` availability; do not silently double-count or discard genuine series. | Open |
| ELEC-003 | Missing cells, flags, currencies, tax treatments and units | Preserve exact original tokens and full dimensions; profile before defining physical schema. No correction without evidence. | Open |

Apply the [Phase 01 verification and correction policy](../../README.md). Raw files remain immutable.
