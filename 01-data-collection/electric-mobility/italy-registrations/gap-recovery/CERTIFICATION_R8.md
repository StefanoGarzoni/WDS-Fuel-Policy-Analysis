# Additive S09 — UNRAE R8 European market comparison (2026-11-30)

**PASS for 255 selected comparative positions.** [Original S09](../CERTIFICATION.md) · [R7](CERTIFICATION_R7.md) · [Extraction](R8_EUROPEAN_MARKET_20261130.md) · [Contract](recovery_20261130/r8_contract.json) · [SQL proof](recovery_20261130/r8/sql_integration_evidence.json) · [Independent review](recovery_20261130/r8/s09_review.json).

Owner tested [3d02c74](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/3d02c741fc8e718ce3f3032a4ed21c087e9e2473) on SQL Server 2022 Developer 16.0.4325.4. Reviewer independently recomputed all 14 remote artifact SHA-256/size/Git identities and matched the frozen contract. The original R3 archive attached in the previous round matches Release 812472192 (SHA-256, CRC, 31/31 manifest members). Handoff CRC and all six member hashes (five Python scripts plus 047) verified; scripts compile. Two fresh local normalization/profile replays using PyMuPDF 1.26.7 reproduce all three export hashes byte-for-byte. Owner freshly retrieved the exact private Release; reviewer did not repeat the network download or run SQL independently.

| Scope | Rows | Repeat inserts |
| --- | ---: | ---: |
| Domestic 035 (base + R3–R7) | 60,311 | 0 |
| Comparative 047 | 255 | 0 |
| Combined | 60,566 | 0 |
| Report snapshots (each provenance table) | 211 | 0 |

19 load groups, exact readback twice; 60,566 lineage rows across both fact tables. 047 applied twice, 48 R8 technical aggregates, five negative mutations and trusted FK/CHECK constraints PASS. Domestic 464-row view, 40 Ember/80 MASE pairs, 40 MIT/51 R6/211 R7 grouped checks and rollback unchanged. No persistent database or full baseline PDF replay; 035/036 unchanged.

## Semantics

240 country positions (48 each IT/DE/FR/ES/GB) and 15 four-market comparator positions (NULL geo; not EU). Nine reused report snapshots, 17 pages, no new originals. 255 native positions; 80 reconciliation/range checks, 76 within tolerance, four cross-edition CO2 discrepancies and four repeated total labels preserved. No invented exact counts, correction, country assignment to aggregates or protocol inference. Technical aggregate checksums are not scientific measures.

## Reproduction

From a clean checkout, retrieve the [pinned R3 Release](recovery_20261130/r3/github_review_archive_manifest.json) via gh, verify SHA-256, use Python 3.11+, PyMuPDF 1.26.7 and dataset requirements. From dataset folder:

```sh
python gap-recovery/normalize_unrae_r8.py --archive <review.zip> --out <new-directory>
python gap-recovery/profile_unrae_r8_residual.py --archive <review.zip> --out <new-directory>/unrae_r8_residual_review.json
python gap-recovery/test_unrae_r8_offline.py --data <new-directory>
python gap-recovery/run_unrae_r8_sql.py --data <new-directory>
```

Linux Docker and ODBC 18 required for real SQL; add --preflight-only to SQL runner for preflight only. Prior exports in Git, [047 canonical migration](../../../database/schema/047_unrae_european_market_observations.sql) and historical wrapper retained. The wrapper is frozen for the candidate base, not a current-main installer.

## Open

223 acquired PDFs / 3,719 pages, 211 contributing identities; 12 unused PDFs / 453 pages, 18 quantitative image-only panels among 28 topic-reviewed pages, nine missing monthly powertrain observations, 21 publication hints, 25 unverified publication dates and further tables remain open. Next: structured December 2024 infographic and older quantitative panels. Full baseline PDF replay and unified build/backup/restore pending.
