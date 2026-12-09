# Integrated database reconstruction — implementation checkpoint

**Persistent build checkpoint (2026-12-05):** B03E2 PASS, 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068, 44 source IDs and 1,885 snapshots. [Independent evidence review](b03e2_review_20261205.json). [B03F0 capacity trial](b03f0_review_20261208.json) PASS; [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged. Residual raw replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim. [Database architecture](README.md) · [ER](ER.md) · [Phase contract](../README.md).

## Required release contract

The private project GitHub repository is the authoritative archive. A database release must be reproducible from a clean checkout plus SHA-256-verified Release assets. Neither a local Downloads directory nor prior test containers may be required.

| Gate | Required evidence |
| --- | --- |
| B01 Artifact availability | Exact original and derived inputs, code/dependencies and manifest per dataset, all retrievable from GitHub; explicit source-rights blockers. |
| B02 Schema bootstrap | Ordered canonical migrations on a fresh SQL Server 2022 database; commit, blob and SHA-256 per migration; actual object inventory and trusted constraints. |
| B03 Unified loading | Source-scoped transactional adapters, exact source identities and snapshot metadata; no independent disposable test instance per loader. |
| B04 Integrated validation | All certified source scopes coexist, expected counts and exact readback or proven lossless equivalence, no duplicate natural keys, trusted foreign keys, repeated import inserts zero; real cross-source joins with units/grain/vintages preserved. |
| B05 Backup | SQL Server native full backup WITH CHECKSUM, frozen commit and data manifest, size, SHA-256 and documented chunk order if required; private GitHub Release assets with verified retrieval. |
| B06 Independent restore | Download from GitHub alone, reconstruct backup bytes, RESTORE VERIFYONLY and actual RESTORE into a separate new database; repeat integrity, counts, lineage and analytical checks. |

The first release includes the certified scopes of categories 1 and 3 and only independently verified inputs from the colleague's category 2; missing/uncertified datasets are explicitly listed, not silently omitted. Future category releases extend the same contract. A schema-only build and a backup verification-only run are not complete releases.

## First component

[initialize_schema.py](initialize_schema.py) reads canonical migration bytes directly from a specified Git commit, verifies their Git object hashes, checks contiguous migration order and emits a plan with SHA-256 per migration. Default execution is read-only planning. An explicit `--apply` can initialize a uniquely named new `WDS_build_*` database on SQL Server 2022, using an environment-provided admin connection targeting master. It refuses existing databases; applies migration batches transactionally; checks shared provenance and foreign-key trust. A failed initialization can leave an empty new database for diagnosis; no automatic deletion.

```powershell
python initialize_schema.py --repo <repo> --ref <commit> --evidence <new-plan.json>
```

Schema-only apply is not yet real-SQL tested. The SQLCMD splitter supports the current standalone GO convention, not arbitrary SQLCMD or all T-SQL grammar. Before applying, test the full canonical sequence on disposable SQL Server 2022; check object definitions, CHECK constraints, seed data and migration semantics. Never use this candidate to modify an existing database.

Offline fixture: immutable Git ref independent of working-copy edits, ordered migration and batch counts, rejection of explicit database-switch/repeat/SQLCMD directives and unsafe database names. Python compilation passed. No real database connection attempted.

## Loader adaptation

Existing source runners remain the certification evidence, not necessarily production importers. In particular, IEA, ACI, EAFO, Ember and MIMIT historical local test runners start disposable SQL Server containers and later remove them. Some read back whole tables; the combined database requires source/snapshot-scoped verification and shared source registration, without changing the certified values. MASE monthly and Eurostat oil loaders already expose apply/check paths against configured SQL connections; review their table scope, seed and schema-install behavior before reuse. Evaluate every remaining loader in the same manner.

Do not bypass certified input pins or normalize missing data into zeros. Stream large historical datasets; measure actual disk capacity, transaction-log space, backup compression and row counts rather than estimating them from overlapping views. Existing migrations and source IDs remain canonical. New compatibility changes must be additive, documented in ER/source catalog and regression tested.

## Integration sequence

1. Category 3 frozen archive retrieval PASS (2026-11-30): 145 historical Git files, 58 additional entries, seven ACI delivery packages. [Evidence](../electric-mobility/archive_retrieval_evidence.json). B01 for the final integrated release still requires category 1/2 and subsequent category 3 inputs; full replay is a separate gate.
2. Vehicle Affordability S09 passed with joint 043/045 test (108,874 annual/legacy positions, full trend-view regression); complete category gap recovery and audit the complete artifact inventory and docs. EAFO selected R3 and residual additive S09 passed (046, 17,560 combined observations); the full canonical migration sequence still requires joint schema/bootstrap and data load validation.
3. Merge reviewed bootstrap, adapt and test loaders, run combined build and source reconciliation on owner infrastructure.
4. Publish verified native backup and restore proof. Only then claim a downloadable integrated database.

UNRAE R3 additive S09 verified 51,685 cells / 206 snapshots with unchanged 035/036. Include both baseline and R3 exports in integrated loader; use source/snapshot-scoped validation. Full baseline PDF replay and unified persistent build/backup/restore remain pending.

UNRAE R4 additive S09 verified 53,320 cells / 211 snapshots with unchanged 035/036. Integrated loader must include baseline, R3 and R4 exports, reusing R3 snapshots where appropriate. Full baseline PDF replay and persistent build/backup/restore pending.

UNRAE R5 and R6 additive S09 verified 58,694 cells / 211 snapshots with unchanged 035/036. Integrated adapter must include baseline and R3–R6 exports with reused snapshot keys, preserve native metrics and perform source-scoped double load/readback. [R6 certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R6.md). B01–B06 final release not complete.

UNRAE R7 additive S09 verified 60,311 cells / 211 snapshots; integrated adapter must include baseline and R3–R7 exports. 035/036 unchanged; R7 snapshots reused. [R7 certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R7.md). Full baseline PDF replay and B01–B06 integrated release remain pending.

UNRAE R8 S09: canonical [047](schema/047_unrae_european_market_observations.sql) adds 255 European comparison positions (60,566 total / 211 snapshots). Include European source cells as a separate source-scoped adapter using shared report-snapshot IDs and explicit comparator geography; preserve 035/036 regression. [R8 certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R8.md). Current canonical migrations: 47. B01–B06 still pending.

UNRAE R9 S09: add R9 native press exports and four source/report snapshot records to the existing domestic adapter; 035/036/047 unchanged. Verified 61,050 / 215 across fact tables. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R9.md). 47 migrations; integrated B01–B06 still pending.

