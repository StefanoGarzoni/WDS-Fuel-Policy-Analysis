# Eurostat household electricity prices

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready** for the full acquired Eurostat `nrg_pc_204` snapshot dated 2026-11-26. [Certificate](CERTIFICATION.md) · [Discrepancies](DISCREPANCIES.md).

## Source and scope

[Official dataset](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) · [Unfiltered original TSV API](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_pc_204?format=TSV&compressed=true) · [Methodology](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm).

| Property | Verified scope |
| --- | --- |
| Period | 1985-S1–2026-S1; 77 published period columns |
| Geography | 43 original codes, including aggregates |
| Series | 3,105 distinct keys |
| Cells | 239,085: 83,925 numeric + 155,160 missing |
| Dimensions | Frequency, SIEC product, consumption band, unit, tax, currency, geography, semester |
| Source ID | `ELECTRIC_MOBILITY__ELECTRICITY_PRICES` |
| SQL | `wds.electricity_prices` + `wds.v_household_electricity_eur_kwh`; real SQL Server 2022 verified |

All available original snapshot cells retained. Historical standard-consumer tariffs are not interchangeable with modern bands. Household prices are a domestic charging-cost proxy, not actual EV/public charging tariffs. No first-publication timestamps available.

## Artifacts

| File | Purpose |
| --- | --- |
| [raw snapshot](raw/nrg_pc_204_2026-11-26.tsv.gz) | Immutable owner-acquired provider file |
| [normalized CSV](processed/electricity_prices_all.csv.gz) | Full original cell census, source coordinates, exact flags and nullable value |
| [source QA](processed/source_quality.json) | Coverage, dimensions, counts and hashes |
| [SQL evidence](processed/sql_integration_evidence.json) / [review](processed/s09_review.json) | Actual execution and independent reconciliation |
| [prepare_electricity.py](prepare_electricity.py) | Deterministic normalization and replay |
| [run_electricity_sql_local.py](run_electricity_sql_local.py) | Disposable SQL Server integration and MASE join test |
| [DDL 030](../../database/schema/030_electricity_prices.sql) / [view 031](../../database/schema/031_electricity_prices_view.sql) | Canonical schema; byte-identical tested local copies [table](electricity_prices.sql) and [view](electricity_prices_view.sql) retained for reproduction |

## SQL and analytical use

PK: source ID, snapshot SHA, full original series dimensions and period; unique original cell coordinates. Snapshot FK to `wds.source_snapshots`. Keep currency (EUR/NAC/PPS), tax basis, consumption band and vintage explicit. The modern view contains 7,805 numeric EUR/kWh tax-inclusive facts from 2007-S2, no historical code conversion.

Real SQL verified all 239,085 fields/rows and 444 retrospective MASE month-to-semester comparisons (certified MASE CSV loaded to a temporary table). No forecasting-time availability inferred; no permanent database.

Reproduce from repository root:
```powershell
python 01-data-collection/electric-mobility/electricity-prices/prepare_electricity.py
python 01-data-collection/electric-mobility/electricity-prices/run_electricity_sql_local.py
```
SQL test requires Linux Docker, ODBC 18 and pyodbc; it creates and removes an isolated SQL Server 2022 Developer container. See [ER](../../database/ER.md) and [source registry](../../database/source_catalog.csv).

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 1/1 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.

**Post-S09 P01–P04:** [audit and consolidated acquisition](gap-recovery/POST_S09_REVIEW_20261202.md). 900/900 modern EUR target observations across IT/DE/FR/ES in 2019-S1–2026-S1; 40 earlier Italian gaps only. Official historical review and three complementary price/component datasets targeted; no new data or DDL yet.

**Post-S09 S06 candidate:** [complementary normalization](gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md). Three datasets, 554,883 new physical cells / 240,378 numeric; household refresh unchanged. Historical annex recovery and cumulative SQL pending.

**Final post-S09 candidate:** [cumulative review](gap-recovery/FINAL_CANDIDATE_20261202.md). Two historical annexes acquired; 688,683 new source cells (297,612 numeric), 927,768 cumulative physical positions including vintages. 056/057 candidate only; final SQL and publication pending. Household S09 unchanged.

**Current certified scope:** [post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md), 927,768 physical source positions / 381,537 numeric / six snapshots. Baseline remains unchanged; 056/057 certified for additive sources. Source overlap must not be double counted.
