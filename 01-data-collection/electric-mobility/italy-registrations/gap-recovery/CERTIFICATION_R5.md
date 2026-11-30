# Additive S09 — UNRAE R5 province/brand, vehicle fuel and CO2 (2026-11-30)

**PASS for 28 selected table/series blocks on 26 pages; remaining recovery open.** [Original S09](../CERTIFICATION.md) · [R3](CERTIFICATION_R3.md) · [R4](CERTIFICATION_R4.md) · [Extraction](R5_PROVINCE_VEHICLE_CO2_EXTRACTION_20261130.md) · [Contract](recovery_20261130/r5_contract.json) · [SQL evidence](recovery_20261130/r5/sql_integration_evidence.json) · [Review](recovery_20261130/r5/s09_review.json).

Owner tested [81e0195](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/81e0195f5535fa0c6c9024f20e1c36dc64696b98) on real SQL Server 2022 Developer 16.0.4325.4. Independent reviewer verified 11/11 candidate paths, sizes, SHA-256 and Git blob identities; historical handoff ZIP CRC and three script byte matches; three DDL hashes and MASE input hash. [Fresh owner Release retrieval](recovery_20261130/r5/fresh_release_retrieval.json): asset 812472192, 89,050,817 bytes, exact SHA-256. Reviewer obtained the exact same archive as an attachment, verified CRC and all 31 member hashes, regenerated both prior snapshot files to their frozen hashes, and executed the SHA-256-matching R5 normalizer twice with PyMuPDF 1.26.7. All three exports matched the frozen contract and remote byte hashes on both runs. Imported R3 helper definitions were reproduced verbatim; full R3 script was not rerun. Reviewer did not independently download the private Release or re-execute SQL. [Intermediate review](recovery_20261130/r5/independent_review_checkpoint.json) retains the prior pending state for audit.

| Group | Original | R3 | R4 | R5 | Combined |
| --- | ---: | ---: | ---: | ---: | ---: |
| Source snapshots | 199 | 7 | 5 | 0 | 211 |
| Report snapshots | 199 | 7 | 5 | 0 | 211 |
| Observations | 50,755 | 930 | 1,635 | 5,198 | 58,518 |

Every field verified twice, zero repeat inserts for all 12 load groups, 58,518 lineage matches, negative count rollback, full regression of 464 monthly EV view rows, 40 Ember and 80 MASE pairs PASS. 40 MIT SQL aggregates and national total 131,921 PASS. Baseline uses exact certified CSV hashes, not fresh full PDF normalization. Same 035/036 and provenance tables; no new DDL or persistent database.

## Scope and reconciliation

4,320 MIT owner-residence/brand positions (107 provinces plus national row, 40 columns), 432 commercial fuel, 360 industrial fuel, 86 printed CO2 values. Nine existing contributor PDFs, no new snapshot. 4,781 numeric, 412 blank, five dash. Combined states: 56,884 numeric, 1,159 blank, 474 dash, one source error. All 437 share/change checks within printed rounding; 185 sums zero present-value residual, 120 partial. 80 revision groups retained; no imputation, protocol harmonization or inferred BEV counts. MIT 108 row and 40 column sums independently recomputed from CSV.

## Remaining recovery and replay

223 acquired PDFs / 3,719 pages, 211 contributors, 12 unused PDFs; 25 unknown contributing publication dates, nine historical observation months, 21 unresolved publication hints. 43 original textless pages: 28 screened by topic only, 15 need base archive bytes. Further unselected tables remain open. No claim of exhaustive coverage. Full baseline PDF replay and integrated build/backup/restore pending.

From dataset folder in a clean checkout, retrieve the [pinned R3 Release archive](recovery_20261130/r3/github_review_archive_manifest.json), verify hash, then run:

```sh
python gap-recovery/normalize_unrae_r5.py --archive <review.zip> --r3-snapshots gap-recovery/recovery_20261130/r3/unrae_r3_snapshots.csv --r4-snapshots gap-recovery/recovery_20261130/r4/unrae_r4_snapshots.csv --out <new-directory>
python gap-recovery/run_unrae_r5_sql.py --data <new-directory>
```

Python 3.11+, PyMuPDF 1.26.7, ODBC18, Linux Docker and baseline normalized exports from the [private archive manifest](../processed/github_archive_manifest.json) are required. Add `--preflight-only` to skip SQL. Historical wrapper retained for audit; do not rerun it against current main.
