# ACI Italian vehicle fleet

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready (2026-11-27), defined stock scope.** [Certificate](CERTIFICATION.md) · [SQL evidence](processed/sql_integration_evidence.json) · [QA](NORMALIZATION_REVIEW.md) · [Recovery](gap-recovery/README.md).

| Source | Scope |
| --- | --- |
| [Autoritratto](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/) | Owner stock 2002–2025; user basis 2025 separate; category/fuel, geography, Euro, age, model and technical matrices |
| [Annuario](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/annuario-statistico/) | 20 chapter-3 workbooks, 2007–2026, regional historical fuel observations from 1990 |
| [Open Data](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | Alternative ODS editions 2019–2025; source-native, not additional independent facts |
| Historical ACI | 45 observation years 1921–2011, two sheets; national totals continuous 1978–2025 via overlap; national fuel notes from 1995 |
| ISTAT comparison | Tax-paid vehicles 1926–1984, different definition, separate source ID; no imputation of missing PRA stock |

## Normalized outputs and grain

| Layer | Count / grain |
| --- | --- |
| `aci_source_rows.csv.gz` | 4,194,257 physical rows, 26,801,148 populated/formula cells, 3,969 sheets, 124 workbooks |
| `aci_matrix_rows.csv.gz` | 3,135,931 source-native matrix rows, 15,576,021 positions, 11,338,211 numeric; 2,405 sheets |
| `aci_vehicle_fleet_final.csv` | 30,485 typed core positions (29,927 ACI + 558 ISTAT); 28,978 nonnegative numeric; one negative flagged |
| `aci_sheets.csv` / `aci_snapshots_final.csv` | 3,969 sheet metadata rows / 63 original attachment snapshots |

Source-native matrices preserve coordinates, count headers, context, exact tokens, nullable counts and row residuals. Only the selected core facts have explicitly mapped statistical dimensions. All layers overlap; never add them together. ODS and XLS/XLSX are alternative vintages. No silent zero, territory harmonization or electric/hybrid split. See [discrepancies](DISCREPANCIES.md).

## Reproducibility and SQL

[Acquisition](acquire_aci.py), [source review](ACQUISITION_REVIEW.md), [frozen hashes](processed/sql_candidate_manifest.json), [normalization review](NORMALIZATION_REVIEW.md). Original ZIPs and full exports are available in private GitHub paths and indexed Releases; preserve bytes and attribution. ACI metadata CC BY 3.0 and Open Data CC BY 4.0, historical/third-party rights reviewed separately. Seven-part frozen delivery verified and reassembled independently; complete scripts and QA versioned here. Retrieve the three originals and the five frozen exports from the GitHub artifact manifest; [hash manifest](processed/sql_candidate_manifest.json) identifies their exact bytes.

[037](../../database/schema/037_aci_vehicle_fleet.sql) / [038](../../database/schema/038_aci_vehicle_fleet_views.sql), [ER](../../database/ER.md), [source catalog](../../database/source_catalog.csv). Reuse generic `wds.vehicle_fleet` and shared provenance; separate ACI source archive and count-matrix layer. Stock at 31 December, not new registrations or road use. Observation and edition years retained; verified publication dates not available for this corpus, retrospective use only. Real SQL Server 2022 integration passed for all six load tables; no permanent DB deployment.

Acquired flow-support files, non-stock international tables, interactive OPV export, image-only 2005 note and additional semantic mappings are outside the current normalized stock scope; no exhaustive claim for all acquired attachments. Earlier source gaps remain documented.

## Replay and loading

- [replay_aci.py](replay_aci.py): Linux Python 3.11+, xlrd 2.0.2, libarchive.so.13; `python replay_aci.py --archives <base.zip> <historical.zip> <early.zip> --out <new-directory>` from this folder. Original archive names and order matter. Produces `<new-directory>/data`; exact frozen export hash check. Full second original extraction not run; use the retained frozen exports for the tested loading path.
- [stage_aci_sql_runner.py](stage_aci_sql_runner.py): `python stage_aci_sql_runner.py --out <new-runner-directory>`. Recreates the exact tested assets from Git, including CRLF on 001 if necessary (verified hash only, no canonical SQL changes).
- [run_aci_sql_local.py](run_aci_sql_local.py): `python <new-runner-directory>/run_aci_sql_local.py --data <data-directory> --archives <base.zip> <historical.zip> <early.zip> --evidence <new-proof.json>`; Docker Linux, ODBC 18 and pyodbc required. `--preflight-only` skips SQL. The real test creates and removes its own SQL Server 2022 container. See [review](processed/s09_review.json).

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 8/8 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.

Historical delivery package inventory: [R3 recovery evidence](../archive_recovery_checkpoint.json) records 11 names / seven distinct ZIP hashes. Originals and five frozen exports already published; all seven distinct historical delivery packages uploaded and freshly downloaded with SHA-256 and ZIP CRC checks; [ordered part manifest](processed/historical_delivery_manifest.json).

**Post-S09 P01–P04:** [bounded stock/turnover review](gap-recovery/POST_S09_REVIEW_20261202.md). Frozen stock scope unchanged; targeted annual deregistration and Auto-Trend acquisition, direct owner audit pending. No new data/DDL certified.

**ACI post-S09 S06 candidate:** [turnover final candidate](gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md). 49 original objects verified, 409 selected sheets, local provisional 87,110 typed counts including 9,250 Auto-Trend positions; actual SQL and final reader census pending. Baseline S09 unchanged.

**Current certified additive scope:** [post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md). 93,031 typed counts, 28,197 native rows, 49 snapshots; stock baseline unchanged. 25 complete monthly series Jan 2000–Oct 2026.

**Persistent integration (2026-12-05):** [B03E2 streaming candidate](../../database/B03E2_INTEGRATED_LOAD_20261205.md). Pinned stock and turnover exports and original lineage; guarded batch transactions and verified B03E1 backup. Real integrated SQL and full original extraction replay pending.
