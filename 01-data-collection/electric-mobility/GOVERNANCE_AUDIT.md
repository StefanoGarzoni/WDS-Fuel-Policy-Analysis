# Category 3 governance — interim checkpoint (2026-11-29)

Audit of main at [86fccc9](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/86fccc9d80383d16456fefd06e1380fe5ee770f2), before the affordability S03 publication. This is an inventory check, not a full replay of all nine certificates.

| Control | Verified state | Closure requirement |
| --- | --- | --- |
| Dataset README / discrepancy register | 10/10 each | Keep every evidence-backed stage and gap current. |
| Certificates and dataset-specific processing code | 9/9 certified datasets | Retain exact acquisition, recovery, profiling, normalization and test code, including required handoff orchestration/configuration and dependencies. |
| Parent status and schema inventory | 9/10 S09; 44 numbered migrations; category, phase, root, ER and registry reflect certified state | Update atomically whenever status or schema changes. |
| Source files in Git `raw/` | 3/9 certified datasets (Ember, Eurostat electricity, Eurostat charging); six retain originals locally | Publish all permitted artifacts in dataset-specific Git paths or immutable assets in the same private GitHub repository (Releases for large files). Verify retrievability and hashes. Local-only storage is not the closure target; source-rights blockers must be explicit. A hash alone is not storage. |
| Replay and evidence | S09 certificates and QA exist; not every local handoff or auxiliary script inventoried | Check all code/assets against manifests; record excluded, superseded and unused code separately, with reason and no accidental execution. |
| Schema reuse | Shared provenance 001; shared EAFO/Motus 039 and ACI/ISTAT 037; source-native facts for incompatible grains/semantics | Record reuse decision against existing DDL before proposing new tables; validate scope isolation, full keys, units, missing values and cross-source joins. |

## Action gates

1. Publish evidence-backed intermediate documentation and code checkpoints rather than waiting exclusively for S09.
2. At the end of affordability, perform the planned category gap recovery and verify each dataset inventory, original/derived archive accessibility, code and dependencies, links, registry, SQL migrations and ER. Maintain traceable excluded observations and explicitly distinguish unavailable publications from unprocessed data.
3. Reuse IEA native annual table 043 if compatible; keep trend and price source IDs/views isolated and test existing certified counts. Companion chart data require native representation for axes and signed/compound values.
4. Do not label the category closed until recovery and final governance audit are complete; no claim that every unavailable publication can be recovered.

[Category](README.md) · [Phase contract](../README.md) · [Database](../database/README.md) · [ER](../database/ER.md).

## Preservation alignment — checkpoint

[Archive contract](ARCHIVE.md) and [inventory](archive_inventory.json) now pin 145 dataset Git files, 19 external originals, 32 derived/replay artifacts and seven historical handoffs. Three exact historic orchestration wrappers are now versioned under their dataset `replay/history/`. Eight originals and four handoffs rehashed by reviewer; synthetic preservation tests passed. Owner archive scan, unclassified/multipart delivery reconciliation, second backup and integrated replay audit remain open. No change to S09 status or SQL schema. Sequence: preservation alignment, affordability completion, category gap recovery, final audit of all data/code/schema/documentation, then next category.

## Storage-policy correction

Owner requires GitHub as authoritative archive, with the original folder logic retained. Local staging is not the final store. Owner terminal scan: 151 Git-verified entries, 42 copied, 10 missing, zero integrity/scan failures. Publication and independent retrieval verification remain pending. See [storage contract](ARCHIVE.md); recover missing materials before closure. No SQL or certification changes.


## Publication review

Owner candidate `3436f405a2d50cb589127e99cc2159e2e7b7d817`: 39 new Git artifacts, six existing, four Release assets with matching remote SHA-256, nine missing. All dataset README files link their new manifests. Eleven ACI package names remain to classify. [Review](archive_publication_review.json). Independent clean retrieval/replay and rights checks remain open. No change to SQL or S09 scope.


## R3 recovery review (2026-11-30)

All 9 formerly missing frozen artifacts recovered and all 58 initial entries remotely located; 19/19 original entries. 47 new Git path/blob/size matches, six existing pinned Git entries, five Release digest matches. Motus-E inventory exact POSIX/LF representation. ACI historical package census: eleven filenames, seven distinct objects, four duplicates; actual package publication remains open. [Review](archive_recovery_review.json). No new SQL certification, no complete independent retrieval or database build claim.


## Frozen archive retrieval closure — 2026-11-30