UNRAE R10 S09: include R10 printed chart exports and seven source/report snapshots in domestic adapter; 035/036/047 unchanged. Verified 61,328 / 222; preserve chart-region and duplicate-variant semantics. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R10.md). Current 47 migrations, B01–B06 still pending.

UNRAE R11 S09: include 26 exact native credit/market prose claim exports and one source/report snapshot in domestic adapter; 035/036/047 unchanged. Verified 61,354 / 223; preserve market and period scope, denominator and pp semantics. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R11.md). Separate full report acquisition pending. Current 47 migrations, B01–B06 still pending.

UNRAE R12 S09: include 334 panel-label positions in domestic adapter, reusing two R10 snapshots. Verified 61,688 / 223; identical-image variants are not independent samples. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R12.md). 47 migrations unchanged; full report owner quarantine review and integrated B01–B06 still pending.

UNRAE R13 S09: include 289 credit chart positions and one new source snapshot using [private Release manifest](../electric-mobility/italy-registrations/gap-recovery/recovery_20261130/r13/credit_release_manifest.json). Verified 61,977 / 224, 47 migrations unchanged. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R13.md). B01–B06 pending.

UNRAE R14 S09: include 668 credit/regional positions and five source snapshots using [private Release retrieval manifest](../electric-mobility/italy-registrations/gap-recovery/recovery_20261130/r14/fresh_release_retrieval.json). Verified 62,645 / 229; 47 migrations unchanged. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R14.md). Integrated B01–B06 still pending.

UNRAE R15 S09: include 985 additional credit positions using three pinned existing archives, no new snapshots. Verified 63,630 / 229; 47 migrations unchanged. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R15.md). Integrated B01–B06 still pending.

UNRAE R16 S09: include 794 positions using three pinned credit archives, no new snapshots. Verified 64,424 / 229; no new R16 migrations. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R16.md). SQL scope had 47 migrations; current main 51 (048–051 separate, joint build pending). [Design](../electric-mobility/italy-registrations/gap-recovery/R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md). Integrated B01–B06 still pending.

Motus-E post-S09 P05: 192 selected additions, expected 1,849 observations / 329 snapshots. Reuse 001/039/041; after real SQL and review include additive facts/docs/snapshots and private three-new-original archive (20 existing source objects reused). [Candidate](../electric-mobility/motus-e-charging/gap-recovery/POST_S09_CANDIDATE_20261201.md). No integrated build/restore claim.

