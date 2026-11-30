# Additive S09 — UNRAE R7 regional CO2 and emission bands (2026-11-30)

**PASS for 1,617 selected physical positions.** [Original S09](../CERTIFICATION.md) · [R6](CERTIFICATION_R6.md) · [Extraction](R7_REGIONAL_CO2_BANDS_20261130.md) · [Contract](recovery_20261130/r7_contract.json) · [SQL proof](recovery_20261130/r7/sql_integration_evidence.json) · [Review](recovery_20261130/r7/s09_review.json).

Owner tested [d939c58](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/d939c58f53e3f9099250d204973941b6ca43ccc2) on SQL Server 2022 Developer 16.0.4325.4. Independent reviewer recomputed all 11 remote artifact SHA-256 values, sizes and Git identities, verified handoff CRC and three script hashes/compilation, replayed the pinned normalizer twice from the exact seven-PDF review transport (six selected original PDF members), and matched all three frozen export hashes. The owner freshly retrieved the base Release; reviewer did not independently redownload the full base Release or rerun SQL. The supplementary R3 archive attached for the next round matches its Release digest and all 31 manifest member hashes.

| Group | Base | R3 | R4 | R5 | R6 | R7 | Combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Snapshots (each provenance table) | 199 | 7 | 5 | 0 | 0 | 0 | 211 |
| Observations | 50,755 | 930 | 1,635 | 5,198 | 176 | 1,617 | 60,311 |

18 load groups: exact readback twice, zero repeat inserts. 60,311 lineage rows, negative count rollback, unchanged 464 monthly view rows, 40 Ember/80 MASE pairs, 40 MIT/51 R6/211 R7 grouped technical aggregates. No new DDL or persistent database. Baseline uses certified export pins, not full PDF replay.

## Scope

1,197 regional positions and 420 emission-band positions, 1,616 numeric plus one printed blank, six reused PDFs. 240 revision groups; 179 same-label share and 30 count/subtotal checks. Preserve the 2020 printed count/share band mismatch, separate explicit WLTP and unspecified protocol, do not impute blanks or treat grouped aggregates as scientific measures.

## Replay

From dataset folder in a clean checkout, obtain pinned base Release via [manifest](../processed/github_archive_manifest.json), verify SHA-256, use Python 3.11+, PyMuPDF 1.26.7, dataset requirements, Linux Docker and ODBC 18:

```sh
python gap-recovery/normalize_unrae_r7.py --archive <base.zip> --out <new-directory>
python gap-recovery/run_unrae_r7_sql.py --data <new-directory>
```

Add --preflight-only to skip real SQL. Prior frozen exports in Git; historical wrapper retained for audit rather than current-main installation.

## Open

223 acquired PDFs / 3,719 pages, 211 contributors, 12 unused PDFs, nine historical observation gaps, 21 publication hints, 25 unknown contributing dates, 28 topic-screened textless pages and unselected quantitative material. Foreign geography requires separate schema review. Full baseline replay and unified build/backup/restore pending.
