# Additive S09 — UNRAE R11 Credit & Mobility press claims (2026-12-01)

**PASS for 26 selected native prose claims.** [Original S09](../CERTIFICATION.md) · [R10](CERTIFICATION_R10.md) · [Extraction](R11_CREDIT_MOBILITY_PRESS_20261201.md) · [Contract](recovery_20261130/r11_contract.json) · [SQL proof](recovery_20261130/r11/sql_integration_evidence.json) · [Review](recovery_20261130/r11/s09_review.json).

Owner tested [ea08f90](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/ea08f90de666b4f37cb8538ea122d9ac27afd834) on SQL Server 2022 Developer 16.0.4325.4. Independent reviewer recomputed all 12 remote artifact SHA-256/size/Git identities, verified frozen contract, four local handoff member hashes and compilation, ZIP CRC, and original R3 archive SHA-256. Two fresh local PyMuPDF 1.26.7 replays validated the 31-member archive inventory and reproduced all three frozen exports. Validator rejected 15 semantic and three hash mutations per replay. Owner freshly retrieved the pinned Release; reviewer did not repeat network retrieval or SQL independently.

| Scope | Rows | Repeat inserts |
| --- | ---: | ---: |
| Domestic through R10 | 61,073 | 0 |
| Domestic R11 addition | 26 | 0 |
| Comparative R8 | 255 | 0 |
| Combined | 61,354 | 0 |
| Report snapshots (each provenance table) | 223 | 0 |

28 load groups: exact readback twice, zero repeat inserts. Lineage 61,099 domestic + 255 comparative. 13 R11 technical aggregate checks, 26 native-claim flags, two contextual negative signs, two uncertain denominators, three Jan–Nov flags, two negative SQL constraints, full prior regression PASS. 464 original view rows, 40 Ember/80 MASE pairs, 40 MIT/51 R6/211 R7/48 R8/27 R9/51 R10 grouped checks, 047 applied twice. No R11 schema change; 035/036/047 unchanged. No permanent database or fresh full baseline PDF normalization.

## Scope

One archived press PDF (publication 2026-02-19), two selected pages, 10 new-car, 13 used-car and three commercial claims. Distinguish requests from grants, registrations and transfers; pp vs percent, period, denominator and rounded precision flags retained. No microdata, causal inference or full-report observations.

## Reproduction

From a clean checkout, obtain [pinned R3 Release archive](recovery_20261130/r3/github_review_archive_manifest.json), verify SHA-256 and install dataset requirements/PyMuPDF 1.26.7. From dataset folder:

```sh
python gap-recovery/normalize_unrae_r11.py --archive <review.zip> --out <new-directory>
python gap-recovery/validate_unrae_r11.py --data <new-directory>
python gap-recovery/run_unrae_r11_sql.py --data <new-directory>
```

Linux Docker and ODBC 18 required for SQL; --preflight-only for preflight. Prior exports and dependency scripts in Git. Historical wrapper is an audit artifact, not a current-main installer.

## Separate acquisition and remaining scope

All 223 previously acquired PDF identities / 3,719 pages now contribute, not exhaustive extraction. The linked 41-page report is additional. Owner optional retrieval from both official hosts reached the combined identity/page-census check and was rejected; exact failed subcondition unknown, no PDF bytes retained or new snapshot. [Status](recovery_20261130/r11/full_report_acquisition_status.json). Acquire unchanged original for review before extraction. 18 quantitative image-only panels, nine historical monthly gaps, 21 publication hints, 25 unknown publication dates, remaining content, full baseline replay and integrated build/restore remain open.