Motus-E post-S09 S09: include additive [facts, documents and snapshots](../electric-mobility/motus-e-charging/gap-recovery/post_s09_20261201/candidate/) on top of frozen baseline; cumulative counts 1,849 / 241 / 329, native 1,207. [Certificate and replay](../electric-mobility/motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md). Existing DDL 001/039/041. Do not treat dataset SQL as B01–B06 proof.

MIMIT October P05 candidate: after S09 include the one new source/report and 45 October observations on frozen baseline (4,188 facts / 15 reports/snapshots). [Replay and SQL gate](../electric-mobility/public-charging-costs/gap-recovery/OCTOBER_CANDIDATE_20261201.md). No new DDL; do not load candidate as certified before final review.

MIMIT October S09: load the three additive [exports](../electric-mobility/public-charging-costs/gap-recovery/october_20261202/october/) on frozen baseline (15/15/4188 cumulative); existing 001/044. [Certificate and replay](../electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). Integrated B01–B06 distinct.

Electricity complementary S06: 554,883 candidate source cells normalized, expected 793,968 cumulative physical cells before historical annex review. Separate semester non-household/annual component facts proposed; do not load candidate as certified. [Review](../electric-mobility/electricity-prices/gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md).

Electricity final S06: [candidate](../electric-mobility/electricity-prices/gap-recovery/FINAL_CANDIDATE_20261202.md). After certification include five new source snapshots, 688,683 cells, 056/057; preserve 030/031. Rebuild from both pinned original packages and canonical runner. Integrated loader must dispatch all three new grains and not union historical duplicates into modern analysis. Real SQL, original/normalized release publication and B01–B06 distinct.

Electricity additive S09: apply 056/057 and load five source snapshots and five canonical exports (688,683 positions) alongside unchanged household baseline. [Manifest](../electric-mobility/electricity-prices/gap-recovery/final_20261202/release_manifest.json) pins originals and normalized archive; [certificate](../electric-mobility/electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md). Load registry IDs once; no union with historical overlapping facts in modern analysis. B01–B06 remain separate.

ACI post-S09 review: baseline 037/038 and existing certified exports unchanged; [targeted turnover acquisition](../electric-mobility/aci-fleet/gap-recovery/POST_S09_REVIEW_20261202.md) pending. Integrate selected flow facts separately only after real SQL certification. No integrated build claim.

ACI turnover S06 candidate: after certification apply 062/063 and load two additive fact grains plus source snapshots, exact source and handoff/normalized Release pins pending. [Candidate](../electric-mobility/aci-fleet/gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md). Do not reload or alter frozen stock exports for the additive dataset-level gate; integrated B01–B06 separately required.

ACI turnover additive S09: apply 062/063 and load three canonical exports from [Release manifest](../electric-mobility/aci-fleet/gap-recovery/final_20261202/release_evidence.json); two source IDs, 49 snapshots, 28,197 native rows, 93,031 typed counts. Preserve vintage and baseline stock; see [certificate](../electric-mobility/aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md). B01–B06 separate.

Eurostat Charging post-S09: [national and regional review](../electric-mobility/eurostat-charging/gap-recovery/POST_S09_REVIEW_20261202.md). 042 frozen, new sources pending; integrate distinct regional grains only after actual SQL certification. B01–B06 separate.

Eurostat Charging regional P05 candidate: [evidence](../electric-mobility/eurostat-charging/gap-recovery/REGIONAL_CANDIDATE_20261202.md). After real SQL certification, load five original snapshots and 596,808 additive native cells using proposed 064; retain national 042. Candidate release publication pending; no integrated B01–B06 claim.

Eurostat Charging regional S09: apply 064, load five additive snapshots and 596,808 native positions from [Release manifest](../electric-mobility/eurostat-charging/gap-recovery/regional_20261202/release_manifest.json); preserve 042 national baseline and shared source ID. 601,078 combined; integrated source-scoped loader and B01–B06 pending. [Certificate](../electric-mobility/eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md).

IEA Trends supplementary candidate: [review](../electric-mobility/global-ev-trends/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). Proposed additive 065, 176 snapshots and 35,051 cells from two pinned private original packages. Joint 043/045 regression and private release publication pending; integrated B01–B06 separate.

IEA Trends supplementary S09: apply 065 after 043/045; load 176 snapshots/documents and 35,051 cells from verified [Release manifest](../electric-mobility/global-ev-trends/gap-recovery/supplement_20261202/release_manifest.json). Preserve both existing IEA scopes, cross-category references and native labels. Integrated B01–B06 pending. [Certificate](../electric-mobility/global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md).

