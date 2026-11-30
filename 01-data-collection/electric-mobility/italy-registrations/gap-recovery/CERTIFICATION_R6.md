# Additive S09 — UNRAE R6 fuel demand, mileage and CO2 (2026-11-30)

**PASS for 176 selected native positions; further recovery open.** [Original S09](../CERTIFICATION.md) · [R5](CERTIFICATION_R5.md) · [Extraction](R6_FUEL_DEMAND_MILEAGE_CO2_20261130.md) · [Frozen contract](recovery_20261130/r6_contract.json) · [SQL evidence](recovery_20261130/r6/sql_integration_evidence.json) · [Independent review](recovery_20261130/r6/s09_review.json).

Owner tested [5d2201d](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/5d2201dd8a1527a2939fc87ec84990a8dfab5fbb) on SQL Server 2022 Developer 16.0.4325.4. Reviewer verified all 11 manifest entries (actual remote bytes SHA-256, Git blob and size), local handoff CRC and three compiled script hashes, both original Release asset digests, and remote CSV census/unique keys. Prior R6 extraction review recorded two original-archive deterministic replays; owner freshly downloaded the exact R3 archive and regenerated all three pinned exports. This review did not independently redownload/replay the entire R3 archive or rerun SQL.

| Group | Base | R3 | R4 | R5 | R6 | Combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Snapshots (each provenance table) | 199 | 7 | 5 | 0 | 0 | 211 |
| Observations | 50,755 | 930 | 1,635 | 5,198 | 176 | 58,694 |

Exact readback twice and zero repeat inserts across all 15 load groups; 58,694 lineage rows; negative count rollback; 464 original view rows, 40 Ember and 80 MASE pairs; 40 MIT aggregates, total 131,921; 51 R6 grouped technical aggregates. No new DDL, no persistent database. Baseline uses certified export hashes, not fresh full PDF normalization.

## Scope

114 fuel demand positions, 48 mileage positions, nine annual fuel-per-car positions, five historical CO2 values. All 176 numeric, 176 unique cell IDs and physical coordinates; nine existing PDFs, 13 pages, 14 blocks, zero new snapshots. 34 printed rounding comparisons and 15 revision groups recorded. Provider, estimation and protocol distinctions remain explicit; do not treat technical aggregate checksums as scientific measures.

## Reproduction

From a clean checkout, retrieve the [pinned R3 Release archive](recovery_20261130/r3/github_review_archive_manifest.json) and baseline normalized exports from the [private archive manifest](../processed/github_archive_manifest.json). Verify all pinned hashes. Use Python 3.11+, PyMuPDF 1.26.7, dataset requirements, Linux Docker and ODBC 18.

```sh
python gap-recovery/normalize_unrae_r6.py --archive <review.zip> --out <new-directory>
python gap-recovery/run_unrae_r6_sql.py --data <new-directory>
```

Run from the dataset folder; prior R3–R5 exports are in Git. Add --preflight-only to skip real SQL. The historical owner wrapper is retained for audit, not a current-main installer.

## Remaining scope

[Baseline textless disposition](TEXTLESS_BASE_REVIEW_20261130.md): 15/15 reviewed; 14 white pages and one cover, no new quantitative data. Other 28 textless pages screened by topic only. 223 acquired PDFs / 3,719 pages, 211 contributors, 12 unused PDFs, nine historical observation gaps, 21 publication hints and 25 unknown contributing dates remain open. Further unselected tables, full baseline PDF replay and unified build/backup/restore are pending.
