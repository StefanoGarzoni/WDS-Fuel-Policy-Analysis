# EIA Brent Europe spot — S09 Certification

**Status: S09 · Analysis Ready**, for the **full historical daily observations published in the official EIA workbook** acquired on 2026-11-22.

**Official primary source:** [U.S. Energy Information Administration — Europe Brent Spot Price FOB, Daily XLS](https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls)  
**Source series ID:** `RBRTE` · USD/barrel · original sheet `Data 1`  
**Retained original:** [eia_RBRTEd_2026-11-22.xls](raw/eia_RBRTEd_2026-11-22.xls)  
**Source SHA-256:** `099cc50c88f3f28452b597744ca4c79147211cf15f9bbe3d7e232107d4e94672`  
**Successful full-source CI:** [GitHub Actions #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178) · SQL Server 2022 real-source integration, source-vintage replay and regressions.

## Certified scope and measured facts

| Measure | Verified original-data result |
| --- | --- |
| Project requested minimum | 1970-01-01, **where the provider has original data** |
| Actual official EIA historical start | **1987-05-20** (no fabricated Brent data for 1970–1987) |
| Latest official quote in this snapshot | **2026-11-17**, five days before acquisition (2026-11-22) |
| Original workbook rows / normalized source observations | **9,132 / 9,132** (all source facts retained) |
| Invalid/blank source price cells | **0** |
| Nonempty calendar months observed | **475** |
| Number of source years represented | **40** (1987–2026) |
| Exact-date ECB EUR/USD matches | **6,642** |
| Brent observations without an exact-date ECB fixing | **2,490**, retained in Brent with NULL EUR conversion |
| Monthly MASE petrol/diesel facts joined to observed Brent months | **740** |
| First real SQL load | **9,132** inserted with original-snapshot FK |
| Repeated SQL load | **0** inserted; **9,132** unchanged |
| Deliberate SQL price corruption | Detected, then transaction rolled back |
| Persistent/shared project DB | **Not claimed**; certified environment is GitHub Actions ephemeral SQL Server |

The raw source is an original **Excel BIFF8 XLS** workbook, not a reconstructed CSV, and is never rewritten. The full source is normalized into a reproducible decimal CSV, with original numeric cell text retained. Holiday/nontrading dates not present in the source are not synthesized.

## Evidence through lifecycle S01–S09

| Stage | Verified artifact/proof |
| --- | --- |
| **S01–S02** | Selected Brent Europe spot FOB, USD/barrel, exact original EIA daily series `RBRTE`; scientific 2019–2025 analysis is only an optional filter; project 1970 start is source-limited |
| **S03** | Immutable [original official workbook](raw/eia_RBRTEd_2026-11-22.xls), SHA-256 verified and committed |
| **S04** | Actual `Contents` / `Data 1` EIA headers and series identifier, Excel date parsing, 1987–2026 temporal bounds; [canonical DDL 012](../../database/schema/012_oil_market_prices.sql), [daily FX view 013](../../database/schema/013_brent_fx_daily_view.sql), [monthly view 014](../../database/schema/014_brent_monthly_view.sql) |
| **S05** | Entire 9,132-row workbook validated for source identity, original dates, duplicate days, positive finite source prices, units and missing cells; [original-source QA report](processed/validation_report.json) and [discrepancies](DISCREPANCIES.md) |
| **S06** | [Source-hashed full-history normalized CSV](processed/brent_usd_barrel_daily_all.csv), deterministic byte-for-byte reconstruction and exact-decimal prices |
| **S07** | Real 9,132 original EIA price rows loaded into `wds.oil_market_prices` in isolated SQL Server 2022; source/snapshot composite FK and primary keys executed |
| **S08** | Exact row-by-row SQL comparison, 475 monthly aggregates, 6,642 same-day ECB matches, **740** MASE monthly matches; idempotent 0-insert repeat and intentional corruption/rollback verified |
| **S09** | [Successful complete SQL CI run #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178); synthetic regression tests, official-source replay, real SQL execution, provenance and all cross-dataset checks passed |

[Machine-readable SQL integration summary](processed/sql_integration_evidence.json) · [CI implementation](../../../.github/workflows/brent-full-history-s09.yml).

## Restrictions / interpretation

- **Data-source coverage is not 1970 coverage:** the official EIA source begins in 1987. The project's requested lower bound does not authorize fabricated earlier quotes. Later publication requires a *new* dated immutable snapshot and S03–S09 recertification.
- **Quote date is not availability timestamp.** Do not use spot observations at a forecasting origin earlier than their actual publication/availability; stricter as-of backtesting requires a release calendar or conservative lag.
- `wds.v_brent_monthly` is the mean over **observed source price days**, not calendar days; months without quotations are not filled.
- `wds.v_brent_eur_daily` joins **only original same-day ECB EUR/USD quotes**, preserving all Brent observations in a LEFT JOIN. The 2,490 unmatched Brent rows have `NULL` in EUR conversion; no forward-/back-filling, including 1987–1998 before ECB EUR fixing existed.
- Conversion is **USD/barrel divided by USD per EUR**, not multiplied. Converted EUR/barrel values are derived, not independently observed.
- Same-date ECB matching is a descriptive alignment; exact market release times differ and are not known from the raw day labels. When constructing forecasting features, respect release-time constraints.
- Original EIA numeric cells are exported with precision preserved as `Decimal`; the stored raw workbook remains authoritative if the provider revises the history.
- SQL testing used a **disposable CI container**, not a permanent or shared project SQL Server. On the actual designated project DB, the transactional loader must be authorized and executed separately.

## Reproduction (repository root)

```bash
python -m pip install "xlrd==2.0.1" "xlwt==1.3.0"
python 01-data-collection/fuel-market/brent-crude/prepare_brent.py
python -m unittest discover -s 01-data-collection/fuel-market/brent-crude -p 'test_*.py' -v
python 01-data-collection/fuel-market/brent-crude/load_brent_sqlserver.py
# With pyodbc, ODBC Driver 18, and an authorized WDS_DB_* SQL Server configuration:
python 01-data-collection/fuel-market/brent-crude/load_brent_sqlserver.py --apply
python 01-data-collection/fuel-market/brent-crude/load_brent_sqlserver.py --check
```

The 2026-11-22 original snapshot has a frozen acquisition-date freshness check; the parser does not reject this valid immutable version merely because it is replayed in later years.
