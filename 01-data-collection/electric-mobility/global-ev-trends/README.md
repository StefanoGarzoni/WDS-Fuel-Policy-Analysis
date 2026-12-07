# IEA Global EV Trends

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready (defined 2026 trend and legacy annex scope).** [Certificate](CERTIFICATION.md).

## Scope

[Global EV Data Explorer](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer) · [2026 workbook](https://www.iea.org/data-and-statistics/data-product/global-ev-outlook-2026) · [Report](https://www.iea.org/reports/global-ev-outlook-2026).

| Layer | Coverage |
| --- | --- |
| 2026 CSV (history + two scenarios) | 52,800 physical rows; 26,793 trend rows |
| 2026 workbook v2 (2026-05-26) | 49,375 physical rows; 26,793 trend rows |
| 2016 report, tables 6–13 | 1,584 cells, 858 numeric, 2005–2015 |
| 2020 report, annex A.1–A.15 | 5,115 cells, 2,757 numeric, 2005–2019 |
| Verified SQL scope | 6 snapshots; 60,285 native positions (57,201 numeric, 3,084 blank) |
| Canonical 2026 workbook view | 26,778 distinct keys (25,517 historical, 640 STEPS, 621 CPS) |

Price-only parameters (26,007 CSV / 22,582 workbook rows) retained in shared GitHub originals and now independently certified under the [affordability source ID](../vehicle-affordability/CERTIFICATION.md); Policy Explorer PDF retained for Category 2, not a trend fact. Workbook example/pivot sheets are not additional observations. Historical oil displacement, electricity demand and battery deployment include estimates; historical category is not proof of direct measurement. Projection scenarios only 2035 in acquired edition.

## Pipeline and SQL

- [Acquisition](acquire_iea_global_ev.py), [recovery](recover_iea_global_ev.py), [normalizer](normalize_iea.py), [PDF annex parser](extract_legacy.py), [analytical QA](qa_iea.py), [local SQL test](run_iea_sql_local.py).
- Source ID `ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS`; additive [DDL 043](../../database/schema/043_iea_ev_observations.sql) `wds.iea_ev_observations`. Key `(source_id, source_snapshot_sha256, locator)` with native row/column/page/table coordinates. Exact DECIMAL(38,23) and source token; legacy printed units and vintages separate; workbook aggregate label checked against its formula lookup. Shared provenance 001 reused; no incompatible insertion into Ember/ACI tables.
- `v_iea_ev_2026_canonical` deduplicates only identical workbook rows within snapshot; `v_iea_ev_historical` excludes five out-of-range shares; `v_iea_ev_projections` keeps scenarios apart; `v_iea_ev_legacy` retains numeric legacy cells with source edition/units. Never sum source formats, aggregate and component geographies, or vintages. For each projection/model-based measure retain source-defined scenario and methodology.
- [Manifest](processed/sql_candidate_manifest.json) · [Summary QA](processed/qa_summary.json) · [SQL evidence](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json) · [Discrepancies](DISCREPANCIES.md). Full originals, exports and detailed QA stay local; keep both ZIPs, XLSX and Policy Explorer unchanged. IEA license applicability differs by product/third-party inputs; no blanket redistribution asserted.

## Replay

Python 3.11, PyMuPDF 1.26.7, Docker Linux, SQL Server 2022 Developer, ODBC 18 and pyodbc. From this directory (adjust paths):

```powershell
python normalize_iea.py --inputs "$HOME\Downloads" --output "$HOME\Downloads\WDS_IEA_REPLAY"
python qa_iea.py "$HOME\Downloads\WDS_IEA_REPLAY"
python run_iea_sql_local.py --data "$HOME\Downloads\WDS_IEA_REPLAY" --contract processed/sql_candidate_manifest.json --preflight-only
```

The real runner additionally requires `--repo`, `--ddl`, `--evidence`; it creates and removes a disposable SQL Server. Comparisons use frozen previously certified Eurostat/EAFO/Motus/Ember reference evidence, not simultaneous full-source load. No inferred first-publication timestamps or permanent deployment. Historical chart/body values outside the two complete statistical annexes, other annual editions and separate monthly 2026 products are not certified by this scope.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 10/10 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.
Historical staging wrapper: [archived code](replay/history/run_handoff.ps1), retained for audit only; do not run on current main.

**Joint regression (2026-11-30):** [045](../../database/schema/045_iea_affordability.sql) explicitly isolates the trend canonical and legacy views when sharing 043 with affordability. All four original trend views matched full contents before/after the new 48,589 annual rows; counts 26,778 / 25,512 / 1,261 / 3,615 unchanged. [Joint SQL evidence](../vehicle-affordability/processed/sql_integration_evidence.json).

**Post-S09 P01–P04:** [review and consolidated acquisition](gap-recovery/POST_S09_REVIEW_20261202.md). Existing S09 unchanged; targeted legacy editions, 2025 workbook, 2026 H1 update, relevant chart data and baseline full census pending.

**First batch verified; P05 partial:** [review](gap-recovery/FIRST_BATCH_REVIEW_20261202.md). 16,436 2025 workbook rows, 9,835 native annex cells from 2017–2019, 52 chart pages, two exact replays. Final acquisition frontier and SQL pending.

**Cumulative P05 candidate:** [review](gap-recovery/CUMULATIVE_CANDIDATE_20261202.md), 35,051 new source-native positions, 176 snapshots, 168 charts; two exact replays and coordinate audit PASS. Both old IEA scopes remain unchanged; proposed 065, real SQL, archive publication pending.

**Current post-S09 status: P07 closed (selected scope).** [Certificate](gap-recovery/CERTIFICATION_POST_S09.md). 35,051 new native positions, 95,336 total trend positions, 176 additional snapshots, 065 certified; joint 043/045 regression PASS. Three private assets verified. Earlier candidate statuses below/above are historical.

**Persistent integration (2026-12-05):** B03E1 PASS, baseline and 065 supplement replayed exactly and loaded with affordability on the same persistent database. [Evidence review](../../database/b03e1_review_20261205.json). Final B04–B06 remain open.
