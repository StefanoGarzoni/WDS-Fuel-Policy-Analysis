# European Commission Weekly Oil Bulletin — full original price history

**Status: S09 · Analysis Ready** for weekly prices 2005–2026, as certified from the 2026-11-22 official source vintage. [S09 certification](CERTIFICATION.md) · [green real SQL Server run #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959).

[Project](../../../README.md) → [Phase 01](../../README.md) → [Fuel Market & Petroleum Prices](../README.md) → **eu-oil-bulletin**.

## Scope and source

- **Primary provider:** [European Commission — Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en), [original price history XLSX](https://energy.ec.europa.eu/document/download/906e60ca-8b6a-44e7-8589-652854d2fd3f_en?filename=Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx).
- **Available price data:** **2005-01-03 to 2026-11-16**, **1,093** observed weekly Monday dates, **30** geographic or aggregate codes, six petroleum-product grades and two tax variants. Not all geo/product/period combinations have observations.
- **Project acquisition horizon:** from **1970** subject to provider availability and latest published data; no original weekly-price rows exist for 1970–2004 in this source workbook. **2019–2025 is an analysis filter, never the ingestion cutoff**.
- **Frozen official original:** `raw/ec_weekly_oil_bulletin_history_2026-11-22.xlsx`, SHA-256 `d03df345caa9b7ddad9a70b4fccf81b658dd7122fa55f61b49f6637e968f70d5`. Never rewrite an official original file.
- **Purpose:** Comparable price levels with and without tax for Italy, Germany, France and Spain, plus all other country/aggregate series, to analyze fiscal differences and price transmission.

## Raw file, full normalized data and scripts

| Repository file | Verified purpose |
| --- | --- |
| [raw/ec_weekly_oil_bulletin_history_2026-11-22.xlsx](raw/ec_weekly_oil_bulletin_history_2026-11-22.xlsx) | All seven official XLSX worksheets unchanged |
| [processed/eu_oil_bulletin_prices_all.csv](processed/eu_oil_bulletin_prices_all.csv) | All **288,711** source-quoted weekly prices, with original header, row, units, tax status, quality flag and raw SHA |
| [processed/eu_oil_bulletin_exchange_rates_all.csv](processed/eu_oil_bulletin_exchange_rates_all.csv) | **30,754** source exchange-rate reference observations, without inferring exchange direction |
| [processed/validation_report.json](processed/validation_report.json) | Whole-workbook source profile, 30 geographies, 1,093 source weeks, 104,769 blank cells, 49 missing weeks and all anomalous tax inversion details |
| [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json) | Exact real-SQL row counts, view coverage, MASE weekly joins and corruption/rollback tests |
| [prepare_bulletin.py](prepare_bulletin.py) | Validates official source Excel headings, products, units, prices and FX references, generates complete canonical CSVs |
| [load_bulletin_sqlserver.py](load_bulletin_sqlserver.py) | Source-replaying SQL Server loader, FK/source checks, exact row comparisons, transactional insert and idempotency |
| [test_bulletin.py](test_bulletin.py) | Original-workbook synthetic regression tests, date and header guards, tax anomalies and exact SQL equality |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Verifiable gaps, anomalous source values, publication timing and restrictions |
| [CERTIFICATION.md](CERTIFICATION.md) | Detailed S01–S09 stages and reproducibility evidence |

## Facts, dimensions, units and SQL

The original weekly price-matrix columns are preserved for **`euro95`, `diesel`, `heating_oil`, `fuel_oil_1`, `fuel_oil_2`, `LPG`**, under both **`with_tax`** and **`without_tax`**. Original headers/Excel row identifiers and source text are retained for auditing. The raw source also provides currency-exchange reference columns that are retained as a separate table without guessing quote direction.

- **Source ID:** `FUEL_MARKET__EU_OIL_BULLETIN` in [source catalog](../../database/source_catalog.csv).
- **Base price table:** `wds.eu_oil_bulletin_prices`, [DDL 015](../../database/schema/015_eu_oil_bulletin_prices.sql). Primary key source + original week + geography + product + tax status; original workbook SHA as FK.
- **FX-reference table:** `wds.eu_oil_bulletin_fx_references`, also [DDL 015](../../database/schema/015_eu_oil_bulletin_prices.sql); original source week, geography, source sheet, exact rate string and SHA.
- **Original units:** `EUR_PER_1000_L` for petrol/diesel/heating oil/LPG; `EUR_PER_TONNE` for heavy-fuel-oil grades. Do **not** divide tonne quotes by 1,000 to make per-litre prices.
- **Descriptive petrol/diesel view:** `wds.v_eu_oil_bulletin_road_fuels` ([DDL 016](../../database/schema/016_eu_oil_bulletin_road_fuels_view.sql)), **63,530** source week × geography × petrol/diesel groups, converting valid original EUR/1000L values to EUR/L. Gross, net and derived difference stay separate.
- **Real MASE comparison:** **2,122** price observations matched for Italian original weeks in the verified disposable SQL Server. This descriptive match is not evidence of a causal policy effect.

## Data-quality limitations

The genuine price matrix includes **104,769 blank cells**, **49 missing weekly dates**, **four zero quotes** and **43 gross-price-below-net-price pairs** (86 source rows flagged). These stay visible in the source table; **nothing is filled or overwritten**. Suspect prices are excluded from the *derived analytical view* instead of being silently repaired. See [DISCREPANCIES.md](DISCREPANCIES.md).

The same original XLSX also includes **Consumption**, **VAT**, **Excise duties**, **Excise duties - components** and **Other Indirect Taxes** tabs. They are retained completely, but this *weekly-price dataset's S09* does not assert those distinct logical datasets have been normalized or loaded. They should be processed separately under fiscal/demand categories with their original units and validity periods.

**Publication/forecast leakage:** Monday identifies the reported *price reference week*, not necessarily the time the bulletin became publicly available. Avoid using same-week prices as forecaster inputs before publication.

## Reproduce and deploy

```bash
python -m pip install "openpyxl==3.1.5"
python 01-data-collection/fuel-market/eu-oil-bulletin/prepare_bulletin.py
python -m unittest discover -s 01-data-collection/fuel-market/eu-oil-bulletin -p 'test_*.py' -v
python 01-data-collection/fuel-market/eu-oil-bulletin/load_bulletin_sqlserver.py
# For an authorized dedicated SQL Server (ODBC Driver 18, pyodbc, WDS_DB_*):
python 01-data-collection/fuel-market/eu-oil-bulletin/load_bulletin_sqlserver.py --apply
python 01-data-collection/fuel-market/eu-oil-bulletin/load_bulletin_sqlserver.py --check
```

Successful S07/S08 verification used an **ephemeral SQL Server 2022 test database** in [CI #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959), not an asserted permanent shared deployment. For new weekly publications acquire another unchanged original version and rerun S03–S09 before updating certification.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows preserve the original source audit and full-history S09 integration and certification for the EU Weekly Oil Bulletin.

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