IEA Vehicle Affordability supplement P05: [review](../electric-mobility/vehicle-affordability/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). Proposed 066 after 043/045/065, 20 snapshots/documents and 985 native cells, reuse 624 existing 065 positions without duplication. Real SQL and private asset publication pending; integrated B01–B06 separate.

IEA Affordability supplementary S09: apply 066 after 043/045/065; load 20 snapshots/documents and 985 native cells from [Release manifest](../electric-mobility/vehicle-affordability/gap-recovery/supplement_20261202/release_manifest.json). Reuse 624 existing 065 positions without duplication. Integrated B01–B06 pending. [Certificate](../electric-mobility/vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md).

Final three category 3 P05 [candidate](../electric-mobility/gap-recovery/FINAL_THREE_CANDIDATE_20261202.md): pinned binary Git baseline and selected additive normalization; combined real SQL and private publication pending. Proposed 067 separate native token table. B01–B06 raw replay and integrated backup/restore remain separate.

## Current integration checkpoint — 2026-12-03

All ten mobility selected P01–P07 dispositions complete. [Joint certificate](../electric-mobility/gap-recovery/CERTIFICATION_FINAL_THREE.md). Include both Ember vintages, EAFO 177 additive positions and UNRAE 1,296 additive cells plus 10,879 native tokens (067), via [private release manifest](../electric-mobility/gap-recovery/final_20261202/release_manifest.json). 67 contiguous migrations; no integrated database yet. Next [integration readiness](../electric-mobility/gap-recovery/CATEGORY_INTEGRATION_READINESS_20261203.md) and B01; preserve Category 2 verified scope separately.

## B01/B02 staged — 2026-12-03

[Metadata inventory](B01_METADATA_INVENTORY_20261203.md), [scope](build_scope_20261203.json), [asset pins](build_assets_20261203.json), [combined owner gate](verify_build_inputs.py). 31 primary S09 documents (Category 2 subsets conditional on their exact certifications), 40 in-scope source IDs, 129 private assets, additional CIF branch archive, 67 frozen migrations. Metadata checks complete, fresh byte retrieval and real schema bootstrap pending. B03 adapters and raw replay, B04 integrated data checks, B05/B06 backup/restore remain separate.

## B01 retrieval checkpoint — 2026-12-03

[Independent review](b01_retrieval_review_20261203.json): 1,980 Git files, 129 Release assets, CIF reconstruction verified from owner evidence and remote pins. B01 retrieval complete; full raw replay still pending. B02 retry only (corrected initializer; no DDL change) via `verify_build_inputs.py --prior-evidence <reviewed ZIP>`. B03–B06 remain open.

B02 R2 applied all 67 migrations but metadata reconciliation failed; [R2 review](b02_r2_review_20261203.json). R3 corrects object classification and adds independent censuses and raw diagnostics. B02 remains open pending actual SQL evidence; B01 retrieval remains verified.

## B02 certified — 2026-12-03

[Independent evidence review](b02_schema_review_20261203.json). All 67 migrations / 116 batches executed together on fixed Windows PC, real SQL Server 2022 Developer 16.0.4325.4. 63 tables, 54 views bound, eight inline table-valued functions, 159 trusted CHECKs, 67 trusted FKs, all 57 catalog table targets present. One source and one snapshot seed only; zero source facts. Actual CHAR(2) probe confirms trailing spaces caused R2 metadata error. Disposable container removed. B01 retrieval remains certified; no new downloads. B03 source replay and integrated load, B04 joins, B05/B06 backup/restore remain pending. No DDL change.

## B03A staged — 2026-12-03

[First integrated source-load candidate](B03A_INTEGRATED_LOAD_20261203.md): eight fuel sources, 4,232,015 physical fact/series rows, exact source replay and two loads on a dedicated persistent local candidate instance. Actual SQL pending. B03B+ must add the other certified scopes; do not claim a complete project database. B02 DDL remains unchanged.

## B03A R1 outcome / R2 correction — 2026-12-03

