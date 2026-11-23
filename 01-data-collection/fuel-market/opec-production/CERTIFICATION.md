# Full-History OPEC/Global Crude+Condensate Production — S09 Certification

**Status: S09 · Analysis Ready for the complete first-party EIA International Energy Statistics original 2026-11-23 vintage.** **Publisher: EIA (United States), NOT the Organization of the Petroleum Exporting Countries.** This certificate covers EIA-estimated **crude oil *including lease condensate*** production by geography and EIA-defined OPEC aggregate. **OPEC's own crude-only series, official quotas and targets remain outside this certificate.**

[SQL Server 2022 successful full-source CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223) · [Original-source deterministic S06 CI #45143958056](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45143958056) · [machine-readable QA](processed/source_quality.json) · [machine-readable SQL evidence](processed/sql_integration_evidence.json) · [discrepancies](DISCREPANCIES.md).

## Primary source, identity and period limits

| Evidence | Verified source fact |
| --- | --- |
| Original first-party source | [EIA International Energy Statistics bulk ZIP](https://www.eia.gov/opendata/bulk/INTL.zip), exactly preserved [raw/eia_intl_2026-11-23.zip](raw/eia_intl_2026-11-23.zip) |
| Immutable original file SHA-256 | `2a79be689b8d93787745b129630b1a5a97365ecb4528381d02da490264628857` |
| Actual original product & measurement | `INTL.57-1-*-TBPD.M/A` — "Crude oil including lease condensate production", **thousand barrels per day** |
| Full available monthly source history | **January 1973–July 2026** (643 reported OPEC monthly observations, each producer may have a different coverage) |
| Full available annual source history | **1973–2025** (53 reported OPEC annual observations) |
| Country/geographical source definitions | 261 distinct original EIA geography or geography-aggregate codes; original geography group expression saved separately |
| Source time policy | Project floor 1970 is source-limited (do not invent 1970–72) and upper bound is the last original observation (do not fabricate August–November 2026) |

The complete untouched EIA `INTL.txt` original JSONL within the frozen source ZIP contains 105,082 original series for *all* statistical topics. The logical **production dataset** is the entire original `57-1` crude+condensate TBPD product (522 monthly+annual series) — no filtering down to Italy, OPEC-only, modern OPEC members or 2019–2025. Source-defined `OPEC` is a geopolitical *aggregate*, not an ISO country. The original `geography` may be a compound expression; it is preserved in `wds.oil_production_series`.

## Full genuine source census

| Original source phenomenon | Exactly verified |
| --- | ---: |
| EIA source series, monthly | **261** |
| EIA source series, annual | **261** |
| All original source observation cells, numeric or missing | **117,527** |
| Genuine numeric production cells | **109,066** |
| Explicit numeric zero source values | **35,718** |
| Explicit missing `--` source values | **8,461** |
| Original negative numeric values | **0** |
| All source series rows physically verified in SQL | **522** |
| All source observations physically verified in SQL | **117,527** |
| SQL matches: source OPEC to source World | **643 months + 53 years = 696** |
| New rows inserted on second full SQL import | **0** |
| Original-source SQL corruption detected and rolled back | **Yes** |

Original missing facts are **not** imputed, excluded silently, or changed to zero. All original numeric strings and `--` markers remain separately accessible, irrespective of the derived numeric SQL quantity precision. Original units remain thousand barrels per day, **not** per month, tons or barrels per year. EIA OPEC/World ratios are computed only for matching observed dates/frequencies, not for partial/imputed periods.

## Stage-by-stage source-to-SQL evidence

| Stage | Source-backed completed gate |
| --- | --- |
| **S01–S02** | Original OPEC-themed production research variable scoped; publicly available *EIA* source explicitly identified after OPEC tabular distribution restriction. Statistical definition is EIA *crude incl lease condensate*, not OPEC-published crude-only or production quotas |
| **S03** | Complete official first-party [EIA International bulk original ZIP](raw/eia_intl_2026-11-23.zip) archived unchanged at 2026-11-23 SHA-256 `2a79be689b8d93787745b129630b1a5a97365ecb4528381d02da490264628857` |
| **S04** | All 522 `57-1` source series and all 117,527 original cells profiled, preserving actual 1973–2026/2025 periods and 261 geography codes/expressions. Original units/producer and OPEC/WORL aggregates are source-validated; [full QA](processed/source_quality.json) |
| **S05** | 8,461 original `--` missing markers, 35,718 true observed zeros, original source aggregate definitions, annual/monthly frequency differences and data-type/precision handling recorded. **No invented missing or corrected source values**; [discrepancy ledger](DISCREPANCIES.md) |
| **S06** | [prepare_eia_production.py](prepare_eia_production.py) parses original ZIP JSONL and produces deterministic [series](processed/eia_crude_production_series_all.csv.gz) and [all observations](processed/eia_crude_production_observations_all.csv.gz) with source row, month/year, original exact token and SHA FK; **double byte-identical whole-source replay** in [green CI #45143958056](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45143958056). Source fixture regressions also passed in [S09 CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223) |
| **S07** | [SQL schema 020](../../database/schema/020_eia_opec_crude_production.sql) created `wds.oil_production_series` and `wds.oil_production` with immutable source SHA FK and source/series/date keys, loaded 522 original series and **117,527** original source cells into ephemeral **real SQL Server 2022** |
| **S08** | Every original SQL row/value/missing marker compared to processed original-source records; [view 021](../../database/schema/021_eia_opec_crude_production_view.sql) verified **696** same-frequency-period EIA OPEC/World source matches, second full import inserted **0** rows, intentional original-source numeric-text alteration detected and transaction rolled back |
| **S09** | Full-source [SQL Server GitHub Actions #45144469223 successful](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223), original ZIP/normalization/QA/SQL evidence and audit scripts versioned; methodology, provenance, source limitations, catalog, README and ER documented |

## Executed SQL model and assumptions

- `wds.data_sources` and `wds.source_snapshots` maintain the original `FUEL_MARKET__OPEC_PRODUCTION` research source ID and original **EIA** publication URL; immutable 2026-11-23 `INTL.zip` fingerprint is authoritative.
- `wds.oil_production_series`: exact EIA series ID/frequency/geography code **and original geography expression**, source original series names/units/coverage/update time/source line.
- `wds.oil_production`: all actual annual/monthly source cells including `--`; exact original source period and numeric literal, derived `DECIMAL(38,18)` rate nullable, source SHA, original JSONL line + cell index.
- `wds.v_eia_opec_world_production`: EIA-provided `OPEC`/ `WORL` aggregate join at identical periods, derived share only when both source values are positive/valid. Original EIA aggregate is **not** recomputed by modern member countries.
- **No production SQL Server deployment**: the only proven SQL read/write was in disposable **GitHub Actions SQL Server 2022**. Historic OPEC's *own* report series or quota data are not loaded.

## Interpretation and versioning restrictions

The OPEC designation is a **topic/dimension** in this dataset but the estimates and product definition belong to **EIA**. Users must not interpret the source's inclusion of lease condensates as identical to OPEC crude-only secondary-source volumes or quota targets; separate original evidence would be needed. Observation dates do not establish each value's original first-publication timestamp. Do not claim causal policy effects merely because OPEC-related production covaries with Brent.

Whenever EIA replaces its continually updated `INTL.zip`, preserve a new immutable version rather than overwriting the certified 2026-11-23 source, diff every original source series/date/value and rerun S03–S09.

## Exact reproduction

```bash
python -m unittest discover -s 01-data-collection/fuel-market/opec-production -p 'test_*.py' -v
python 01-data-collection/fuel-market/opec-production/prepare_eia_production.py
python 01-data-collection/fuel-market/opec-production/load_eia_production_sqlserver.py
# Requires authorized WDS_DB_* SQL Server database + ODBC 18, pyodbc:
python 01-data-collection/fuel-market/opec-production/load_eia_production_sqlserver.py --apply
python 01-data-collection/fuel-market/opec-production/load_eia_production_sqlserver.py --check
```
