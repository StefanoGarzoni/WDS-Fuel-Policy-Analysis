# Implementation roadmap

**2026-12-11: Analytical OPT01–OPT09 and final delivery PASS within certified scope. Full incomplete; fresh-container/cross-host and source rebuild not certified.** Phase 1 source certification and previous SQL tests are reused, not relabeled as new profile certification.

| Gate | Deliverable / acceptance |
| --- | --- |
| OPT01 | Freeze dual-profile contract, current source pins, document rationale, literature matrix and recovery strategy |
| OPT02 | New ER/data dictionary, actual numbered SQL migrations, analytical grain/keys/units, profile capability registry, exact QA/lineage contracts |
| OPT03 | Implement shared asset retrieval and resumable quarter engine, profile-specific Python runners, deterministic Parquet packaging, bulk SQL integration, fixtures |
| OPT04 | Actual 2019 Q1 benchmark on fixed PC and laptop; raw-to-aggregate count/sum/distribution reconciliation, ISO boundary and missingness cases; choose worker settings |
| OPT05 | Run disjoint quarter jobs; combine and certify all 47 pairs, cross-quarter weeks and all analytical grain outputs; no double counting |
| OPT06 | Integrate remaining C4/C5 using exact existing load routes; validate all 42 active datasets, both profiles' declared capabilities and full non-MIMIT scope |
| OPT07 | Exact aggregate equivalence against full/scoped references, regression joins, schema, constraints, query benchmarks, repeat-zero and failure/restart tests |
| OPT08 | Root Python entry point, pinned dependencies, manual setup, GUI/Python guides, profile backup manifests, publish verified chunks only |
| OPT09 | Independent clean-clone download and actual restore for each profile; verify schema, census, lineage, profile, query access and docs; close only validated deliverables |

Full implementation can reuse existing DB02 and B03 checkpoint path. Preserve live run/cache/volume; no destructive migration or reset. Analytical can be delivered first; Full may remain implementation-ready but not certified until actual build and independent restore pass. Distinguish design, implementation, run and release status.
 
The first owner gate is [2019Q1 pilot](analytical/PILOT_2019Q1.md). Final territory/brand mappings, cross-quarter weekly merge, SQL load and independent restore remain open.

Revised OPT03/04: fixed PC only, run MIMIT pilot first and five-flow HICP lossless packer next. OPT06 must test 083 SQL bulk loading and filtered expansion before activation; Full uses 080. [Decision and review](OPTIMIZATION_REVIEW_20261209.md).

2026-12-09 owner terminal OPT04: MIMIT and five HICP flows PASS, evidence ZIP reported but not supplied for independent byte review. OPT05 global runner candidate committed; owner fixture and cumulative execution pending. The prior 2019Q1 pilot is reused only after exact artifact, source and boundary readback. All 47 source-label partitions and global weekly reconciliation required before SQL; province/brand/fuel mapping inventory remains a downstream gate.

## Analytical final acceptance (closed)

[PASS_ANALYTICAL_DELIVERY](analytical/DELIVERY_FINAL.md). Reader test and promotion passed in 6.95 s; original final ZIP archived in Git; final private Release contains 16 assets. Phase 3 aggregate research can begin. Earlier dated engineering notes are historical checkpoints, not current blockers. Full and untested deployment variants remain explicit open items.

## Deferred repository maintenance — Actions artifact cleanup (TODO)

**Deferred by owner on 2026-12-09.** Start only after the fixed-PC analytical build has completed and the global analytical database is ready, validated and usable. Not a blocker for OPT05–OPT09 or Phase 3 readiness; do not interrupt the current local run. Owner confirmed Actions disabled and zero-dollar budget configured.

