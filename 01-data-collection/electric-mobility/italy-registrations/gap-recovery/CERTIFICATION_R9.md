# Additive S09 — UNRAE R9 press CO2, market and fleet data (2026-11-30)

**PASS for 484 selected domestic source positions.** [Original S09](../CERTIFICATION.md) · [R8](CERTIFICATION_R8.md) · [Extraction](R9_PRESS_CO2_MARKET_20261130.md) · [Contract](recovery_20261130/r9_contract.json) · [SQL proof](recovery_20261130/r9/sql_integration_evidence.json) · [Review](recovery_20261130/r9/s09_review.json).

Owner tested [cefc3bc](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/cefc3bc81e14282a5235b23ea42230011bd2d9b8) on SQL Server 2022 Developer 16.0.4325.4. Independent reviewer verified 12 remote artifact SHA-256/size/Git identities, unchanged frozen contract, four local handoff script hashes and compilation, ZIP CRC, R3 local archive SHA-256 and 31 member hashes. Two fresh local normalizations with PyMuPDF 1.26.7 reproduced all three frozen export hashes; offline validator rejected 11 mutations. Owner freshly retrieved the pinned Release. Reviewer did not repeat network retrieval or SQL independently.

| Scope | Rows | Repeat inserts |
| --- | ---: | ---: |
| Domestic through R7 | 60,311 | 0 |
| Domestic R9 addition | 484 | 0 |
| Comparative R8 | 255 | 0 |
| Combined | 61,050 | 0 |
| Report snapshots (each provenance table) | 215 | 0 |

22 load groups: exact readback twice, zero repeat inserts. Lineage 60,795 domestic + 255 comparative; four new contributing snapshots. 27 R9 technical aggregates, 43 revision flags, two R9 negative mutations, full prior regression PASS. 464 original view rows, 40 Ember/80 MASE pairs, 40 MIT/51 R6/211 R7/48 R8 aggregate checks, 047 applied twice. No R9 schema change; 035/036/047 unchanged. No permanent database or fresh full baseline PDF normalization.

## Scope and semantics

Four previously unused archived PDFs, seven pages, 14 blocks; all 484 numeric positions. 190 arithmetic checks, 147 within tolerance and 43 documented cross-vintage count differences; keep original values, no imputation. Separate 2024 headline and method-UNRAE denominator, distinct stock and registrations, overlapping subtotals and estimated fleet flagged. Technical aggregates are not scientific totals. Only selected native tokens extracted; raster and narrative content remains unselected.

## Reproduction

From a clean checkout, obtain [pinned R3 Release archive](recovery_20261130/r3/github_review_archive_manifest.json), verify SHA-256, install dataset requirements and PyMuPDF 1.26.7. From dataset folder:

```sh
python gap-recovery/normalize_unrae_r9.py --archive <review.zip> --out <new-directory>
python gap-recovery/validate_unrae_r9.py --data <new-directory>
python gap-recovery/run_unrae_r9_sql.py --data <new-directory>
```

Linux Docker and ODBC 18 required for SQL; use --preflight-only for prior data and schema preflight. Prior exports are in Git; historical wrapper retained for audit rather than current-main installation.

## Open

223 acquired PDFs / 3,719 pages, 215 contributing identities; eight unused PDFs (seven Books and one finance report), 18 quantitative image-only panels, nine missing historical monthly observations, 21 publication hints, 25 unknown publication dates, remaining unselected tables/narratives, full baseline replay and integrated build/restore.