PASS for the inventoried corpus. Owner fresh clone and download verified 145 pinned historical Git files, all 58 additional entries and seven distinct ACI historical packages (11 aliases). Reviewer reconciled 53 Git entries, five frozen Release assets and seven ACI package assets against GitHub; zero missing pins. [Evidence](archive_retrieval_evidence.json) · [Review](archive_retrieval_review.json). Prior open archive counts superseded. All ten child README manifests synchronized; scientific gaps, full replay, source-rights audit and integrated SQL backup/restore not certified by this check.


## Affordability S09 (2026-11-30)

All 10/10 category datasets certified for defined scopes; 45 canonical migrations. 043 annual fact reused, 045 source isolation and chart-native tables verified in joint real SQL. New candidate assets (15 manifest entries) retained in Git, 13 independently reproduced local blob identities, five exact normalized export replays, owner SQL proof reviewed. [Certificate](vehicle-affordability/CERTIFICATION.md) · [artifact extension](vehicle-affordability/processed/s06_artifact_manifest.json). Begin systematic gap recovery; category closure and integrated database backup/restore pending.


## Category 1 documentation precedent (2026-11-30)

Reviewed Category 1 recovery documentation and 13 source discrepancy ledgers; Category 3 baseline [central register](gap-recovery/DISCREPANCIES.md) and [recovery protocol](gap-recovery/RECOVERY_PROTOCOL.md) now follow the same search, acquisition, extraction, validation and additive certification separation. Final audit must reconcile all source-specific details, exclusions, conflicts and residual gaps. This checkpoint changes documentation only; EAFO R3 acquisition and ten existing S09 scopes unchanged.

## EAFO selected additive S09 (2026-11-30)

5,841 added observations, 17,424 combined. 046 precision widening and all old quarterly rows regression verified on real SQL Server 2022. Nine locally verified identities, 12 manifest path/blob/size checks. [Certificate](charging-infrastructure/gap-recovery/CERTIFICATION_R3_EXTENSION.md). 46 numbered migrations; remaining offline extraction, retrieval and integrated build/restore open.

## EAFO residual additive S09 (2026-11-30)

136 added, 17,560 combined; real SQL regression/rollback PASS without new DDL. Eight local SHA-256/blob identities and 11 remote manifest path/blob/size checks. [Certificate](charging-infrastructure/gap-recovery/CERTIFICATION_RESIDUAL.md) · [Disposition](charging-infrastructure/gap-recovery/RECOVERY_DISPOSITION_20261130.md). Current round checkpoint only; outstanding source and extraction items remain, final archive retrieval/build/restore open.

## UNRAE R3 additive S09 — 2026-11-30

930 added, 51,685 combined, 206 contributing snapshots. Real SQL full 464-row regression, exact readback twice, zero reinserts, 40 Ember/80 MASE comparisons and rollback passed. Seven local artifact identities, 11 remote metadata matches and one Release digest verified. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R3.md). No new DDL; further supplementary review, full baseline PDF replay and independent fresh retrieval pending.

## UNRAE R4 additive S09 — 2026-11-30

1,635 added, 53,320 combined, 211 snapshots. Seven local and 11 remote artifact identities verified; fresh owner Release retrieval passed. Real SQL lineage, double readback, zero reinserts, full 464-view regression, 40 Ember/80 MASE pairs and rollback PASS. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R4.md). No new DDL. Full baseline replay, remaining recovery and integrated build/restore pending.

## UNRAE R5 additive S09 — 2026-11-30

5,198 added, 58,518 combined, 211 snapshots. 11 candidate artifact identities, 31 original archive member identities, two independent replays / three exact export hashes and owner real SQL regression PASS. 464 view rows, 40 Ember/80 MASE pairs, 40 MIT aggregates, rollback and lineage PASS. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R5.md). No new DDL. Remaining recovery, full baseline replay and integrated build/restore pending.

## UNRAE R6–R8 additive S09 — 2026-11-30

60,311 domestic cells through R7 plus 255 comparative cells R8, 211 snapshots. [R8 certificate](italy-registrations/gap-recovery/CERTIFICATION_R8.md). R8 14 remote artifact checks, two independent replays, all 19 load groups idempotent, five negative SQL checks and trusted constraints, 47 canonical migrations. 035/036 unchanged. Residual recovery, full baseline replay and integrated build/restore remain pending.

## UNRAE R9 additive S09 — 2026-11-30

61,050 combined / 215 snapshots, 484 additional domestic observations. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R9.md). Twelve remote artifact pins, two independent replays, 22 real SQL load groups and full regression PASS. 43 cross-vintage count differences preserved, 47 migrations unchanged. Eight unused PDFs, historical and residual quantitative gaps, full baseline replay and integrated build/restore remain open.

