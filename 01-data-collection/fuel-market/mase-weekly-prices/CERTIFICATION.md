# MASE Weekly Fuel Prices — S09 Certification

**Status:** S09 · Analysis Ready for **observed historical Italian weekly petrol/diesel prices**  
**Certified:** 2026-11-21 · **Source snapshot:** 2026-11-21  
**Reference execution:** [SQL Server 2022 integration run #44904904171](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171) (**successful**).  
**Verified code commit:** `7ffe4e116b6a3dc87173791613b896fbe400a4a0`.

## Scope

| Attribute | Verified |
| --- | --- |
| Source | [MASE weekly official export](https://sisen.mase.gov.it/dgsaie/api/v1/weekly-prices/report/export?format=JSON&lang=it) |
| Original reports | **1,104**, 2005-01-03 through 2026-11-16 |
| Source SHA-256 | `b10ad6d1bdeb9ad885f857cb4af82f142bb6b72b420f4605fcc63e6a4b9b41fa` |
| Unique reference weeks | **1,103**, after one exact source duplicate report |
| Normalized facts | **2,206** (one petrol and one diesel self-service price per reported reference week) |
| Study window | **726 rows / 363 reported weeks** of 365 expected weeks (2019–2025) |
| Missing source weeks | **2019-12-16**, **2019-12-23**, never imputed |
| SQL location | `wds.fuel_prices` with `source_id=FUEL_MARKET__MASE_WEEKLY_PRICES`; exact snapshot FK |
| SQL metadata | `source_report_date` retains original reporting date; `wds.v_fuel_prices_weekly` |
| Price fields | Gross `retail_price_eur_l` only; net, VAT and excise are NULL |
| Database coexistence | Monthly MASE **740** + weekly MASE **2,206** = **2,946** rows in one source-aware table |

## Proof by lifecycle stage

| Step | Evidence |
| --- | --- |
| S01–S03 | Research variables, official source URL and [archived immutable JSON](raw/mase_weekly_prices_2026-11-21.json) |
| S04 | Shared [SQL ER inventory](../../database/ER.md), weekly source/report date mapping and normalized keys |
| S05 | [Discrepancy register](DISCREPANCIES.md), [source QA report](processed/validation_report.json), [monthly reconciliation](processed/monthly_reconciliation.json) |
| S06 | [2,206-row normalized CSV](processed/fuel_prices_weekly_all.csv), [726-row study CSV](processed/fuel_prices_weekly_2019_2025.csv), replayable `prepare_weekly.py` |
| S07 | SQL Server 2022 isolated instance, `wds` DDL + week metadata migration applied, **2,206 exact-price inserts** |
| S08 | Every row checked against CSV; 740 monthly facts preserved in same table; 2,206-row weekly view verified, missing weeks not inserted, second import **0 inserts**, corrupted-value detection and transaction rollback passed |
| S09 | **19 unit tests**, cross-source reconciliation and source-to-CSV reproduction passed; [successful end-to-end CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171) |

## Scientific/operational limits

- **Data completeness:** 32 source historical gaps exist; 2019–2025 has two explicitly missing weeks. Certified observations are authentic records, **not** a contiguous weekly time-series panel.
- **Period convention:** `DATA_RILEVAZIONE` normally labels the Monday *after* the price reference week. The 2006-05-02 exact duplicate and the 2023-01-01 week-end label are documented, with raw records preserved.
- **Monthly reconciliation:** 162/166 comparable fuel-month pairs agree within 0.00003 EUR/L. Four comparisons (Jan 2023, Dec 2025, both fuels) remain methodological exceptions. December 2019 cannot be reconciled exactly due two absent weeks. Do not silently force equality or use these as training labels without reviewing the limitation.
- **Forecast release timing:** A reporting date is **not** an independently recorded publication timestamp. Historic as-of availability must be established before strict forecasting backtests.
- **SQL environment:** CI verifies SQL Server 2022 in a disposable container. **No persistent production/shared SQL Server installation is claimed**. Run the documented importer against a designated project DB when required.
- **Versioning:** A newly downloaded MASE response may revise historical prices; its SHA must be recertified and any conflicting SQL row explicitly reviewed. The loader will not silently overwrite.

**Reproduction (repository root):**
```bash
python 01-data-collection/fuel-market/mase-weekly-prices/prepare_weekly.py
python 01-data-collection/fuel-market/mase-weekly-prices/reconcile_monthly.py --verify-known-pattern
python -m unittest discover -s 01-data-collection/fuel-market/mase-weekly-prices -p "test_*.py" -v
python 01-data-collection/fuel-market/mase-weekly-prices/load_weekly_sqlserver.py
# With pyodbc, ODBC Driver 18 and authorized WDS_DB_* connection variables:
python 01-data-collection/fuel-market/mase-weekly-prices/load_weekly_sqlserver.py --apply
python 01-data-collection/fuel-market/mase-weekly-prices/load_weekly_sqlserver.py --check
```

## Project-wide historical boundary check — 1970 policy (2026-11-22)

The **entire available certified original petrol/diesel weekly series** in this snapshot is retained, with original reporting dates **2005-01-03 to 2026-11-16** (2,206 normalized price rows from 1,103 distinct reference weeks). The source does not supply 1970–2004 ECB-like or MASE weekly reports in this captured export; no pre-2005 values are created. Missing real historical weekly source dates stay missing. The 1970 lower requirement is **subject to the availability of each source**; the rolling upper boundary is the last genuinely published source week at acquisition. The original certification remains valid for its proven petrol/diesel scope; future source versions need re-certification.

