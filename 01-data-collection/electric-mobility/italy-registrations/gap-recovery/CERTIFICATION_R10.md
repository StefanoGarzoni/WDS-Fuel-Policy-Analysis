# Additive S09 — UNRAE R10 historical printed EV/hybrid chart labels (2026-12-01)

**PASS for 278 selected positions, frozen manual transcription scope.** [Original S09](../CERTIFICATION.md) · [R9](CERTIFICATION_R9.md) · [Extraction](R10_HISTORICAL_RASTER_EV_HYBRID_20261130.md) · [Contract](recovery_20261130/r10_contract.json) · [SQL proof](recovery_20261130/r10/sql_integration_evidence.json) · [Review](recovery_20261130/r10/s09_review.json).

Owner tested [a32a70a](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/a32a70a6666472d1e5f1614c385590762771d676) on SQL Server 2022 Developer 16.0.4325.4. Independent reviewer verified 12 remote artifact SHA-256/size/Git identities, unchanged frozen contract, four local handoff script hashes and compilation, ZIP CRC, original R3 archive SHA-256 and 31 member hashes. Two fresh local replays with PyMuPDF 1.26.7 reproduced all three frozen export hashes; offline validator rejected 13 validation and three hash mutations. Replay verifies original image identity and reproduces frozen printed-label transcription, **not an independent pixel interpretation**. Owner freshly retrieved the pinned Release; reviewer did not repeat network retrieval or SQL independently.

| Scope | Rows | Repeat inserts |
| --- | ---: | ---: |
| Domestic through R9 | 60,795 | 0 |
| Domestic R10 addition | 278 | 0 |
| Comparative R8 | 255 | 0 |
| Combined | 61,328 | 0 |
| Report snapshots (each provenance table) | 222 | 0 |

25 load groups: exact readback twice, zero repeat inserts. Lineage 61,073 domestic + 255 comparative; seven new contributing snapshots. 51 R10 technical aggregates, 278 visual flags, 38 identical-variant flags, one arithmetic-discrepancy flag, two R10 negative constraints and full prior regression PASS. 464 original view rows, 40 Ember/80 MASE pairs, 40 MIT/51 R6/211 R7/48 R8/27 R9 grouped checks, 047 applied twice. No R10 schema change; 035/036/047 unchanged. No permanent database or fresh full baseline PDF normalization.

## Scope and semantics

Seven previously unused archived Books; 14 chart regions, 2010–2018, 278 printed numeric positions. Manual visual labels only, no OCR or bar-height estimation. Chart-region bbox, logical metric/year coordinates, literal historic electric/hybrid categories and subset counts. 84 arithmetic checks, 83 pass and one retained discrepancy. 21 cross-edition differing groups, 38 identical 2013 chart-variant positions (not independent evidence), ten omitted grid values. No imputation. Technical aggregates are not scientific totals. The 18 previously inventoried quantitative textless panels are separate and remain open.

## Reproduction

From a clean checkout, obtain [pinned R3 Release archive](recovery_20261130/r3/github_review_archive_manifest.json), verify SHA-256, install dataset requirements and PyMuPDF 1.26.7. From dataset folder:

```sh
python gap-recovery/normalize_unrae_r10.py --archive <review.zip> --out <new-directory>
python gap-recovery/validate_unrae_r10.py --data <new-directory>
python gap-recovery/run_unrae_r10_sql.py --data <new-directory>
```

Linux Docker and ODBC 18 required for SQL; use --preflight-only for prior data and schema preflight. Prior exports and dependency scripts in Git; historical wrapper retained for audit rather than current-main installation.

## Open

223 acquired PDFs / 3,719 pages, 222 contributing identities; one unused Experian/UNRAE finance report, 18 quantitative image-only panels, nine missing historical monthly observations, 21 publication hints, 25 unknown publication dates, remaining unselected tables/narratives, full baseline replay and integrated build/restore. Contributing identity coverage is not content coverage.
