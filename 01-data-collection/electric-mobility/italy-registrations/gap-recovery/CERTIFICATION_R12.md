# Additive S09 — UNRAE R12 historical quantitative textless panels (2026-12-01)

**PASS for 334 selected printed positions (frozen manual transcription).** [Original S09](../CERTIFICATION.md) · [R11](CERTIFICATION_R11.md) · [Extraction](R12_HISTORICAL_TEXTLESS_PANELS_20261201.md) · [Contract](recovery_20261130/r12_contract.json) · [SQL proof](recovery_20261130/r12/sql_integration_evidence.json) · [Review](recovery_20261130/r12/s09_review.json).

Owner tested [f076498](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/f07649810cc761fb99353e505141f2d4dc888d36) on SQL Server 2022 Developer 16.0.4325.4. Reviewer verified all 12 remote artifact SHA-256/size/Git identities, unchanged frozen contract and Release digest, plus two local frozen-transcription replays with all three export hashes matching. The 17 negative offline tests passed. Replay verifies image identity and reproducibility of frozen labels, not independent pixel interpretation. SQL was run by owner; no independent SQL rerun or full baseline PDF normalization.

| Scope | Rows | Repeat inserts |
| --- | ---: | ---: |
| Domestic through R11 | 61,099 | 0 |
| Domestic R12 addition | 334 | 0 |
| Comparative R8 | 255 | 0 |
| Combined | 61,688 | 0 |
| Report snapshots (each provenance table) | 223 | 0 |

31 load groups: exact readback twice, zero repeat inserts. Lineage 61,433 domestic + 255 comparative. 28 R12 technical aggregate checks, 334 manual and 334 variant flags, 50 Jan–Sep and 16 provisional flags, two negative SQL constraints and full prior regression PASS. 464 original view rows, 40 Ember/80 MASE pairs, 40 MIT/51 R6/211 R7/48 R8/27 R9/51 R10/13 R11 grouped checks. No R12 schema change or permanent database; 035/036/047 unchanged.

## Scope

All 18 previously inventoried quantitative textless panels represented by 334 selected printed positions (167 per identical-image PDF variant); no independent samples inferred. 94 arithmetic/rank checks pass. Two existing R10 report snapshots reused. Preserve partial rankings, stock/flow, provisional and partial-year scope, subsets, source units and Assofin funded-flow distinction from Experian requests.

## Reproduction

Obtain [pinned R3 Release archive](recovery_20261130/r3/github_review_archive_manifest.json), verify SHA-256, install requirements/PyMuPDF 1.26.7. From dataset folder:

```sh
python gap-recovery/normalize_unrae_r12.py --archive <review.zip> --out <new-directory>
python gap-recovery/validate_unrae_r12.py --data <new-directory>
python gap-recovery/run_unrae_r12_sql.py --data <new-directory>
```

Linux Docker/ODBC 18 for SQL. Previous exports and scripts in Git. Historical wrapper retained for audit rather than current-main installation.

## Open

223 acquired certified contributing identities / 3,719 pages, not exhaustive content coverage. Other native/raster material, nine missing monthly observations, 21 publication hints, 25 unverified dates, full baseline replay and integrated build/restore pending. Separate full credit report owner quarantine ready, 41 pages, native title check false. [Acquisition status](recovery_20261130/r12/full_report_acquisition_status.json). Independent review and archive pending; not included in R12.
