# Motus-E territorial charging reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready (2026-11-29), selected quantitative scope.** [Certificate](CERTIFICATION.md) · [SQL evidence](processed/sql_integration_evidence.json). [Acquisition](ACQUISITION_REVIEW.md) · [Profile](PROFILE_REVIEW.md) · [Normalization](NORMALIZATION_REVIEW.md) · [Gaps](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

## Scope and outputs

| Source family | Acquired / mapped |
| --- | --- |
| Original archives | 359 references, 326 byte-distinct objects; all 58 R2 URLs recovered |
| Workbooks | 18 occurrences, 12 distinct workbooks, 22 sheets; 1,207 populated/formula cells; 792 mapped positions |
| HTML | 142 articles, 85 charging blocks; 234 summary positions (204 dated, 30 undated) |
| PDFs | 9 documents, 249 pages retained; 345 selected numerical positions, including annual report headlines, 2022 regional map, 2023 public-summary selected regional/city values, 2024/25 regional AC/DC installation/activation and city tables, 2024 power table and selected motorway counts |
| Figures | 127 image occurrences, 101 distinct images; 286 selected explicit numeric positions from early regional tables and 16 national infographic versions; no color-derived estimates |
| Total | 1,657 mapped positions (1,627 numeric, 30 blank); 192 source documents/sections; 326 snapshots |

Reference periods: earliest September 2019; irregular early dates; explicit HTML quarterly labels from September 2020 to September 2026. Full regional workbook coverage May 2020–June 2022 at the available reference months; selected early images, 2022 map and 2024/25 regional tables supplement this. 2023 public summary has only selected printed regional counts. Publication dates not verified for historical blocks; no prospective availability claim.

## SQL

Source ID `ELECTRIC_MOBILITY__MOTUS_E_CHARGING`; reuse [039](../../database/schema/039_charging_infrastructure.sql), extend with [041](../../database/schema/041_motus_workbook_native.sql) for exact workbook values. Canonical decimal(20,4) unchanged; 117 workbook projections flagged where four decimals differ from source. Exact original tokens and decimal(38,20) native mapped values retained; analytical view `wds.v_motus_charging_observations_exact` exposes 1,657 positions. Document key source + snapshot + section; sheet cell, HTML heading/measure, PDF page/section or figure coordinates retained; section-relative coordinates for curated figures. Do not sum vintages, location/station/point counts, installed/active counts or overlapping scope. [ER](../../database/ER.md).

[Candidate manifest](processed/sql_candidate_manifest.json) pins both originals, five CSV exports, pipeline scripts and DDL. Two complete local replays byte-identical and frozen preflight PASS. Handoff ZIP SHA-256 `db74556d612909a0c2b90cd3182526117fa5f30040b8f124e7573860fb415dec` (156,691 bytes) contains the reviewed pipeline, QA and exports. All pipeline scripts and detailed QA now versioned; real SQL Server 2022 collation/load and cross-source tests passed. Independent replay and preflight repeated after owner test. Replay Python 3.13 reviewer, beautifulsoup4 4.14.3 and PyMuPDF 1.26.7; Windows replay not yet tested. SQL runner uses Python 3.11+, pyodbc, ODBC 18 and Linux Docker; no persistent DB.

## Limits

All original files retained; scope is selected quantitative tables/figures and mapped workbook/HTML positions, not a full transcription of every page, province table, figure or prose statistic. Paid 2023 full report and paid XLS excluded. Two known 404 links remain (alternate first report acquired, 2030 forecast not acquired). Ambiguous early dates, 30 undated HTML positions, source revisions, rounded shares, unmatched counts and partial territorial coverage flagged; no inferred values. Originals and complete frozen exports now indexed in the private GitHub repository; no blanket redistribution permission. R3 regenerated the object inventory in POSIX/LF form with exact certified SHA-256.

## Replay and loading

From this directory, install [requirements-replay.txt](requirements-replay.txt) (reviewed on Python 3.13). Run `python normalize_motus.py --archives <R1.zip> <R2.zip> --out <new-data-directory>`. This reproduces the five CSVs and tested `manifest.json` (SHA in [frozen contract](processed/sql_candidate_manifest.json)), including the curated visual transcription. It does not independently re-transcribe images.

For SQL preflight/load, extract the byte-exact EAFO Italian AFIR CSV from the separately certified `WDS_EAFO_RECOVERY_20261127_140923.zip`, member `objects/c0/c088074432fb917063e5751dd4e758cf7d0ed12e463742a7e6ab9bfe2b44632e`, to `<new-data-directory>/eafo_italy_recharging_points_afir.csv`. The runner validates this hash and the canonical Ember raw CSV. Run `python run_motus_sql_local.py --data <new-data-directory> --archives <R1.zip> <R2.zip> --schema ../../database/schema --ember ../ev-registrations/raw/monthly_ev_sales.csv --evidence <new-proof.json>`. Add `--preflight-only` to skip SQL. Use an isolated Linux Docker SQL Server instance; no persistent deployment. Preserve both original ZIPs and the small handoff in durable project storage. [Independent review](processed/s09_review.json).

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 15/15 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.

**Post-S09 recovery:** [P01–P04 checkpoint](gap-recovery/POST_S09_REVIEW_20261201.md). Certified national quarterly counts complete over 2020-09–2026-09; territorial/activation recovery targeted in one 23-source batch (20 already archived, three public leads). No change to S09 or schema before actual review and SQL.

**Post-S09 P05 candidate:** [selected recovery and final SQL handoff](gap-recovery/POST_S09_CANDIDATE_20261201.md). 192 new positions, 49 sections, three new snapshots; real SQL and original archive publication passed. See current certificate below.

**Current certified scope:** [post-S09 additive certificate](gap-recovery/CERTIFICATION_POST_S09.md), 1,849 positions / 329 snapshots / 241 sections. Original baseline preserved. No more marginal recovery before integrated category build.
