# Additive S09 — UNRAE R4 regional and CO2/channel tables (2026-11-30)

**PASS for 11 selected tables; remaining recovery open.** [Original S09](../CERTIFICATION.md) · [R3 S09](CERTIFICATION_R3.md) · [Extraction](R4_REGIONAL_CO2_EXTRACTION_20261130.md) · [Contract](recovery_20261130/r4_contract.json) · [SQL evidence](recovery_20261130/r4/sql_integration_evidence.json) · [Review](recovery_20261130/r4/s09_review.json).

Owner tested [d4bf5c5](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/d4bf5c5c2e288a08654a3f0c4873b45dac048063) on real SQL Server 2022 Developer 16.0.4325.4. Independent reviewer regenerated R3 and R4 from exact locally supplied original review archive using PyMuPDF 1.26.7. All three R4 export SHA-256 and Git blob identities match; three scripts and historical handoff ZIP also match, CRC PASS. All 11 manifest path/blob/size entries verified against candidate tree. [Fresh owner Release retrieval](recovery_20261130/r4/fresh_release_retrieval.json): asset 812472192, 89,050,817 bytes, exact SHA-256; no dependence on local owner copy. Reviewer did not independently download the private Release or re-execute SQL.

| Group | Original | R3 | R4 | Combined |
| --- | ---: | ---: | ---: | ---: |
| Source snapshots | 199 | 7 | 5 | 211 |
| Report snapshots | 199 | 7 | 5 | 211 |
| Observations | 50,755 | 930 | 1,635 | 53,320 |

Every field verified twice, zero second inserts for every group, 53,320 lineage matches, negative count rollback, full regression of 464 monthly EV view rows, 40 Ember and 80 MASE pairs PASS. Baseline uses exact certified CSV hashes, not fresh full PDF normalization. Same 035/036 and provenance tables; no new DDL or persistent database.

## Scope and reconciliation

1,239 all-fuel regional positions (eight tables, 2018–2025) and 396 CO2/channel positions (three tables, October and Jan–Oct 2026). Nine contributing PDFs, four already R3 snapshots, five new. 1,634 numeric and one original blank. Combined states: 52,103 numeric, 469 dash, 747 blank, one source error. All 719 percentage/change checks within rounding; 69 sum checks zero residual of present values, three with missing input (not proof of zero). 124 regional count revision groups preserved; two 2019 variants share regional printed values, not identical document bytes. National-market region labels are not residence or regional EV counts. CO2 overlapping subtotal and unavailable WLTP band retained; no BEV inference from zero-emission band. Original blank NBT count remains NULL.

## Remaining recovery and replay

223 acquired PDFs / 3,719 pages, 211 contributors, 12 unused PDFs; 25 unknown contributing publication dates (24 prior + one R4). Nine historic observation months and 21 publication hints unchanged; 43 original textless pages and additional unselected tables remain open. No claim of exhaustive recovery. Full baseline PDF replay and complete integrated build/backup/restore pending.

From dataset folder in clean checkout, retrieve archive using [R3 Release manifest](recovery_20261130/r3/github_review_archive_manifest.json), verify hash, then run `python gap-recovery/normalize_unrae_r4.py --archive <review.zip> --r3-snapshots gap-recovery/recovery_20261130/r3/unrae_r3_snapshots.csv --out <new-directory>` and `python gap-recovery/run_unrae_r4_sql.py --data <new-directory>`. Python 3.11+, PyMuPDF 1.26.7, ODBC18, Linux Docker; add `--preflight-only` to skip SQL. Historical wrapper retained for audit.
