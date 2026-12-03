# EAFO charging infrastructure — S09 certification

**S09 · Analysis Ready (2026-11-29), defined acquired CSV scope.** Retrospective analysis of source-labelled periods only; undated and unresolved-scale records retained for traceability, not time-aligned analysis.

[Dataset](README.md) · [QA](NORMALIZATION_REVIEW.md) · [Gaps](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

## Scope

| Layer | Verified count |
| --- | ---: |
| Infrastructure areas (33 countries + EU27) | 34 |
| Member-state AFIR target pages | 27 |
| Declared CSV URLs acquired | 466/491 |
| CSV occurrences (including four map files) | 470 |
| Distinct original byte hashes | 436 |
| Infrastructure positions | 10,527 |
| Companion positions (separate table) | 1,056 |
| Total positions (8,866 numeric; 2,717 blank) | 11,583 |

Legacy annual 2012–2019; AFIR quarterly 2020 Q1–2026 Q4 (latest partial), annual classes 2020–2026. File coverage is not full numeric coverage: 33 legacy and 44 quarterly blanks, 52 AC and 81 DC annual class blanks. No artificial interpolation, cross-vintage sum or inference of zero.

## Frozen version

| Original archive (local) | SHA-256 |
| --- | --- |
| `WDS_EAFO_20261127_140004.zip` | `3172170c7a9c08052546d7338540e7c17be08ebc9098a7fa4f63f741e5fd0f56` |
| `WDS_EAFO_RECOVERY_20261127_140923.zip` | `c4566b34e3beae72eb6f0b852b2f40edd478a15e54e743094f22d3616cc082e4` |

| Derived export (local) | SHA-256 |
| --- | --- |
| `eafo_documents.csv` | `0acb31d419ba0d9aade8e4797a465f70cbfc7ac36541289eb8de574abeb5ac52` |
| `eafo_observations.csv` | `425558dc2d932242e416c92d68d7f81b4f1a0cc0155635dd6e4a4db2c0af630d` |

[Manifest](processed/sql_candidate_manifest.json) · [Normalizer](normalize_eafo.py) · [SQL runner](run_eafo_sql_local.py). Frozen code/DDL tested at [commit 8c87935](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/8c87935596c3fee7286b13aeba731ad2cbfcc0b6).

## Gates

| Stage | Evidence |
| --- | --- |
| S01–S03 | Official source inventory, two original archives, 666/666 manifest references; recorded 25 missing URLs |
| S04–S05 | Physical readback 11,583/11,583, unique keys; 398/398 complete class checks, 1,790/1,790 QoQ and 206/206 legacy YoY checks; EU27 2019 residual retained |
| S06 | Two original CSV normalization runs byte-identical; owner preflight exact hash match |
| S07 | SQL Server 2022 Developer 16.0.4325.4; all 12,489 rows across four tables, all fields checked twice; second import zero new rows |
| S08 | 952 quarterly view rows, six retrospective Italy Q4/Ember annual BEV flow pairs; negative mutation rejected and rollback passed |
| S09 | [Owner SQL proof](processed/sql_integration_evidence.json) and [independent review](processed/s09_review.json): archive/object/CSV census reverified, Python exact SHA-256, DDL LF/CRLF equivalence verified |

## Limits and reproducibility

- 14 HDV and 11 other-graphs CSVs returned 404 twice; EU aggregate tracker no CSV config. Monthly history and independently verified publication dates unavailable in acquired scope.
- AFIR growth labels conflict with observed quarterly arithmetic; source numbers unchanged. EU27 2019 discrepancy -25,075 points preserved. Target kW scale not reconciled and not actual installed power. Comparison/map dates unresolved.
- Original ZIPs and exports remain local; keep durable copies, no blanket redistribution license asserted. Replay instructions in [README](README.md#reproduce).
- Review relies on owner real SQL execution, not an independent second SQL run. No permanent DB or complete-history claim. Scope is frozen source-labelled observation periods, not prospective release-date alignment.

## Additive R3 extension — 2026-11-30

[Separate additive S09 certificate](gap-recovery/CERTIFICATION_R3_EXTENSION.md): five new documents, 5,841 positions, 17,424 combined EAFO observations; 046 real SQL precision and full quarterly regression PASS. This original CSV certificate remains valid for its own 11,583 positions. Remaining recovery open.

## Selected residual extension — 2026-11-30

[Residual S09](gap-recovery/CERTIFICATION_RESIDUAL.md): 136 additional positions, combined EAFO 17,560. Full real SQL regression PASS; original certificate scope unchanged. [Remaining limitations](gap-recovery/RECOVERY_DISPOSITION_20261130.md).

## Current supplementary disposition — 2026-12-03

17,737 physical positions (12,339 infrastructure, 5,398 companion), 487 documents, 451 snapshots. New HDV workbook (156 positions) and French AC document vintage (21 identical numeric pairs). Quarterly view remains 952. [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md). Integrated B01–B06 pending.