[Owner evidence review](b03a_r1_review_20261203.json): schema and exact source replay/load for both MASE sources PASS, 2,946 facts committed, both reimports zero. ECB stopped before load because frozen 2026-11-22 acquisition was incorrectly assessed against wall clock. R2 binds original certified hashes and acquisition date for ECB and Brent, keeps all original freshness/future-date/value/QA checks and preserves the 103-file frozen staging inventory. Standalone ECB parser also fixes the default clock only for its known immutable hash. No source data or DDL changed. Exact original parser verified by Git blob and eight synthetic regression cases PASS; corrected complete integrated runner compiled and self-test PASS. R2 continues independent sources after source-scoped failure only if canonical schema remains unchanged, records phase and traceback, and refuses integrated PASS if any source fails. Resume same persistent container and volume, preserve all successful facts. Real SQL R2 pending; no fresh Release download.

## B03A certified — 2026-12-03

[Independent review](b03a_review_20261203.json): R2 evidence ZIP CRC/SHA and all eight duplicate first-result JSONs match; nine snapshot path/hashes match original B01 Git audit; persistent instance identity unchanged from R1. Eight frozen raw replays and source loads PASS, 2,946 earlier facts plus 4,229,069 new facts/series, zero second inserts, 4,232,015 fact/series rows and 4,232,424 total physical rows. All six integrated join/census checks PASS; 32,320,255 Eurostat numeric cells reconstructed. B02 schema before/after equal. Data/log allocated 1,908,736/3,678,208 KiB; not a MIMIT capacity estimate. No new download; no reviewer rerun of SQL. B03A selected subset complete; B03B+ and B04–B06 open. Preserve the instance, named volume, cache and original evidence ZIPs; complete binary evidence publication pending.

## B03B staged — 2026-12-03

[Six-source candidate](B03B_INTEGRATED_LOAD_20261203.md): MIMIT daily, CIF wholesale/margins, Ember, EAFO, UNRAE. 307,914 added analytical rows/cells and 10,879 separate native tokens, expected cumulative 4,539,929 facts/series and 4,576,830 physical rows. Reuse exact B03A container/volume and cached source inputs; no new DDL or downloads. Actual SQL pending. Earlier mobility raw baseline replay and remaining adapters/mass load/B04–B06 open.

## B03B certified — 2026-12-03

[Independent evidence review](b03b_review_20261203.json): actual persistent instance PASS; ZIP SHA/CRC and all nine members verified; eight asset identities and 40 baseline export/source pins matched B01. All 63 table counts match expectation, prior nonzero analytical table counts, six joins and schema preserved, exact same instance. Six further sources integrated; 14/31 primary selected datasets, 4,539,929 analytical facts/series, 4,576,830 total physical rows, 10,879 distinct native UNRAE tokens. Zero second inserts; all reported typed checks zero. Daily and CIF original replay and latest mobility replay PASS. Mobility baseline full raw replay still pending. Data/log allocated 2,170,880/3,678,208 KiB. No new downloads or reviewer SQL rerun. B03C+ and B04–B06 open. Preserve instance, volume, cache and original evidence; binary evidence retention pending.

## B03C staged - 2026-12-03

[Four mobility scopes](B03C_INTEGRATED_LOAD_20261203.md): electricity, Motus-E, MIMIT public charging costs, Eurostat charging/regional transport. 1,534,883 analytical positions and 1,536,712 total physical rows added if the gate passes. Reuse B03B instance; real SQL pending.

## B03C R1 partial / R2 correction — 2026-12-03

[Evidence review](b03c_r1_review_20261203.json): Motus-E, MIMIT charging, Eurostat national/regional committed and exact readback twice with zero repeat inserts and reported CHECK violations; same instance, prior 63-table scope, schema and shared old-scope fingerprints preserved. 17/31 primary selected datasets, 5,185,762 physical rows. Electricity replay and table loads passed but its final MASE join raised SQL 468; transaction rolled back all 927,768 facts and six sources/six snapshots. R2 explicitly uses the existing binary collation on MASE.country_code at the comparison only, validates live collation metadata and binds the join before any load; no DDL/data edits. Reverify all four groups; three committed groups must have zero first and second inserts, then require 6,113,542 total rows. Local compilation/self-test (positive and negative metadata fixtures) PASS; real R2 SQL pending. No new download; preserve cache and instance. R2 runner blob `3ff5669714e1e763b10e0f3940587cbe238da761`.

## B03D staged — 2026-12-03

[Fiscal Policies & Incentives block](B03D_INTEGRATED_LOAD_20261203.md): 15 source IDs, 16 certified loaders and 2,008 physical rows. Additive migration 068 (renumbered from 069, so the canonical sequence 001-068 is contiguous). Expected cumulative total: 6,115,550. Disposable full-schema proof and runner self-test PASS. Owner real SQL on the persistent instance is pending after B03C R2. B04-B06 remain open.