Read-only audit on 2026-12-09: 933 unexpired Actions artifacts, 7,020,154,404 bytes total; 51 MIMIT registry S06 artifacts account for 6,994,700,212 bytes (99.64%). Of these, 47 from certified run 45156535165 account for 6,474,202,072 bytes; four earlier artifacts account for 520,498,140 bytes. Remaining 882 artifacts (25,454,192 bytes) should be retained for now. All 47 registry originals were matched to Release asset metadata (ID, name, size, SHA-256) against frozen M4 pins; original source bytes were not redownloaded in this audit. Certified normalizers and normalized SHA pins are retained in Git. S06 workflow artifact contents include normalized CSV, QA JSON and anomaly ledger.

- [ ] Refresh artifact inventory and dependency audit after database readiness; confirm which historical QA and anomaly ledgers must be archived, including differences in earlier runs.
- [ ] Preserve and independently verify required evidence and its provenance before deleting any redundant artifact; never delete Release assets or source certificates. Preserve the small remaining artifacts unless separately reviewed.
- [ ] Prepare a pinned, dry-run-first, explicitly authorized local gh/PowerShell cleanup procedure with exact artifact IDs and hash receipts; connector has no Actions artifact DELETE operation. No deletion performed during audit.
- [ ] Verify remaining inventory and billing/storage after authorized cleanup; distinguish current physical bytes from accumulated monthly usage.

2026-12-09 OPT05 owner terminal: all 47 quarters and three globally reconciled grains PASS, 19,592,220 aggregate rows. See [terminal review](analytical/evidence/opt05_owner_terminal_20261209.json). OPT06A coordinated restore and MIMIT SQL load candidate committed. Reuses original B03E2 checkpoint under independent analytical database name; no Full candidate mutation. Input ZIP and all file digests checked locally before SQL; one command processes all partition loads with transactional receipts and exact pre/post-commit SQL readback. HICP and remaining C4/C5, geographic/brand mapping and final verification remain subsequent gates. No SQL runtime success claimed.

2026-12-09 OPT06A owner terminal PASS: actual separate checkpoint restore, 182/182 partitions, 19,592,220 aggregate rows and global conservation. ZIP SHA reported, independently opening the actual ZIP deferred to next local gate. OPT06B coordinated C4/C5 candidate implemented: exact remote C4 staging, numbered migrations, packed HICP, 25 remaining native scopes, documents/oil, MASE replay and four C5 sources. Do not rerun MIMIT or touch Full. Runtime still pending; semantic mappings and final acceptance remain separate.

2026-12-10 OPT06B R1 evidence independently reviewed (ZIP CRC/SHA and nested OPT06A/global evidence PASS). All 14 migrations and 30 statistical scopes PASS, 47,522,741 numeric and 27,360,381 missing positions; elapsed 1952.472 s. R1 stops in document scoped staging due to ODBC array binding truncation (1422 bytes vs 510-byte buffer). R2 reuses exact staged assets and SQL statistical receipts, replaces variable-width ODBC array transport for documents/oil and MASE with bounded JSON row batches, preserves exact comparisons and repeat-zero checks. Offline helper fixtures PASS; real SQL long-Unicode/NULL/decimal roundtrip gate required before proceeding. No reset or rerun of MIMIT or accepted scopes. C4 docs/oil, MASE and C5 remain open.

2026-12-10 OPT06B R2 owner log: JSON SQL fixture PASS, 30 scopes reused, documents/oil repeat-zero PASS, MASE exact readback/repeat-zero/rollback PASS. C5 generation stops on missing tracked EU XHTML, before C5 SQL. R3 C5-only continuation reconstructs the exact 307 referenced originals from frozen Git and SHA checks, generates all six pinned SQL loaders before writing, verifies 46 prior live receipts and C4/MIMIT census, then completes C5. R2 ZIP hash reported; actual byte review deferred to local R3 gate. No C4 reload or schema changes.

