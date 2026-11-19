# MASE national monthly pump prices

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
| [`raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json`](raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json) | Original source file |
| [`processed/fuel_prices_monthly_2019_2025.csv`](processed/fuel_prices_monthly_2019_2025.csv) | Normalized data or validation report |
| [`processed/fuel_prices_monthly_all.csv`](processed/fuel_prices_monthly_all.csv) | Normalized data or validation report |
| [`processed/validation_report.json`](processed/validation_report.json) | Normalized data or validation report |
| [`processed/validation_report.md`](processed/validation_report.md) | Normalized data or validation report |
| [`apply_verified_corrections_sqlserver.sql`](apply_verified_corrections_sqlserver.sql) | Reviewed SQL correction query |
| [`corrections.json`](corrections.json) | Versioned, verified source overrides |
| [`load_to_sqlserver.py`](load_to_sqlserver.py) | SQL Server ingestion |
| [`prepare_dataset.py`](prepare_dataset.py) | Normalize, validate and generate reports |
| [`test_prepare_dataset.py`](test_prepare_dataset.py) | Unit and source-regression tests |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** year, month, product code, total price, VAT, excise, net/industrial component (source values ×1,000).

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Filter calendar month codes 1–12; reconcile gross price = net + VAT + excise, verify 12 months per year, and divide reported price fields by 1,000 to obtain EUR/L. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Integration

Price, VAT, excise and ex-tax components; primary Italy price target. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
## Reproduce the processed dataset

```bash
python 01-data-collection/fuel-market/mase-monthly-prices/prepare_dataset.py
python -m unittest discover -s 01-data-collection/fuel-market/mase-monthly-prices -p "test_prepare_dataset.py" -v
```

The source has 3,234 records across multiple petroleum products and period types. The normalized petrol/diesel CSV has **740 monthly observations**; the 2019–2025 study extract has **168 observations**. The immutable source is reconciled using the verified [corrections manifest](corrections.json); the issue-level evidence is in [DISCREPANCIES.md](DISCREPANCIES.md).