## UNRAE R10 additive S09 — 2026-12-01

61,328 combined / 222 snapshots, 278 additional domestic chart-label observations. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R10.md). Twelve remote artifact pins, two frozen-transcription replays, 25 real SQL load groups and full regression PASS. Visual/chart-region, identical-variant and arithmetic discrepancy flags preserved; no independent pixel interpretation. 47 migrations unchanged. One unused finance PDF, historical and residual quantitative gaps, full baseline replay and integrated build/restore remain open.

## UNRAE R11 additive S09 — 2026-12-01

61,354 combined / 223 snapshots, 26 additional domestic prose claims. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R11.md). Twelve remote artifact pins, two independent replays, 28 real SQL load groups and full regression PASS. 47 migrations unchanged. All original 223 identities contribute; separate full report acquisition rejected, no full-content claim. Historical, residual quantitative and integrated build/restore gaps remain open.

## UNRAE R12 additive S09 — 2026-12-01

61,688 combined / 223 snapshots, 334 additional domestic printed positions; all 18 selected quantitative textless panels represented. [R12 certificate](italy-registrations/gap-recovery/CERTIFICATION_R12.md). Twelve remote artifact pins, two frozen-transcription replays, 31 real SQL groups and full regression PASS. No independent pixel interpretation; 47 migrations unchanged. Full report owner quarantine ready but independent review pending. Other content, historical gaps and integrated build/restore remain open.

## UNRAE R13 additive S09 — 2026-12-01

61,977 / 224; 289 additional positions. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R13.md). 13 artifact checks, two frozen transcription replays, 34 SQL groups, 47 migrations unchanged. Remaining credit charts, other editions, historical gaps and integrated replay open.

## UNRAE R14 additive S09 — 2026-12-01

62,645 / 229; 668 additional positions. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R14.md). Twelve artifact checks, two deterministic replays, 37 SQL groups, 47 migrations unchanged. Six credit editions archived and contributing. Remaining contents, historical gaps and integrated replay open.

## UNRAE R15 additive S09 — 2026-12-01

63,630 / 229; 985 additional positions. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R15.md). Twelve artifact checks, two fresh deterministic replays, 40 SQL groups, 47 migrations unchanged. Remaining contents, legacy gaps and integrated replay open.

## UNRAE R16 additive S09 — 2026-12-01

64,424 / 229; owner real SQL, independent remote review, original input replay and owner double canonical replay PASS. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R16.md). No new DDL; R17A separate candidate. Integrated build pending.

Motus-E post-S09 selected recovery closed: 1,849 / 329, 192 additions, original Release verified, two independent replays and real SQL PASS. [Review](motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md); category-wide build/restore still open.

MIMIT charging P01–P07 closed (selected scope): 15 snapshots, 4,188 facts, exact baseline and October replay, real SQL PASS. [Certificate](public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). Category build/restore still open.

Eurostat electricity P01–P07 closed (selected scope), 927,768 source positions including historical vintages. [Certificate](electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md). Two independent additive replays, real SQL, releases PASS; integrated build still pending.

ACI turnover P01–P07 closed in selected scope: 93,031 facts, 49 snapshots, real SQL exact twice and zero repeat inserts. [Certificate](aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md). Full stock reload and integrated build separate.

Eurostat Charging P01–P07 closed (selected scope): 596,808 added, 601,078 total, seven snapshots. Real SQL exact twice, zero repeat inserts, three rollbacks, 30,801 regional comparisons PASS; [certificate](eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md). Integrated build pending.

IEA Global EV Trends P01–P07 closed for selected scope: 35,051 additive native positions, 176 snapshots, 065, real SQL exact twice with six negative rollbacks and seven old views unchanged. [Certificate](global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md). Integrated restore pending.

IEA Vehicle Affordability P01–P07 closed for selected scope: 985 additive native positions, 20 snapshots, 624 references, 066 real SQL exact twice, six rollbacks and 12 old views unchanged. [Certificate](vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md). Integrated restore pending.

## Current checkpoint — 2026-12-03

10/10 scoped S09 and selected P01–P07 dispositions. [Final three certificate](gap-recovery/CERTIFICATION_FINAL_THREE.md), [integration readiness](gap-recovery/CATEGORY_INTEGRATION_READINESS_20261203.md). Seven previous post-S09 certificates independently located, 67 contiguous migration files including 067. This is a document/migration inventory checkpoint, not final archive/replay or integrated SQL certification.
