# MASE Monthly Fuel Prices — S09 Certification

**Status: S09 · Analysis Ready (historical national petrol/diesel price data)**  
**Date:** 2026-11-21  
**Verified Git commit:** `197ff1d1eb549f663649fc3bd6f0b0377ca6f555`  
**Execution evidence:** [GitHub Actions SQL Server integration run #44903306759](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759) — **success**.

## Certified scope

| Attribute | Verified result |
| --- | --- |
| Dataset | Italy national self-service petrol (MASE code 1) and automotive diesel (code 2), **monthly** |
| Raw source | [Original JSON](raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json) (3,234 source rows, other petroleum products and aggregates included) |
| Snapshot SHA-256 | `272950f39020a0a9894a7786c3300d7eaaf4316b77bfbc75a20b4e42c370ddc0` (canonical Git raw bytes, LF; no platform-specific newline normalization) |
| Canonical source ID | `MASE_MONTHLY_FUEL_PRICES` |
| Normalized observations | **740** monthly petrol/diesel rows (1996 through October 2026) |
| Core study window | **168** rows, January 2019–December 2025, 12 months × 7 years × 2 products |
| SQL contract | `wds.data_sources`, `wds.source_snapshots`, `wds.fuel_prices` and `wds.v_fuel_prices_monthly` |
| Monetary units | EUR/litre, exact five-decimal values; MASE source values divided by 1,000 |

## Evidence by stage

| Stage | Evidence |
| --- | --- |
| S01–S03 | Defined Italian petrol/diesel price target, [official provider](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) and immutable original snapshot |
| S04 | SQL entity, keys, units and [documented mapping](../../database/ER.md#mase-monthly-defined-mapping) |
| S05 | [QA report](processed/validation_report.json), [discrepancy ledger](DISCREPANCIES.md) and externally evidenced [corrections manifest](corrections.json) |
| S06 | [Normalized CSV](processed/fuel_prices_monthly_all.csv) and [2019–2025 subset](processed/fuel_prices_monthly_2019_2025.csv), reproducible exactly from the raw source |
| S07 | SQL Server 2022 test instance created; canonical DDL executed and **740 rows inserted** with source + snapshot foreign keys |
| S08 | Database contents compared **row-by-row** with CSV; SQL source/snapshot joins and monthly view checked; reimport inserted **0** new rows; a second synthetic source with the same month/fuel remained distinct; conflicting-value test detected and rolled back |
| S09 | **17 Python unit/regression tests passed**, raw-to-processed reproducibility check passed, [end-to-end CI run](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759) succeeded; evidence recorded here |

## Certification limits

- **Environment:** GitHub Actions Ubuntu 24.04 + SQL Server 2022 ephemeral container. Successful runtime tests establish a reproducible SQL integration; **they do not deploy a persistent/shared SQL database**. The same import script must be executed against the chosen project instance when persistent access is required.
- **Scope:** Certified for historical descriptive/statistical analyses of the national monthly petrol/diesel prices. Cross-dataset time joins are structurally tested, but actual joins to other providers require their own approved datasets.
- **Forecasting:** Source publication/release timestamps are not established by this raw JSON. Do not use these values as known-at-forecast-origin features until an as-of release calendar has been verified.
- **Discrepancies:** One independently verified January 2002 petrol correction is applied to the **derived** output. Three unresolved 2013 fuel-oil BTZ discrepancies remain outside the exported petrol/diesel dataset and do not invalidate the certified scope.
- **Source versions:** Changing the raw snapshot, correction rules or canonical schema requires repeat QA and SQL verification; a new successful run must be referenced for each certified version.

**Reproduce:** run `prepare_dataset.py`, `python -m unittest discover -s 01-data-collection/fuel-market/mase-monthly-prices -p "test_*.py" -v`, then `load_canonical_sqlserver.py --apply` and `--check` on an authorized SQL Server database using `WDS_DB_*` environment variables.

## Project-wide historical boundary check — 1970 policy (2026-11-22)

The **entire available certified original petrol/diesel monthly series** is retained from **January 1996 to October 2026** (740 monthly rows). The project's requested minimum date is **1970-01-01**, but this snapshot's actual official monthly coverage starts in 1996. No 1970–1995 observations are invented or inferred. October 2026 is the latest observed month in this archived version, not a promise of November 2026 publication. The original certification remains valid for its documented product/geography/grain; a future updated official vintage requires new snapshot version and re-certification. **2019–2025 is solely an analysis subset**.

