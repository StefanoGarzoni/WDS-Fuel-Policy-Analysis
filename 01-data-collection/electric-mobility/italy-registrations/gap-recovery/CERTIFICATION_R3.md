# Additive S09 — UNRAE selected R3 native tables (2026-11-30)

**PASS for 11 selected complementary tables. Remaining recovery open.** [Original S09](../CERTIFICATION.md) · [Extraction review](R3_HANDOFF_AND_EXTRACTION_20261130.md) · [Frozen contract](recovery_20261130/r3_contract.json) · [SQL proof](recovery_20261130/r3/sql_integration_evidence.json) · [Independent review](recovery_20261130/r3/s09_review.json).

Tested owner candidate [cd98068](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/cd98068189ab3bd1ea8efd093d3a66a3856f109b), based on [b642496](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/b6424969eaf72a4483098dc67b9486aae1a4af00). Real SQL Server 2022 Developer 16.0.4325.4. Reviewer independently reran R3 normalization after owner test: all three export SHA-256 and Git blob identities match. Seven local artifact identities and 11 remote manifest path/blob/size matches; historical handoff ZIP CRC PASS. The 89,050,817-byte [review archive](recovery_20261130/r3/github_review_archive_manifest.json) matches GitHub Release asset 812472192 and server SHA-256, as well as the locally supplied original. Fresh independent Release download remains pending final audit.

| Source-scoped group | Baseline | Added | Combined | Second inserts |
| --- | ---: | ---: | ---: | ---: |
| Source snapshots | 199 | 7 | 206 | 0 |
| Report snapshots | 199 | 7 | 206 | 0 |
| Observations | 50,755 | 930 | 51,685 | 0 |

Exact field readback twice for both loads; lineage 51,685; negative count rollback PASS; 464 original monthly view rows unchanged in full; 40 Ember comparisons and 80 MASE pairs unchanged. [035](../../../database/schema/035_unrae_registration_observations.sql) / [036](../../../database/schema/036_unrae_registration_views.sql) unchanged. No new table or migration. Baseline loaded from exact previously certified export hashes, not freshly re-extracted from all 199 PDF originals. Reviewer did not re-execute real SQL. No persistent database.

## Scope and limitations

930 physical positions: 928 numeric, two blank; seven source PDFs, 11 tables. Combined states 50,469 numeric, 469 dash, 746 blank, one source error. Annual/Q1 fuel shares, 2010–2012 annual counts, 2022–2025 channel/fuel mix and auto-registration counts/shares. Annual/Q1 figures do not establish monthly fuel counts. 17/32 Pocket comparisons differ beyond printed rounding; all 179 auto-registration share checks pass; 13 category sum checks pass (11 complete, two with absent hydrogen count); 53 revision groups retained. Distinct channel denominators and parent/subcategory roles retained. Five Book publication dates verified; both Pocket dates unknown, bringing combined unknown publication dates to 24 (22 original + 2 new).

223 acquired PDFs / 3,719 pages, 206 contributing PDFs. 17 original complementary PDF identities still unused; additional unselected pages and 43 original textless pages require review. Nine monthly gaps and 21 publication hints remain open. Do not infer dates, split rounded shares into counts, or claim exhaustive extraction. [Dataset discrepancies](../DISCREPANCIES.md).

## GitHub-only replay

Use clean checkout and the [Release manifest](recovery_20261130/r3/github_review_archive_manifest.json) to retrieve exact review ZIP with authenticated gh; verify SHA-256. From dataset directory: `python gap-recovery/normalize_unrae_r3.py --archive <review.zip> --out <new-directory>`, then `python gap-recovery/run_unrae_r3_sql.py --data <new-directory>`. PyMuPDF 1.26.7, Python 3.11+, ODBC18 and Linux Docker; `--preflight-only` skips SQL. Base CSVs are pinned in Git. The historical wrapper is archived, not a current-main command.
