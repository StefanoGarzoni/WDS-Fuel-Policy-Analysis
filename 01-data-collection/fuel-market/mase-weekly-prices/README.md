# MASE Weekly Fuel Prices

[Project](../../../README.md) → [Phase 01](../../README.md) → [Fuel Market](../README.md) → **MASE weekly**

**Lifecycle:** **S09 — Analysis Ready** for observed historical weekly prices. [Read scope and verified SQL certification](CERTIFICATION.md); the original series has documented missing weeks.

## Source and contents

- [Official MASE weekly price report](https://sisen.mase.gov.it/dgsaie/prezzi-settimanali-carburanti) · [Open data, IODL 2.0](https://sisen.mase.gov.it/dgsaie/open-data)
- [Exact official JSON export](https://sisen.mase.gov.it/dgsaie/api/v1/weekly-prices/report/export?format=JSON&lang=it)
- **Raw:** 1,104 reports, 2005-01-03 to 2026-11-16; original values in **EUR/1,000 litres** (petrol/diesel), plus six other petroleum products.
- **Normalized:** 1,103 distinct reference weeks × 2 fuels = **2,206** petrol/diesel rows. The fixed 2019–2025 study extract has **726** rows representing 363/365 expected Monday weeks.
- **Granularity:** national Italian **self-service** petrol/diesel price per Mon–Sun reference week; source `DATA_RILEVAZIONE` normally labels the following Monday. **The reported gross-price export does not include NET/IVA/EXCISE.** Those fields remain NULL in SQL; do not fabricate them.

## Files

| File | Meaning |
| --- | --- |
| [`raw/mase_weekly_prices_2026-11-21.json`](raw/mase_weekly_prices_2026-11-21.json) | Exact immutable JSON snapshot from the official endpoint |
| [`processed/fuel_prices_weekly_all.csv`](processed/fuel_prices_weekly_all.csv) | Two gross-price records per unique reference week; time-aligned and source-labelled |
| [`processed/fuel_prices_weekly_2019_2025.csv`](processed/fuel_prices_weekly_2019_2025.csv) | Analytic window, excluding source-unreported weeks |
| [`processed/validation_report.json`](processed/validation_report.json) | Snapshot SHA, original field names, periods, duplicate and missing-week audit |
| [`processed/monthly_reconciliation.json`](processed/monthly_reconciliation.json) | Calendar-day-weighted comparison to MASE monthly, with explicit exceptions |
| [`CERTIFICATION.md`](CERTIFICATION.md) | Verified S09 scope, SQL CI and interpretation limits |
| [`prepare_weekly.py`](prepare_weekly.py) | Official acquisition, strict parser, normalization and QA |
| [`test_prepare_weekly.py`](test_prepare_weekly.py) | Deterministic date, exception, duplicates, prices and coverage tests |
| [`reconcile_monthly.py`](reconcile_monthly.py) | Monthly reconciliation and missing-period checks |
| [`load_weekly_sqlserver.py`](load_weekly_sqlserver.py) | Source-aware, idempotent transactional import into `wds.fuel_prices` |
| [`test_load_weekly_sqlserver.py`](test_load_weekly_sqlserver.py) | Source checksum, CSV-to-SQL and database contract tests |
| [`sql_integration_smoke.py`](sql_integration_smoke.py) | Real SQL Server import, rollback, coexistence and view checks |
| [`DISCREPANCIES.md`](DISCREPANCIES.md) | Original-data anomalies and monthly-source reconciliation |
| [`../../database/ER.md`](../../database/ER.md) | Shared SQL schema and lineage |

## Transformations and quality

The official source normally dates reports on a Monday for the **preceding calendar week**. We map it to the previous Monday as `date` (SQL `period_start`) and preserve the original label in `report_date`. A duplicate report dated **2006-05-02** duplicates 2006-05-01 prices exactly and is excluded only from the derived table. The **2023-01-01** Sunday row is mapped to reference week starting 2022-12-26; original date and values are unchanged.

Every source record is checked for required fields, valid dates, finite plausible prices, duplicate weeks and historical coverage. The two missing weeks **2019-12-16** and **2019-12-23** are *not interpolated*. See [documented discrepancy decisions](DISCREPANCIES.md).

The weekly-to-monthly calendar-weighted reconciliation yields **166 comparable monthly prices out of 168** for 2019–2025; four differ by more than 0.00003 EUR/L. These are explicitly recorded as methodological differences, not silently altered values.

## SQL mapping

| CSV field | Canonical SQL `wds.fuel_prices` |
| --- | --- |
| `source_id` | `FUEL_MARKET__MASE_WEEKLY_PRICES`, FK `wds.data_sources` |
| Original raw JSON SHA-256 | `source_snapshot_sha256`, FK `wds.source_snapshots` |
| `date` | `period_start` (reference Monday) |
| `report_date` | `source_report_date` (reported date, including anomalies) |
| `country_code`, `frequency`, `fuel_type`, `service_mode` | Same named fields: `IT`, `week`, `petrol/diesel`, `self_service` |
| `product_code` | `source_product_code` (MASE 1/2); `fuel_grade='source_defined'` |
| `retail_price_eur_l` | Decimal EUR/L = raw price / 1,000 |
| `net_price_eur_l`, `vat_eur_l`, `excise_eur_l` | **SQL NULL** (not in this export) |

**Never combine the weekly and monthly rows as independent observations in a regression without accounting for their different frequency and shared underlying source.** The SQL destination is shared; `source_id` + snapshot fingerprint preserve identity.

## SQL verification

`wds.fuel_prices` contains both monthly and weekly MASE data, kept distinct by `source_id`, frequency and natural key. Migration [005](../../database/schema/005_weekly_source_report_date.sql) stores `source_report_date`; [view 006](../../database/schema/006_weekly_view.sql) exposes the observed weekly rows without gap filling.

[SQL Server CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171) passed source reconstruction, **19 unit tests**, a 2,946-row combined schema, weekly reimport with zero duplicates and rollback after a deliberate value mismatch. That CI database was temporary; no persistent shared database is claimed.

## Reproduce

From the repository root:

```bash
python 01-data-collection/fuel-market/mase-weekly-prices/prepare_weekly.py
python 01-data-collection/fuel-market/mase-weekly-prices/reconcile_monthly.py --verify-known-pattern
python -m unittest discover -s 01-data-collection/fuel-market/mase-weekly-prices -p 'test_*.py' -v
python 01-data-collection/fuel-market/mase-weekly-prices/load_weekly_sqlserver.py
```

To download the latest official snapshot explicitly: `prepare_weekly.py --fetch`. Acquisition is separate from replaying the archived, immutable 2026-11-21 snapshot.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows preserve MASE weekly source acquisition and SQL integration validation.

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