## B03C certified — 2026-12-05

[Independent evidence review](b03c_review_20261205.json): B03C R2 actual SQL PASS on the same persistent instance. ZIP SHA/CRC and ten members verified; eight asset identities match B01; previous B03B counts, joins, schema, shared fingerprints and R1 input evidence reconciled. All four original replays, exact readbacks twice and 29 reported CHECK predicate evaluations PASS; all repeated inserts zero, and Motus-E, MIMIT charging and Eurostat first inserts on R2 also zero. Electricity 927,768 positions and 12 provenance rows added, actual binary-collation join 444 pairs. All 63 table counts equal expected, 6,113,542 physical rows, 18/31 originally selected primary datasets. 23 source IDs / 1,268 snapshots. Data/log allocated 2,760,704/3,678,208 KiB. No new release downloads or reviewer SQL rerun. B03D policy additive block, remaining mobility and MIMIT historical scopes, full baseline replay, B04–B06 and binary evidence publication remain open.

## B03D R2 guarded — 2026-12-05

[Execution contract](B03D_INTEGRATED_LOAD_20261203.md#b03d-r2-guarded-execution--2026-12-05): exact certified B03C prerequisite; audit updated 1,284-file policy subtree and 268 snapshot references, checksum-protected local checkpoint before 068, fresh isolated SQL sessions for pinned loaders and validators, full additive schema delta and content fingerprints. No policy data or DDL changes. Actual persistent SQL pending; full raw replay and B04-B06 open.

## B03E1 certified / B03E2 staged — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03E2 PASS, 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068, 44 source IDs and 1,885 snapshots. [Independent evidence review](b03e2_review_20261205.json). [B03F0 capacity trial](b03f0_review_20261208.json) PASS; [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged. Residual raw replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim. [Database architecture](README.md) · [ER](ER.md) · [Phase contract](../README.md).
B03E2 reuses pinned stock and turnover exports; batch-level transactions and a verified B03E1 checkpoint enable safe restart. Real SQL and B03F capacity planning pending.

## B03E2 certified / B03F0 staged — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03E2 PASS, 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068, 44 source IDs and 1,885 snapshots. [Independent evidence review](b03e2_review_20261205.json). [B03F0 capacity trial](b03f0_review_20261208.json) PASS; [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged. Residual raw replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim. [Database architecture](README.md) · [ER](ER.md) · [Phase contract](../README.md).
The earlier B03E1/B03E2 candidate section is historical. Historical MIMIT full load is not authorized by capacity trial; physical host storage, final backup and independent restore must be budgeted separately.

## Category 4 numbered extension (2026-12-07)
[Checkpoint](../socioeconomic-demand/CAT4_NUMBERED_INTEGRATION_20261207.md). 078 is unchanged MASE DDL previously numbered 069; 079–081 reproduce tested native/document/oil statements. Frozen 001–068 build and main 069–077 untouched. Full numbered schema execution and Cat4 integration pending; do not extend the earlier persistent instance under this gate.

## B03F0 PASS / B03F1 candidate — 2026-12-08

**Capacity checkpoint (2026-12-08):** [B03F0 PASS](b03f0_review_20261208.json), 10,408,803 original rows, six PAGE indexes, measured 7.747 GB to 0.868 GB, no change to B03E2. Estimated 40.43 GB additional full-history indexes/data, 178.41 GB host free after trial; one-quarter extrapolation only. [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged, real SQL pending. Persistent census remains 29/31, 13,748,528 rows; remaining categories and final restore open.
First persistent quarter requires pre-write checkpoint, atomic daily pair, exact repeat readback and measured incremental PAGE growth. Do not equate rebuilt pilot indexes with incremental full history capacity. No final release/restore claim.

## DB01 / DB02 receiving workstream — 2026-12-09

[Static final reconciliation PASS](db01_static_reconciliation_20261209.json): 1,392/1,392 path/blob references, 1,025 distinct paths, 81 migrations with prior 001–068 identical; all 94 MIMIT original manifest bindings match. [Global implementation and execution contract](GLOBAL_DB_IMPLEMENTATION_20261209.md). The [cumulative loader](db02_mimit_cumulative.py) replaces manual B03F1 execution; first 2019Q1 capacity gate then all remaining 46 pairs automatically, with restart-safe daily transactions and durable quarter evidence. Real DB01 live check, compile/self-test, incremental PAGE and SQL proof pending; no new persistent data claim. C4/C5 and final B04–B06 open.