2026-12-10 OPT06B R3 independently reviewed: exact ZIP SHA/recursive CRC, prior R2 report identity, six C5 loaders, 141 checks PASS, repeat PASS. R3 empty physical census is invalid; the likely padded CHAR(2) enumeration defect is addressed by [OPT07A](analytical/OPT07_ACCEPTANCE.md). No repeated imports; OPT07A live census/source and partition reconciliation pending. OPT07B semantic mapping and cross-source acceptance, OPT08 delivery and OPT09 independent restore remain open.


2026-12-11 OPT07A first execution: evidence ZIP SHA-256 `bcea9933f4748c18f696eb690b87f7c6639a5d53cab5120df4de069bf05b8f9c`, CRC PASS. R3 evidence/inventory PASS; ODBC 08001/TCP 10054 at initial connect after 4.895 s. No SQL validation or persistent writes. R2 adds bounded master/target readiness retries for transient connection SQLSTATEs, verifies pinned SQL version/edition and ONLINE target, records sanitized container State and retry history, never restarts/recreates/restores the instance. Existing helper may start a stopped owned container before SQL initialization finishes. This is a plausible cause, not confirmed. Real readiness and live census remain pending.


**2026-12-11 OPT07A R2 PASS:** verified evidence archive, 107 tables, 43,069,215 physical rows, 70 views, 23 inline table-valued functions, 124 foreign keys; 52 OPT06B receipts and 182 MIMIT partitions reported PASS. OPT07B read-only core semantic/cross-source regression candidate implemented; runtime pending. See [current gate](analytical/OPT07B_SEMANTICS.md). Final delivery and Full certification remain open.


**2026-12-11 OPT07B runtime PASS:** 42 dataset routes, exact live inventories, 564 national / 11,796 regional monthly groups, 287,541,095 comparable MIMIT observations, 336 unique smoke-panel rows over 84 months. Independent ZIP SHA/CRC and eight additive-statistic CSV reconciliation PASS. Core semantic gate accepted within documented limits; OPT08A backup candidate implemented, runtime pending. See [backup gate](analytical/OPT08A_BACKUP.md). Final release and independent restore remain open; Full not certified.


2026-12-11 OPT08A R1: owner evidence SHA-256 `909da8a553326abf2606fdcb81a225938a5acd22b24bc3114b13320b8a1df483`, ZIP CRC PASS; SQL readiness and pre-backup reconciliation passed. Stopped at capacity check after 12.606 s because Docker command helper was referenced on the wrong module (`load_mimit_analytical.cmd` does not exist). `owned_backup_scratch=null`: backup not started. R2 dispatches every Docker command through the pinned `build_integrated_a.cmd` helper, injects it into capacity check and adds a capacity/dispatch fixture; existing validated database and all acceptance checks remain unchanged. Runtime backup still pending.


**2026-12-11 OPT08A R2 PASS:** verified evidence and manifest; 5,335,990,272-byte backup, ten chunks, 138.315 seconds, 107 tables / 43,069,215 rows. Root setup and private prerelease upload/independent restore candidates implemented, runtime pending. See [delivery gate](analytical/OPT08B_DELIVERY.md). Full/rebuild remain uncertified; final release not yet promoted.

2026-12-11 OPT08B publication and OPT09 actual restore PASS: clean sparse clone, 15 original assets all independently downloaded by owner runner, 5,335,990,272 bytes, 975.701 s, same SQL instance/distinct database. Independent review confirms exact prior schema, source and physical census, three semantic CSV hashes, 15 remote asset metadata pins. [OPT09 acceptance](analytical/OPT09_RESTORE.md). Final reader smoke test + OPT09 ZIP archival + private Release promotion pending; Full/source rebuild and fresh-container test not certified. Deferred Actions artifact cleanup remains a separate TODO; no deletion performed.

2026-12-11 final delivery PASS: exact ZIP SHA/CRC verified; SELECT and actual UPDATE denial PASS; final Release verified live. No additional analytical runtime gate required. Full/source rebuild/fresh-container remain outside accepted scope. Deferred read-only artifact inventory refresh can now be undertaken separately; no artifact deletion authorized or performed.
