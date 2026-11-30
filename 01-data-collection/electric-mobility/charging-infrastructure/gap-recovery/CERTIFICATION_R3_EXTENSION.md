# Additive S09 — EAFO R3 selected native sources (2026-11-30)

**PASS for the five selected documents; remaining EAFO recovery open.** [Base certificate](../CERTIFICATION.md) · [R3 handoff](HANDOFF_REVIEW_20261130_R3.md) · [R4/extraction](R4_AND_EXTRACTION_20261130.md) · [Frozen contract](recovery_20261130/extension_contract.json) · [Artifact manifest](recovery_20261130/extension/artifact_manifest.json) · [SQL evidence](recovery_20261130/extension/sql_integration_evidence.json) · [Review](recovery_20261130/extension/s09_review.json).

Owner real SQL Server 2022 Developer 16.0.4325.4, tested [candidate 005f967](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/005f967b851251323668635d48584bc8ed62ba61) based on [951bcad](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/951bcad2b2ee82f7ed26394876ed5de5a4d27d22). Independent reviewer regenerated all three exports from exact original R3/R4 ZIPs and matched SHA-256 and Git blobs; nine local file identities and all 12 remote manifest path/blob/length identities matched. Owner replayed R1/R2 to both original export hashes. Reviewer did not independently execute SQL.

| Group | Base | Added | Combined | Second loads |
| --- | ---: | ---: | ---: | ---: |
| EAFO snapshots | 436 | 5 | 441 | 0 |
| Documents | 470 | 5 | 475 | 0 |
| Infrastructure | 10,527 | 1,514 | 12,041 | 0 |
| Companion | 1,056 | 4,327 | 5,383 | 0 |
| Total observations | 11,583 | 5,841 | 17,424 | 0 |

[046](../../../database/schema/046_eafo_companion_precision.sql) applied twice; companion value widened to decimal(38,20), native share bound enforced and invalid share mutation rejected/rolled back. All fields verified twice; old 952 quarterly view rows and full contents unchanged. Workbook SQL aggregation matched preflight. No new table. 1,113 source fractions avoid old decimal(20,4) rounding. New native 5,570 numeric positions and 271 absent shares remain in separate physical source vintages.

## Reconciliation and partial coverage

[Comparison evidence](recovery_20261130/extension/comparison.json): annual class sums (2020–2025) agree with old Q4 totals in 143/153 comparable country-years; ten nonzero residuals retained (+1 Czech Republic 2021, Estonia 2021/22, Greece 2020/22, Latvia 2023, Luxembourg 2023; +7 Luxembourg 2021, +2 Luxembourg 2022, +31 Romania 2023). Eight workbook country-years have a numeric sum of published classes and NULL old Q4 total (Cyprus 2020–22; Malta 2020–24). Do not equate absent class rows with zero or overwrite old totals. Q1 2024 published points match 32/32 comparable prior quarterly totals; Malta has 101 published points vs NULL old total. These are nine distinct quarter-reference gaps with alternative source evidence, not repaired base rows. All 66 printed ratio checks passed; 27 inline target values still differ from the fleet-workbook formula. Actual power and target values are distinct and source-reported.

## Remaining work

25 historical CSV URLs unresolved; 53 R4 jobs remain (52 unattempted, one stopped), two fresh 404s documented. Further direct acquisition suspended after repeated 429. Other acquired HTML/chart/prose and webinar PDF still need offline extraction and relevance inventory. No closure of the entire EAFO recovery, no inferred monthly history, no persistent database. All new originals/code/export/proof are in Git; independent fresh retrieval of new artifacts remains part of final audit.

## Replay

From a clean checkout, with Python 3.11+, ODBC 18 and Linux Docker, run `python gap-recovery/run_eafo_extension_sql.py --repo <repo-root> --out <new-output-directory> --ddl ../../database/schema/046_eafo_companion_precision.sql` from the dataset directory. Add `--preflight-only` to omit Docker. Frozen source ZIPs are under raw/; historical handoff pins earlier base and is archival.
