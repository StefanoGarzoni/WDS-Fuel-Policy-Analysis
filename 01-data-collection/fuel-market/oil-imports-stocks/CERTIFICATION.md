# Eurostat Monthly Oil Stocks & Imports — S09 Certification

**Status: S09 · Analysis Ready** for **all published original numeric observations** in the official 2026-11-22 Eurostat `nrg_stk_oilm` and `nrg_ti_oilm` source snapshots.

**S09 real-data SQL Server 2022 proof:** [successful full original-source GitHub Actions #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448) · [machine-readable SQL integration audit](processed/sql_integration_evidence.json) · [full original-source QA](processed/source_quality.json) · [discrepancy register](DISCREPANCIES.md).

## Primary originals and complete available coverage

| Official dataset | Measured dimensions | Source-published coverage in frozen snapshot | Original SHA-256 |
| --- | --- | --- | --- |
| [Eurostat `nrg_stk_oilm`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm) | `freq`, `stk_flow` (stock or stock-flow category), `siec` petroleum product, `unit`, `geo` | **2013-01–2026-10** (166 month columns) | `8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19` |
| [Eurostat `nrg_ti_oilm`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | `freq`, `siec`, origin `partner`, `unit`, destination `geo` | **2008-01–2026-10** (226 month columns) | `c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41` |

**Original first-party files:** [stock TSV gzip](raw/eurostat_nrg_stk_oilm_2026-11-22.tsv.gz) and [imports TSV gzip](raw/eurostat_nrg_ti_oilm_2026-11-22.tsv.gz) downloaded from the complete [Eurostat API](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/) without filtering country, product, partner or source month. Original gzip bytes frozen and preserved unchanged.

**Requested project collection horizon:** 1970-01-01 to the latest verifiably published observation **subject to provider history**. Do not invent stock figures before 2013 or import records before 2008, nor observations after October 2026 in this dated source vintage. The 2019–2025 research window is **not** a data engineering cutoff.

## Original-source census / verified losslessness

| Source measurement | `nrg_stk_oilm` | `nrg_ti_oilm` | Both |
| --- | ---: | ---: | ---: |
| Original source series | 65,394 | 207,171 | 272,565 |
| Numeric original observations | 7,934,613 | 24,385,642 | **32,320,255** |
| Explicit observed zero numeric values | 6,042,597 | 23,339,049 | **29,381,646** |
| Original individual nonzero values | 1,892,016 | 1,046,593 | **2,938,609** |
| Lossless source-series zero runs | 127,683 | 704,945 | **832,628** |
| Original marked missing cells | 2,920,791 | 22,435,004 | **25,355,795** |
| Original negative numeric values | 1,630 | 210 | **1,840** |
| Provisional `p` numeric values | 76,403 | 117,066 | **193,469** |

The 25,355,795 missing source cells (including 94 explicitly qualified `@C`) remain **missing**. The 29,381,646 observed zeros remain **reported source zeros**, not converted into missingness. To avoid physically materializing 29.4 million repetitive zero observations, the original consecutive months with the **same series key, original numeric literal and source qualifier** are compressed into **832,628** reversible zero intervals. Source period, country, partner/stock-flow, product, original text, flag, original row and SHA remain traceable and reconstructible. Source `THS_T` means **thousands of metric tonnes** throughout, not barrels or tonnes.

Source negative values and provisional status are retained unaltered and highlighted in QA, not silently corrected. The [complete discrepancies register](DISCREPANCIES.md) covers provider gaps, negatives, missing markers, units, timing, nonadditive series and future revisions.

## Lifecycle S01–S09 evidence

| Stage | Concrete, verifiable proof |
| --- | --- |
| **S01–S02** | Two official Eurostat datasets identified, economic scope/dimensions and methodological roles documented; provider limits 2008/2013–2026 against project 1970 floor |
| **S03** | Two complete official compressed TSV originals in [raw/](raw/) with original SHA-256 fingerprints and 2026-11-22 capture vintage, verified before processing |
| **S04** | [Exhaustive raw profiling #45067475187](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45067475187): all 272,565 source series, 392 source-month columns across two datasets, all original codes, 32.32m numeric, 25.36m missing, negative and provisional census |
| **S05** | [S05 discrepancy register](DISCREPANCIES.md) records 29.38m true zeros, 1,840 negative, 193,469 provisional `p`, 94 missing `@C`; all source quantities and status qualifiers retained with no arbitrary repairs |
| **S06** | [Source normalizer](prepare_eurostat.py) emits four losslessly source-backed gzipped tables and [full QA JSON](processed/source_quality.json). **Every output was regenerated identically byte-for-byte from the original two gzip sources**, [green S06 run #45067911229](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45067911229); synthetic fixtures [CI #45068098116](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068098116) |
| **S07** | Canonical source-FK schema [017](../../database/schema/017_eurostat_oil_supply.sql) executed on **real source facts** in isolated SQL Server 2022: **2,938,609** nonzero records, **832,628** exact zero runs, original month calendar and two separately hashed raw snapshots |
| **S08** | [Reconstruction view 018](../../database/schema/018_eurostat_oil_supply_view.sql) preserves the **32,320,255** original numeric facts without converting missing to zero. SQL values and flags checked against source-specific original compressed outputs; **448** monthly Italian MASE price matches to import months and **328** to stock months. Full second SQL load inserts **0** new records; deliberate SQL corruption detected and rolled back |
| **S09** | [Complete full-source SQL CI #45068798448 succeeded](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448). Immutable sources, normalized full history, original QA, exact source-to-SQL checks, nonduplicating repeat, isolated failure/rollback and DB/schema/ER/README certification published |

## Executed SQL contract

- `wds.oil_supply_nonzero` — original individual nonzero facts, including negative values, keyed by dataset + full original Eurostat series code + month, with source SHA FK and original `THS_T` unit.
- `wds.oil_supply_zero_runs` — only **observed original numeric zero** series, lossless same-series/time contiguous runs, with original zero string, country, product, partner/stock flow, row and flag.
- `wds.oil_supply_month_calendar` — actual published original monthly source axes: 166 stock and 226 import months.
- `wds.v_oil_supply_all_observed` — original observations reconstructed through month-calendar join; missing `:` is absent rather than zero; **no summation across different `partner`, `stk_flow` or `siec`**.
- `wds.source_snapshots` — one immutable original archive fingerprint for each of the two Eurostat source datasets under stable `FUEL_MARKET__OIL_IMPORTS_STOCKS` `source_id`.

**SQL execution claims:** the source data were imported, verified, reimported (zero new facts), deliberately corrupted (detected), and rolled back in a **disposable GitHub Actions SQL Server 2022 instance**, **not** on a deployed permanent/shared production WDS database. The original snapshots are source-vintage specific; future Eurostat revisions require dated immutable new originals and S03–S09 recertification.

## Scientific limitations

Use stocks as potential **stock levels** and imports as **monthly flows**, not interchangeable measurements. Source country and partner/product/flow codes often include published aggregates; joining or summing them without code-list semantics can double-count data. Month label reflects the observation period, **not authenticated public availability**, so time-series forecasting must use publication-aware feature availability. No causal effect is established simply by descriptive Italy-month MASE matching.

## Reproduction (repository root)

```bash
python -m unittest discover -s 01-data-collection/fuel-market/oil-imports-stocks -p 'test_*.py' -v
python 01-data-collection/fuel-market/oil-imports-stocks/prepare_eurostat.py
python 01-data-collection/fuel-market/oil-imports-stocks/load_eurostat_sqlserver.py
# Requires ODBC Driver 18, pyodbc and authorized WDS_DB_* SQL configuration:
python 01-data-collection/fuel-market/oil-imports-stocks/load_eurostat_sqlserver.py --apply
python 01-data-collection/fuel-market/oil-imports-stocks/load_eurostat_sqlserver.py --check
```

**Full evidence:** [source QA](processed/source_quality.json), [SQL evidence](processed/sql_integration_evidence.json), [original data integrity](DISCREPANCIES.md), [workflow](../../../.github/workflows/eurostat-oil-full-history-s09.yml).
