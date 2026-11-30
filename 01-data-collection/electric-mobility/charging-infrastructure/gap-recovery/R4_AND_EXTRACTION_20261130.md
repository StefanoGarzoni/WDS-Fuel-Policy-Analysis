# EAFO R4 and native extension extraction — 2026-11-30

**Historical extraction checkpoint.** Selected scope subsequently certified: [additive S09](CERTIFICATION_R3_EXTENSION.md). R4 rate-limited; remaining offline extraction open. [R3 handoff](HANDOFF_REVIEW_20261130_R3.md) · [Archive manifest](recovery_20261130/r3_r4_archive_manifest.json) · [Candidate contract](recovery_20261130/extension_contract.json).

## R4 attempt review

Original R4 ZIP SHA-256 `0794335872774e8f7501ec876085f2fe50394cd4b910345effa473a55031f622`; CRC passed, sole member manifest.json, no new objects. At 10:12 UTC the fresh Croatia and Cyprus HDV URLs returned 404; Greece returned 429, acquisition stopped. Exact URLs, timestamps, errors, priority and remaining candidates retained in original manifest. 53 candidates remain (52 unattempted and one stopped); all 25 historic missing URLs remain unresolved. No new requests planned in current round. The R3 archive, R4 log, profile, two scripts and exact historical handoff are all pinned in the seven-entry manifest: local SHA-256/Git blob and remote blob/length match 7/7. Independent fresh retrieval remains final audit work.

## Selected extension normalization

| Source | Physical positions | Scope |
| --- | ---: | --- |
| HDV April 2026 workbook | 99 | 33 rows × pools/points/stations |
| AFIR annual workbook | 1,229 | published class counts; missing class rows not zero |
| AF fleet workbook | 4,294 | 2,147 counts + 2,147 native share positions; 271 share cells absent |
| Q1 2024 actual-power HTML table | 165 | 33 × five published fields |
| May 2026 EU tracker chart | 54 | 27 target + 27 actual values; fleet Q1 2026, formula discrepancy retained |
| Total | 5,841 | 5,570 numeric, 271 blank |

Five source documents, 1,514 infrastructure and 4,327 companion positions. XML numeric tokens and physical row/column retained, HTML printed table tokens preserved, inline configuration independently re-parsed from original HTML and matched the captured manifest. Three complete replays produced identical three export files. Exact decimals: 1,113 of 1,876 published numeric fleet-share fractions would differ in current decimal(20,4); candidate migration 046 widens **only** existing `wds.eafo_companion_observations.value` to decimal(38,20), preserves existing keys/checks and adds a share-fraction bound. No new fact table. New document family labels keep the 952-row quarterly view scoped to original CSVs. DDL not yet active.

Compare new annual class sums to prior Q4 totals and Q1 2024 points to prior quarterly view using distinct vintages; absent classes not imputed, no forced agreement. Full regression of all old rows and prior view, exact new fields twice, zero reinserts, precision and mutation rollback required on real SQL Server 2022. Candidate scripts and exports to be retained in GitHub via owner handoff. No additional S09 yet.

## Outstanding scope

Other R3 chart configurations, dated news/prose and webinar PDF not yet fully extracted. Exact original 25 URL gaps and 53 fresh candidates remain documented. No closure of the entire EAFO recovery or equivalence claim. Continue these offline source reviews after the selected extension SQL gate, not new rate-limited requests.
