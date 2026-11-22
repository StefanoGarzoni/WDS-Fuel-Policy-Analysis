# European Commission Weekly Oil Bulletin — S09 Certification

**Status: S09 · Analysis Ready for all original-source WEEKLY PRICE observations available in the authenticated 2026-11-22 workbook.**

**Provider:** European Commission, DG Energy — [Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en).  
**Primary raw original:** [historical official XLSX 2005 onward](raw/ec_weekly_oil_bulletin_history_2026-11-22.xlsx) (4.5 MB; original seven-sheet workbook unchanged).  
**Original SHA-256:** `d03df345caa9b7ddad9a70b4fccf81b658dd7122fa55f61b49f6637e968f70d5`.  
**Successful full original-source SQL Server 2022 integration:** [GitHub Actions #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959).  
**Verifiable machine-readable audit:** [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json).

## Actual historical scope and source completeness

| Property | Source- and SQL-verified result |
| --- | --- |
| Project requested minimum | **1970-01-01**, subject to actual official source availability |
| Commission weekly price archive starts | **2005-01-03**, not 1970; no pre-2005 observations are fabricated |
| Latest available price date in frozen 2026-11-22 snapshot | **2026-11-16** (Monday; weekly report is normally distributed later) |
| Observed historical Mondays | **1,093** |
| Missing historical reference weeks | **49** (gap intervals and dates explicitly recorded in QA) |
| Source geography/aggregate codes | **30** (national codes plus EU/euro-area aggregates; UK historical observations retained) |
| Petroleum-product types | **6** (euro95, diesel, heating oil, fuel oil types 1 and 2, LPG) |
| Original price variants | **2** (including tax / excluding tax) |
| Full original price cells normalized and real-SQL validated | **288,711** |
| Original exchange-rate reference cells normalized and real-SQL validated | **30,754** |
| Original price cells without observations | **104,769** (remain absent, not interpolated) |
| Zero-price source cells retained and flagged | **4** |
| Suspect original gross-price-below-net-price pairs | **43** |
| Source price rows explicitly marked `suspect_tax_inversion` | **86** (both sides of 43 source pairs) |
| Analytical road-fuel week × location × product groups | **63,530** |
| Observed EU-source Italy price groups matching MASE national weekly facts | **2,122** |
| Repeated SQL import | **0** additional price rows, **0** additional FX rows |
| Intentional in-DB data corruption | Detected and rolled back successfully |
| Production/persistent SQL Server | **NOT claimed**: successful verification used an isolated, ephemeral CI database |

**No false repairs:** all 288,711 quoted source price observations, including four zeros and the 86 rows implicated in tax inversions, are retained in the canonical SQL table with their exact original source price text, Excel row, date, geography and product. Missing values are not converted to zeros and absent weeks are not filled. The derived **EUR/L road-fuel view excludes suspicious, zero, or otherwise nonpositive price cells**, but no original facts are destroyed.

## Lifecycle evidence S01–S09

| Stage | Evidence |
| --- | --- |
| **S01–S02** | Official EU price history, all published 2005–2026 Mondays, six petroleum products, both tax regimes, 30 source geographies; project 1970 minimum is provider-limited, 2019–2025 remains a separate analytical filter |
| **S03** | Exact official XLSX original in `raw/`, 7 sheets unchanged, SHA-256 and frozen acquisition vintage |
| **S04** | Original workbook headers, all 180 price columns per tax sheet, 30 geography markers per sheet, 15 source FX columns per sheet, product-specific original units; SQL schema [015](../../database/schema/015_eu_oil_bulletin_prices.sql) and view [016](../../database/schema/016_eu_oil_bulletin_road_fuels_view.sql) |
| **S05** | [Detailed full-history QA](processed/validation_report.json), 49 missing weeks, 104,769 absent price cells, 4 zeros, 43 tax inversions, unique source keys and original date checks. [Discrepancy register](DISCREPANCIES.md) identifies exceptions and restrictions |
| **S06** | Full original-source unit-preserving [price CSV](processed/eu_oil_bulletin_prices_all.csv) and [FX-reference CSV](processed/eu_oil_bulletin_exchange_rates_all.csv); independently repeated byte-for-byte from original workbook with all original source header and row references |
| **S07** | Real 288,711 price facts and 30,754 ancillary source FX reference facts loaded into a disposable SQL Server 2022 instance with FK to exact raw original SHA and natural-key constraints |
| **S08** | All 319,465 source data rows verified one-for-one against SQL, 63,530 view groups, 2,122 MASE national weekly joins, second import idempotent, deliberately changed source quote detected and rolled back |
| **S09** | [Successful real original-source CI run #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959), synthetic regression tests for anomalous workbook/headers, source-to-processed replay, real SQL audits, complete source-/unit-preserving documentation and certification |

## Important interpretation and certified boundary

1. The *price* dataset covers the complete historical price matrices under **`Prices with taxes`** and **`Prices wo taxes`**. The original workbook also contains **Consumption**, **VAT**, **Excise duties**, **Excise duties - components**, and **Other Indirect Taxes**. These five sheets are retained, immutably, but are **not falsely claimed to have been normalized and certified here**; they belong to additional fiscal/demand analyses and require separate source-aware preparation and certification.
2. Source worksheet unit headers identify **EUR per 1,000 litres** for petrol, diesel, heating oil, LPG, and **EUR per tonne** for heavy fuel oil 1/2. In the base SQL facts the original units remain explicit. The analytical `wds.v_eu_oil_bulletin_road_fuels` view divides price by **1,000 only for euro95 and diesel**, never for tonne-based products. Source FX references are preserved without guessing original exchange-rate quote direction.
3. The 43 observed tax inversions are anomalous **source facts**, not automatically corrected. Their 86 source rows are marked and excluded from *derived* tax-spread/price-series view calculations; all remain available for forensics.
4. The workbook's **EU** and **EUR** aggregates are not interchangeable with sovereign countries. The **UK** series is retained historically, not represented as current EU membership. Empty country/year/product combinations are explicit missingness, not zero prices.
5. Publication dates are different from Monday observation dates; the Commission distributes subscriber bulletins later in the week. Backtesting or causal work must avoid assuming the published weekly price was known from Monday morning. A strict as-of publication timestamp requires separate evidence.
6. The original XLSX is a frozen **2026-11-22 source vintage**. For later releases, acquire a separately named raw snapshot, diff revised historical observations, rerun QA and SQL evidence, and only then update S09.
7. The successful SQL Server 2022 integration happened in **GitHub Actions ephemeral CI**, not a persistent external WDS database. Importing a separate real server needs authorized configuration and verification.

## Reproduction

From repository root: install `openpyxl==3.1.5`, run `python 01-data-collection/fuel-market/eu-oil-bulletin/prepare_bulletin.py`, then `python -m unittest discover -s 01-data-collection/fuel-market/eu-oil-bulletin -p 'test_*.py' -v`. Next run `python 01-data-collection/fuel-market/eu-oil-bulletin/load_bulletin_sqlserver.py` for safe offline replay or `--apply` / `--check` with authorized SQL Server configuration. [Source+database CI workflow](../../../.github/workflows/eu-bulletin-full-history-s09.yml).
