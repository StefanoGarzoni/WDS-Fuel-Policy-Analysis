# MASE national monthly pump prices

**Status: S09 · Analysis Ready** (historical national petrol/diesel monthly data). [Certification and CI evidence](CERTIFICATION.md). SQL Server has been tested in CI; deployment to a persistent shared database remains separate.

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **mase-monthly-prices**

## Source and purpose

- **Official source:** [MASE national monthly pump prices](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti)
- **Original temporal grain:** Monthly; 1996–2026
- **Role in the study:** Price, VAT, excise and ex-tax components; primary Italy price target.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | Verified S09 scope, SQL Server evidence and limitations |
| [`raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json`](raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json) | Original source file |
| [`processed/fuel_prices_monthly_2019_2025.csv`](processed/fuel_prices_monthly_2019_2025.csv) | Normalized data or validation report |
| [`processed/fuel_prices_monthly_all.csv`](processed/fuel_prices_monthly_all.csv) | Normalized data or validation report |
| [`processed/validation_report.json`](processed/validation_report.json) | Normalized data or validation report |
| [`processed/validation_report.md`](processed/validation_report.md) | Normalized data or validation report |
| [`apply_verified_corrections_sqlserver.sql`](apply_verified_corrections_sqlserver.sql) | Reviewed SQL correction query |
| [`corrections.json`](corrections.json) | Versioned, verified source overrides |
| [`load_to_sqlserver.py`](load_to_sqlserver.py) | Older `dbo.FuelPrices` ingestion, not canonical |
| [`load_canonical_sqlserver.py`](load_canonical_sqlserver.py) | Transactional canonical `wds.fuel_prices` import + database audit |
| [`test_canonical_sqlserver.py`](test_canonical_sqlserver.py) | CSV-to-SQL mapping, checksum and error handling unit tests |
| [`sql_integration_smoke.py`](sql_integration_smoke.py) | Real SQL Server integration, idempotency and rollback test |
| [`prepare_dataset.py`](prepare_dataset.py) | Normalize, validate and generate reports |
| [`test_prepare_dataset.py`](test_prepare_dataset.py) | Unit and source-regression tests |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** year, month, product code, total price, VAT, excise, net/industrial component (source values ×1,000).

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Filter calendar month codes 1–12; reconcile gross price = net + VAT + excise, verify 12 months per year, and divide reported price fields by 1,000 to obtain EUR/L. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `MASE_MONTHLY_FUEL_PRICES` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.fuel_prices` — **DDL executed and real SQL verified in CI** |
| Natural record key | source, country, month, fuel type/grade, service mode |
| Data fields | year, month, product code, total price, VAT, excise, net/industrial component (source values ×1,000). |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |
| CSV-to-SQL mapping | `processed/fuel_prices_monthly_all.csv` → `wds.fuel_prices`: `date → period_start`, `product_code → source_product_code`, `fuel_grade = source_defined`; other same-named normalized fields are preserved |
| Snapshot reference | `source_snapshot_sha256` comes from `processed/validation_report.json.source_sha256` (SHA-256 `272950f39020a0a9894a7786c3300d7eaaf4316b77bfbc75a20b4e42c370ddc0`) |
| Separate loader | `load_to_sqlserver.py` targets a differently shaped `dbo.FuelPrices` table in original units; it is not a canonical `wds.fuel_prices` importer |
| Database state | **Isolated SQL execution verified; no persistent shared deployment**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Price, VAT, excise and ex-tax components; primary Italy price target. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
## S07–S09: canonical SQL import and verification

The canonical SQL Server destination is `wds.fuel_prices`, separated from the older `dbo.FuelPrices` table. The import **always uses the validated CSV** and checks the raw snapshot SHA-256; it never rewrites source data or silently overwrites an existing observation.

From the repository root:

```powershell
python -m pip install pyodbc
python 01-data-collection/fuel-market/mase-monthly-prices/load_canonical_sqlserver.py
# Set WDS_DB_SERVER, WDS_DB_NAME, WDS_DB_USER, WDS_DB_PASSWORD for your dedicated SQL Server DB.
# Configure WDS_DB_DRIVER; use WDS_DB_TRUST_SERVER_CERTIFICATE=yes only for trusted local test instances.
python 01-data-collection/fuel-market/mase-monthly-prices/load_canonical_sqlserver.py --apply --audit-output mase_sql_audit.json
python 01-data-collection/fuel-market/mase-monthly-prices/load_canonical_sqlserver.py --check
```

`--apply` installs `wds` DDL, registers the source/snapshot, imports and checks every record in one SQL transaction. Re-running it must insert **0** duplicates; a conflicting row causes rollback. The [GitHub Actions test](workflows/mase-sql-validation.yml) was used to run these checks in a temporary SQL Server DB. **S09 was verified by [SQL Server integration run #44903306759](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759);** a persistent project instance can be populated with the same loader. Release timestamps are not derived from the JSON; do not treat this historical source as a known-in-advance predictive covariate.

## Reproduce the processed dataset

```bash
python 01-data-collection/fuel-market/mase-monthly-prices/prepare_dataset.py
python -m unittest discover -s 01-data-collection/fuel-market/mase-monthly-prices -p "test_prepare_dataset.py" -v
```

The source has 3,234 records across multiple petroleum products and period types. The normalized petrol/diesel CSV has **740 monthly observations**; the 2019–2025 study extract has **168 observations**. The immutable source is reconciled using the verified [corrections manifest](corrections.json); the issue-level evidence is in [DISCREPANCIES.md](DISCREPANCIES.md).

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. This workflow verifies canonical MASE monthly-price SQL import, provenance, row-level reconciliation, analytical views and idempotency.

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
