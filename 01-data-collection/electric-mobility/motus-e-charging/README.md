# Motus-E territorial charging reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S06 · Frozen normalized candidate (2026-11-29); real SQL and S09 review pending.** [Acquisition](ACQUISITION_REVIEW.md) · [Profile](PROFILE_REVIEW.md) · [Normalization](NORMALIZATION_REVIEW.md) · [Gaps](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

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

[Candidate manifest](processed/sql_candidate_manifest.json) pins both originals, five CSV exports, pipeline scripts and DDL. Two complete local replays byte-identical and frozen preflight PASS. Handoff ZIP SHA-256 `db74556d612909a0c2b90cd3182526117fa5f30040b8f124e7573860fb415dec` (156,691 bytes) contains the reviewed pipeline, QA and exports. New scripts/QA will enter the candidate branch through the owner real-SQL handoff; this main checkpoint stores the contract and DDL, not a real SQL proof. Replay Python 3.13 reviewer, beautifulsoup4 4.14.3 and PyMuPDF 1.26.7; Windows replay not yet tested. SQL runner uses Python 3.11+, pyodbc, ODBC 18 and Linux Docker; no persistent DB.

## Limits

All original files retained; scope is selected quantitative tables/figures and mapped workbook/HTML positions, not a full transcription of every page, province table, figure or prose statistic. Paid 2023 full report and paid XLS excluded. Two known 404 links remain (alternate first report acquired, 2030 forecast not acquired). Ambiguous early dates, 30 undated HTML positions, source revisions, rounded shares, unmatched counts and partial territorial coverage flagged; no inferred values. Originals and complete exports local, no blanket redistribution permission.
