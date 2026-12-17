# EIA Brent Europe — original daily spot price (USD/barrel)

**Status: S09 · Analysis Ready** — [complete certification](CERTIFICATION.md) and [green real-data SQL verification](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178).

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **brent-crude**.

## Source, meaning and available coverage

- **Official original provider:** [U.S. Energy Information Administration (EIA), Europe Brent Spot Price FOB Daily XLS](https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls); series **RBRTE**.
- **Original variable:** a Brent Europe crude spot price quotation, in **US dollars per barrel (USD/BBL)**, with date of market observation; daily where reported. Not a price at Italian petrol stations.
- **Actual historical source period:** **1987-05-20 to 2026-11-17**, **9,132** genuine source records in the frozen 2026-11-22 snapshot, spanning **40 years**. There are no 1970–1987 Brent values in the source; nothing is interpolated before the original start.
- **Project temporal rule:** preserve **all actually available observations** from the requested minimum 1970 up to the most recent official observation (as-of acquisition), regardless of the primary **2019–2025** scientific comparison period. Keep older authentic records and 2026 partial year.
- **Role:** global crude-price covariate, lead–lag analysis and transmission into Italian petrol/diesel pump prices; combine with ECB for transparent **EUR/barrel** values when a same-date EUR/USD fixing exists.

## Provenance, data and code files

| Artifact | Contents |
| --- | --- |
| [raw/eia_RBRTEd_2026-11-22.xls](raw/eia_RBRTEd_2026-11-22.xls) | Exact immutable original official Excel BIFF8 workbook, 453,632 bytes |
| [processed/validation_report.json](processed/validation_report.json) | Real-source headers, original Excel row counts, checksum, all dates, missing values and full-history year coverage |
| [processed/brent_usd_barrel_daily_all.csv](processed/brent_usd_barrel_daily_all.csv) | Complete SQL-ready, source-hashed daily observations; no scientific-window cutoff |
| [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json) | Stored S07–S09 SQL row counts, cross-source joins and rollback evidence |
| [prepare_brent.py](prepare_brent.py) | Strict XLS reader (xlrd), date/price validation and reproducible full-history CSV/QA |
| [load_brent_sqlserver.py](load_brent_sqlserver.py) | Transactional SQL importer and exact source/SQL verification |
| [test_brent.py](test_brent.py) | Synthetic BIFF8 XLS fixtures and fail-closed parser/normalization regressions |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Source availability, EUR/USD matching and forecasting-availability restrictions |
| [CERTIFICATION.md](CERTIFICATION.md) | S01–S09 real-source certification and limits |

**Original source SHA-256:** `099cc50c88f3f28452b597744ca4c79147211cf15f9bbe3d7e232107d4e94672`.

The source is versioned as acquired on **22 November 2026**. Its latest original quotation is **17 November 2026**: the upper bound follows the provider's actually released data, not the current calendar day. Later EIA releases need a separate immutable snapshot and new certification.

## Data fields, transformations and natural keys

| Field | Meaning |
| --- | --- |
| `source_id` | `FUEL_MARKET__BRENT_CRUDE`, stable ID in [central source catalog](../../database/source_catalog.csv) |
| `source_snapshot_sha256` | Exact original XLS fingerprint, foreign key into `wds.source_snapshots` |
| `price_date` | Original EIA workbook Date, converted from Excel serial to ISO calendar date |
| `commodity_code` | `BRENT_EUROPE` |
| `quote_currency` / `price_unit` | `USD` / `USD/BBL` |
| `source_quote_text` | Decimal text reflecting the original numeric Excel price cell |
| `price_usd_per_barrel` | Original quoted value, parsed using `Decimal` (five decimal SQL representation) |

There were **zero empty/invalid original value cells** in the validated `Data 1` sheet. Weekends, holidays and days unreported by EIA are **not** filled; the source workbook remains the complete authority.

## SQL schema and cross-dataset integration

- **Physical canonical table:** `wds.oil_market_prices`, [schema 012](../../database/schema/012_oil_market_prices.sql). Natural key: source ID + observation date + commodity + currency + unit.
- **Original source lineage:** `(source_id, source_snapshot_sha256)` links each price row to the immutable raw XLS.
- **FX view:** `wds.v_brent_eur_daily`, [schema 013](../../database/schema/013_brent_fx_daily_view.sql). Exact **same-date** LEFT JOIN on `wds.exchange_rates` (ECB). **6,642** prices convert to EUR/barrel; **2,490** remain with NULL EUR value but original USD price intact.
- **Monthly view:** `wds.v_brent_monthly`, [schema 014](../../database/schema/014_brent_monthly_view.sql). Mean over published **observed quote days**; **475** original-data months.
- **MASE integration:** a real SQL join produced **740** monthly benzina/gasolio observations on matching Brent months. Monthly joins are valid for descriptive statistics, not automatically causal evidence.
- **S07/S08 proof:** **9,132** exact database values checked against original source, **0** inserted on repeat load, FK verified and intentional SQL corruption rejected and rolled back in [CI #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178).

**No permanent/shared database deployment is claimed.** The certified SQL execution uses an isolated SQL Server 2022 container in GitHub Actions.

## Reproducibility

From repository root:

```bash
python -m pip install "xlrd==2.0.1" "xlwt==1.3.0"
python 01-data-collection/fuel-market/brent-crude/prepare_brent.py
python -m unittest discover -s 01-data-collection/fuel-market/brent-crude -p 'test_*.py' -v
python 01-data-collection/fuel-market/brent-crude/load_brent_sqlserver.py
# SQL --apply/--check require pyodbc, ODBC Driver 18 and authorized WDS_DB_* env:
python 01-data-collection/fuel-market/brent-crude/load_brent_sqlserver.py --apply
python 01-data-collection/fuel-market/brent-crude/load_brent_sqlserver.py --check
```

Source cell values are not corrected or rewritten. All missing/unknown rates remain missing, not invented. **EIA observation dates do not establish exact public release timestamps**, so strict causal forecasting must enforce an evidence-based as-of availability rule. See [S09 certification](CERTIFICATION.md).

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. The workflow covers full-history Brent source acquisition, validation and S09 SQL certification.

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
