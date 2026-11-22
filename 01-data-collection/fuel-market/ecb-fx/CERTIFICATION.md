# ECB EUR/USD — S09 Certification

**Status:** S09 · Analysis Ready for the complete available historical EUR/USD daily ECB reference-rate observations in the retained 2026-11-22 snapshot.

**Official source:** [ECB original complete historical ZIP](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip).  
**Original immutable snapshot:** [ecb_eurofxref_hist_2026-11-22.zip](raw/ecb_eurofxref_hist_2026-11-22.zip)  
**Original ZIP SHA-256:** `e9eb14dc6b891d182675809374bcc34f2afb3418d1142a3e05fa0bd13637804e`  
**Successful complete SQL and raw-data CI:** [GitHub Actions #45055698229](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229)

## Scope — all source-available history, not only the 2019–2025 research window

| Measure | Real original-source verified result |
| --- | --- |
| Requested project floor | 1970-01-01 (where available from each provider) |
| ECB EUR reference fixing begins | **1999-01-04**; no original ECB EUR rates for 1970–1998 |
| Last available date in original snapshot | **2026-11-20** (the most recent business day before the 2026-11-22 acquisition) |
| Original source observations with EUR/USD value | **7,141** |
| CSV normalized and loaded SQL Server rows | **7,141** |
| Distinct original quote months | **335** |
| SQL cross-source MASE monthly/ECB FX joins | **668** source-defined petrol/diesel month observations |
| Idempotent SQL reimport | **0** new rows; 7,141 unchanged |
| Unobserved dates | Preserved as missing, no weekend/holiday interpolation |

Source USD quotes specify **USD per 1 EUR**. Normalized EUR per USD is the deterministic reciprocal calculated with `Decimal`, not a separately observed market quote. The normalized decimal columns are stored at explicit precision without floating-point parsing.

## Verified stages

| Stage | Evidence |
| --- | --- |
| S01–S02 | Variable and dimensions (EUR/USD, daily official ECB reference fixes, all available history), official historical ZIP and study purpose documented |
| S03 | Full ECB original ZIP committed in `raw/` with exact SHA-256; no source rewrite |
| S04 | Genuine CSV member, source headers, dates and unit direction profiled; natural SQL key and schema [010](../../database/schema/010_exchange_rates.sql), monthly view [011](../../database/schema/011_exchange_rates_monthly_view.sql) |
| S05 | Every original USD quote checked for unique source date, valid Decimal value, no future date, source coverage; report [validation_report.json](processed/validation_report.json) |
| S06 | Full-history canonical CSV [ecb_usd_eur_daily_all.csv](processed/ecb_usd_eur_daily_all.csv), including exact source SHA; independent byte-identical reproduction from raw ZIP |
| S07 | Executed source-aware SQL DDL, original snapshot FK, and **7,141 real rows** in SQL Server 2022 ephemeral integration DB |
| S08 | Verified **every SQL row** against source-derived CSV, reimported idempotently, checked **335** monthly aggregates and **668** MASE-FX joins; deliberate SQL corruption detected and rolled back |
| S09 | Synthetic regression tests, source-to-processed replay, SQL contract + FK checks, and [successful end-to-end CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229) |

## Interpretation and certification boundaries

- The project requests data **from 1970 to the acquisition date where the source supports them**. The ECB euro reference series legitimately begins in **1999**, and the latest fixing was **20 November 2026**; there must be no 1970–1998 fabricated EUR/USD records or invented weekend values.
- The existing committed snapshot is a time-stamped version. Later rate publication or revision requires acquiring a *new immutable snapshot*, comparing historical observations, rerunning tests, and recertifying before replacing any canonical facts.
- An ECB reference rate dated *d* is not necessarily available **at the beginning of day d**. For historical forecasts, apply a conservative as-of release-time rule. Monthly aggregated ECB values are not necessarily known before the month closes.
- `wds.v_exchange_rates_monthly` reflects observed daily reference fixes only. This does not assert equal weighting by calendar day, observed intraday FX, or an independent inverse quote.
- The successful database integration is on **ephemeral GitHub Actions SQL Server 2022**. It validates reproducibility and all rows but does not claim a persistent production SQL database was populated.
- Original ZIP is retained in Git and does not get overwritten; original source data and correction records are unmodified.

**Reproduction:** `python 01-data-collection/fuel-market/ecb-fx/prepare_ecb.py`, `python -m unittest discover -s 01-data-collection/fuel-market/ecb-fx -p 'test_*.py' -v`, then `python 01-data-collection/fuel-market/ecb-fx/load_ecb_sqlserver.py --apply` and `--check` with authorized `WDS_DB_*` settings.
