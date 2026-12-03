# Category 3 artifact preservation

[Category](README.md) · [Governance audit](GOVERNANCE_AUDIT.md) · [Frozen inventory](archive_inventory.json)

**Status:** GitHub-first storage contract restored; **archive retrieval PASS for the frozen inventory**: 145 historical Git files, 58 additional pinned entries and seven distinct ACI historical packages verified from a fresh clone and Release downloads. Full normalization replay and integrated SQL build remain separate gates. The earlier local-vault-only approach is superseded. Existing certified scopes and folder hierarchy are unchanged.

## Storage contract

| Existing location | Material |
| --- | --- |
| Dataset `raw/` | Immutable original files and dated snapshots |
| Dataset `processed/` | Derived exports, QA, evidence and manifests |
| Dataset code / `replay/history/` | Acquisition, validation, cleaning, loading, dependencies, historic or unused project scripts (archival, not automatically executed) |
| Central database/schema | Canonical SQL migrations, ER and source catalog |
| GitHub Releases (same private repository) | Large immutable original, derived and delivery assets; dataset-local manifest records tag, asset ID, size, SHA-256, logical destination and multipart order if needed |

No local-only dependency is acceptable for closure except an explicitly documented source-rights/access blocker. Respect source-specific terms; private visibility alone does not establish redistribution rights. The existing local copy is a staging cache and optional backup. No new dataset hierarchy is required. Do not delete originals or replace frozen bytes.

## Reconciliation checkpoint

Historical staging run of the previous read-only preservation tool (report SHA-256 `1e81d4c0730c2e60cfa47ea9d47acb8dd6c9e953626ac34f91cdbb19dbc18f89`): 145 pinned Git files + 6 equivalent artifacts verified in Git, 42 external artifacts copied and rehashed, 10 not found, zero Git or scan errors. Terminal evidence only; report bytes not yet independently reviewed. The inventory contains 19 external originals, 32 derived/replay entries and 7 historical handoffs. Eleven other ZIP names require classification. Subsequent publication recovered the affordability chart inventory; see the reviewed checkpoint below.

| Previously open (before R3) | Count | Action |
| --- | ---: | --- |
| UNRAE original archives | 4 | Recover exact frozen bytes from owner files/other approved copies |
| Derived exports and profiles (UNRAE 2, Motus-E 1) | 3 | Recover or deterministically replay; verify pinned hashes |
| Historical handoffs | 2 | Locate exact packages; preserve historical code from Git where available |

## Publication gates

1. Publish the verified available artifacts to existing dataset paths or same-repository Releases, without overwrites or duplicates. Verify bytes remotely; commit dataset manifests and references. GitHub Releases follow the established MIMIT category-1 approach.
2. Recover the missing frozen artifacts and classify additional relevant packages/scripts. Preserve originals and exact derived outputs; do not substitute a newer snapshot for a missing old one.
3. Verify all paths, release assets, hashes, shared references and replay from GitHub only. Update dataset/parent documentation, then complete affordability, gap recovery and integrated audit. No closure until every required artifact is retrievable or an explicit lawful-access exception is resolved or documented.

The previous `archive_category3.py` is retained only as a historical/local staging and integrity helper; it does not publish files and is not the storage policy.

## Historical orchestration recovered

The following wrappers were recovered byte-exact from verified handoffs and stored for audit, not as current replay commands. Their branch/base guards and staging logic are historical.

| Dataset | Wrapper | SHA-256 |
| --- | --- | --- |
| Eurostat charging | [run_handoff.ps1](eurostat-charging/replay/history/run_handoff.ps1) | `d3076fd8b2f3ea03a05fda04c0f70d03704100f34b987cae6c71eb15b6f637a1` |
| IEA global trends | [run_handoff.ps1](global-ev-trends/replay/history/run_handoff.ps1) | `3878f5b14fb600d236c6203d4fe1dcda652f356aad6fbdeb14de360bc9e375e0` |
| MIMIT charging R0/R1 (identical wrapper) | [run_handoff.ps1](public-charging-costs/replay/history/run_handoff.ps1) | `47ac9e67dbb73f2a778bbcec538a8ac495c3192f1e27c60f44650ae09ab1aecf` |

Use each dataset's current documented replay instructions instead. R0 and R1 packages remain separate to preserve the actual SQL runner difference.

Historical certification statements about local storage describe earlier evidence, not the target contract; update current dataset README and certificates after publication is verified.


## Publication review — 2026-11-29

[Owner candidate](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/3436f405a2d50cb589127e99cc2159e2e7b7d817) · [Original owner report](archive_publication_checkpoint.json) · [Review](archive_publication_review.json). All 58 frozen entry identities match the original inventory; 39 new Git paths match the candidate manifest blob IDs and byte counts; six existing paths match the pinned Git tree; four Release assets match ID, tag, name, size and GitHub SHA-256 digest. Total newly published bytes: 1,147,547,813. This is a manifest/remote identity review, not a new independent download and SHA-256 of every Git blob.

Nine open: four UNRAE original ZIPs, two UNRAE CSV exports, two historical handoffs (Ember and electricity), one Motus-E object inventory. Eleven ACI delivery ZIP names (seven numbered parts plus filename duplicates) require classification. No new SQL certification or complete GitHub-only replay claim. Restricted source access remains subject to provider terms; keep the repository private.


## Recovery review — 2026-11-30

[Candidate](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/960fa3667194facbc024630463f62b1e655be2a6) · [Owner recovery evidence](archive_recovery_checkpoint.json) · [Review](archive_recovery_review.json). All nine prior missing entries restored with exact frozen hashes: four UNRAE originals and two CSVs, two historical handoffs and Motus-E object inventory. Motus-E matches the original POSIX/LF representation, with 359 references and 326 unique objects; no source-data correction. Across the original 58-entry inventory, 47 new Git paths match their recorded blob and byte count, six existing entries match pinned tree objects, and five Release assets match asset identity, size and GitHub SHA-256 digest. All 19 original entries available. Newly published bytes across both rounds: 1,375,185,738. Owner performed byte-level checks; reviewer checked manifest/tree/remote digests, not an independent download of every object.

The eleven ACI delivery filenames are seven unique SHA-256 objects plus four byte-identical duplicates. These historical packages were not part of the initial 58-entry inventory; preserve one copy of each unique part and record alias filenames before declaring final archive completeness. No change to certified scope, SQL schema or source rights. Independent clean retrieval, replay and full database build remain open.


## Fresh retrieval closure — 2026-11-30

[Owner candidate](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/ca0cff3d9afba06c78ead2f652798612b51e8773) · [Retrieval evidence](archive_retrieval_evidence.json) · [Review](archive_retrieval_review.json) · [Historical delivery manifest](aci-fleet/processed/historical_delivery_manifest.json). Owner fresh remote clone verified 145 Git files at the historical pinned commit, 58/58 additional entries (53 Git, five Release assets), and downloaded all seven newly published ACI historical packages (584,333,415 bytes; SHA-256 and ZIP CRC checks). Eleven filenames map to seven distinct packages. Reviewer matched all evidence pins, current Git path/blob/size metadata and all 12 Release asset digests against GitHub. Eight historical paths now have different Git blobs; historical verification is tied to the immutable original commit, not current path equivalence. No missing pinned entries. Previous open counts above are historical, superseded by this checkpoint. This gate is not a full normalization replay, new source-rights determination or integrated SQL backup/restore.


## Affordability S09 artifact extension — 2026-11-30

[Manifest](vehicle-affordability/processed/s06_artifact_manifest.json) pins 15 additional entries beyond the historical 58-entry checkpoint; [review](vehicle-affordability/processed/s09_review.json) confirms 13 independent local blob identities and all 15 path/blob/length matches. Original input files already covered by the earlier fresh retrieval. New files are present in Git; include them in final independent category retrieval. No duplicate original archives required.

## EAFO R3/R4 archive extension — 2026-11-30

[Seven-entry extension manifest](charging-infrastructure/gap-recovery/recovery_20261130/r3_r4_archive_manifest.json): local SHA-256 and Git blob independently recomputed, remote path/blob/size matched 7/7. Original R3 and R4 ZIPs, profile, scripts and exact historical handoff retained; fresh retrieval during final audit. No SQL scope promotion.

## EAFO selected R3 S09 extension — 2026-11-30

[12-entry artifact manifest](charging-infrastructure/gap-recovery/recovery_20261130/extension/artifact_manifest.json) and [review](charging-infrastructure/gap-recovery/recovery_20261130/extension/s09_review.json). All remote path/blob/size checks passed; nine locally recomputed identities including three independently regenerated exports. Code, exact handoff, DDL, exports, comparison and SQL proof retained. Fresh retrieval of new commits remains final audit work.

## EAFO residual S09 extension — 2026-11-30

[11-entry artifact manifest](charging-infrastructure/gap-recovery/recovery_20261130/residual/artifact_manifest.json) · [review](charging-infrastructure/gap-recovery/recovery_20261130/residual/s09_review.json). Eight locally recomputed identities (including all three replayed exports), 11 remote blob/size matches, historical ZIP CRC PASS. No new original source acquired; existing R3 bytes reused. Final fresh retrieval pending.

## UNRAE R3 extension — 2026-11-30

[Review archive manifest](italy-registrations/gap-recovery/recovery_20261130/r3/github_review_archive_manifest.json): private Release asset 812472192, 89,050,817 bytes, SHA-256 verified against original and server digest; contains both new Pocket originals and exact review inventory. [11-entry Git manifest](italy-registrations/gap-recovery/recovery_20261130/r3/artifact_manifest.json) and [S09 review](italy-registrations/gap-recovery/recovery_20261130/r3/s09_review.json). Seven independently recomputed local identities; all 11 remote path/blob/size matches. Existing base originals not duplicated as separate assets. Fresh retrieval of new asset remains final audit work.

## UNRAE R4 extension — 2026-11-30

[11-entry artifact manifest](italy-registrations/gap-recovery/recovery_20261130/r4/artifact_manifest.json) · [review](italy-registrations/gap-recovery/recovery_20261130/r4/s09_review.json) · [fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r4/fresh_release_retrieval.json). Seven independently recomputed local identities; all 11 path/blob/size matches. Owner freshly retrieved exact 89,050,817-byte R3 Release asset; no new original acquired or redundant upload. Reviewer Release download not repeated. Final category artifact audit remains pending.

## UNRAE R6 extension — 2026-11-30

[11-entry artifact manifest](italy-registrations/gap-recovery/recovery_20261130/r6/artifact_manifest.json) · [review](italy-registrations/gap-recovery/recovery_20261130/r6/s09_review.json) · [fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r6/fresh_release_retrieval.json). Reviewer independently recomputed 11 SHA-256 values from GitHub bytes and matched all 11 blob/size identities. Owner freshly retrieved R3 archive. Seven baseline originals verified from attached review transport; original bytes already pinned in asset 811775968, no duplicate upload needed. Full independent archive retrieval/replay and integrated build remain separate gates.

## UNRAE R7 extension — 2026-11-30

[Manifest](italy-registrations/gap-recovery/recovery_20261130/r7/artifact_manifest.json) · [Review](italy-registrations/gap-recovery/recovery_20261130/r7/s09_review.json) · [Fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r7/fresh_release_retrieval.json). All 11 remote bytes SHA-256/size/Git identities match. Owner freshly retrieved base Release, reviewer independently replayed exact six member PDFs twice from verified review transport. R3 supplementary archive reattached, 31/31 members verified against manifest. No new raw bytes to publish; original Release assets remain pinned.

## UNRAE R8 extension — 2026-11-30

[Manifest](italy-registrations/gap-recovery/recovery_20261130/r8/artifact_manifest.json) · [Review](italy-registrations/gap-recovery/recovery_20261130/r8/s09_review.json) · [Fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r8/fresh_release_retrieval.json). All 14 remote SHA-256/size/Git identities match. Owner freshly retrieved pinned R3 Release 812472192; reviewer independently checked local R3 ZIP CRC/31 members and replayed normalization/profile twice, three matching export hashes each. Handoff six members including canonical 047 verified. No new raw bytes. Integrated build and full baseline replay remain pending.

## UNRAE R9 extension — 2026-11-30

[Manifest](italy-registrations/gap-recovery/recovery_20261130/r9/artifact_manifest.json) · [Review](italy-registrations/gap-recovery/recovery_20261130/r9/s09_review.json) · [Fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r9/fresh_release_retrieval.json). Twelve remote byte/size/Git identity checks PASS. Owner fresh R3 release retrieval; reviewer independently verified local R3 ZIP SHA-256, CRC and 31 pinned members on each of two replays. All three export hashes match. Four newly contributing PDFs already archived, no new raw bytes. Full baseline/integrated replay pending.

## UNRAE R10 extension — 2026-12-01

[Manifest](italy-registrations/gap-recovery/recovery_20261130/r10/artifact_manifest.json) · [Review](italy-registrations/gap-recovery/recovery_20261130/r10/s09_review.json) · [Fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r10/fresh_release_retrieval.json). Twelve remote byte/size/Git identity checks PASS. Owner fresh R3 Release retrieval; reviewer independently verified local archive SHA-256, CRC and 31 pinned members via two frozen-transcription replays, three matching export hashes each. No independent pixel rereading. Seven newly contributing Books already archived; no new raw bytes. Full baseline/integrated replay pending.

## UNRAE R11 extension — 2026-12-01

[Manifest](italy-registrations/gap-recovery/recovery_20261130/r11/artifact_manifest.json) · [Review](italy-registrations/gap-recovery/recovery_20261130/r11/s09_review.json) · [Fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r11/fresh_release_retrieval.json). Twelve remote byte/size/Git identity checks PASS. Owner fresh R3 Release retrieval; reviewer independently replayed the pinned local R3 archive twice, including CRC and 31 member identities; all three exports match. All 223 original identities now contribute. No new raw bytes. Linked full report acquisition rejected, not archived; see [status](italy-registrations/gap-recovery/recovery_20261130/r11/full_report_acquisition_status.json). Full baseline/integrated replay pending.

## UNRAE R12 extension — 2026-12-01

[Manifest](italy-registrations/gap-recovery/recovery_20261130/r12/artifact_manifest.json) · [Review](italy-registrations/gap-recovery/recovery_20261130/r12/s09_review.json). Twelve remote byte/size/Git identity checks PASS; two local frozen-transcription replays, all three matching export hashes each. No new R12 raw bytes; two R10 identities reused. Full credit report downloaded by owner into quarantine, not independently reviewed or archived: [status](italy-registrations/gap-recovery/recovery_20261130/r12/full_report_acquisition_status.json). Full baseline/integrated replay pending.

## UNRAE R13 raw source candidate — 2026-12-01

[Design and archive contract](italy-registrations/gap-recovery/R13_CREDIT_MOBILITY_FULL_20261201.md). Owner quarantine ZIP independently verified: 1,651,904 bytes, SHA-256 944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8; 3 members, original PDF 1,996,828 bytes, SHA-256 5b4667d17ace8791779a008c84f53515650f61c03645795d86bc9b60a0f175bc, 41 pages. R12 identity blocker resolved (page 1 logo cover; page 2 native title). Exact private research archive to be published via owner handoff at tag `electric-mobility-unrae-credit-mobility-20260219`, with server digest, asset ID and fresh download; not yet published. Source site copyright reserved, no open redistribution license established; private academic retention only under existing source governance, no public dissemination. Optional separate other-edition quarantine does not authorize archival or certification.

## UNRAE R13 verified archive — 2026-12-01

[Release manifest](italy-registrations/gap-recovery/recovery_20261130/r13/credit_release_manifest.json): asset 817433862, 1,651,904 bytes, SHA-256 verified against server digest and local original; owner fresh retrieval PASS. [Review](italy-registrations/gap-recovery/recovery_20261130/r13/s09_review.json). September 2026 verified in quarantine, not archived/loaded; [status](italy-registrations/gap-recovery/recovery_20261130/r13/other_editions_review.json). No public redistribution right inferred.

## UNRAE R14 additional source candidates — 2026-12-01

[Review](italy-registrations/gap-recovery/R14_CREDIT_VINTAGES_REGIONAL_20261201.md). Verified retry ZIP (four PDFs, 8,346,414 bytes, SHA-256 7669404b4100ef726eba1e6b869f763c1716dc6b97651bc5ffaf7b48f8011760) and September ZIP (one PDF, 2,010,059 bytes, SHA-256 07b35511d6d23248d8a2d411085aec4c291e936379c2ee1c89a1e94e6e867f39). Private Release tags electric-mobility-unrae-credit-mobility-2023-2025 and electric-mobility-unrae-credit-mobility-20260903 pending owner publication and fresh retrieval. No public redistribution license established; private academic retention only. Existing February archive unchanged.

## UNRAE R14 verified source archives — 2026-12-01

[Release retrieval manifest](italy-registrations/gap-recovery/recovery_20261130/r14/fresh_release_retrieval.json): February asset 817433862, retry asset 817588060, September asset 817589090. All three SHA-256, sizes and server digests verified; owner fresh retrieval PASS. Six originals (241 pages) across three exact archives. No public redistribution right inferred. [Review](italy-registrations/gap-recovery/recovery_20261130/r14/s09_review.json).

## UNRAE R15 archive replay — 2026-12-01

[Fresh retrieval](italy-registrations/gap-recovery/recovery_20261130/r15/fresh_release_retrieval.json): owner freshly retrieved four pinned assets (R3 and three credit archives); reviewer server digest/size checks and local credit archive CRC/SHA-256 PASS. No new originals; [review](italy-registrations/gap-recovery/recovery_20261130/r15/s09_review.json).

## UNRAE R16 archive replay — 2026-12-01

Three existing private credit archives verified by SHA-256/CRC; six exact PDF identities and two canonical replays match frozen export hashes. No new archive. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R16.md).

## Motus-E post-S09 preservation — 2026-12-01

Three new originals: [Release asset evidence](motus-e-charging/gap-recovery/post_s09_20261201/release_evidence.json); remote digest and local regenerated archive agree. Twenty originals reused. All eight owner evidence ZIP members retained exactly as separate Git files, with [pins](motus-e-charging/gap-recovery/post_s09_20261201/s09_review.json); no duplicate ZIP container required. [Certificate](motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md).

## MIMIT October source and evidence — 2026-12-02

[Original Release evidence](public-charging-costs/gap-recovery/october_20261202/release_evidence.json) and [SQL evidence ZIP](public-charging-costs/gap-recovery/october_20261202/WDS_MIMIT_OCT_20261202-082136_EVIDENCE.zip) retained; remote original digest and all eight local evidence member pins verified. [Review](public-charging-costs/gap-recovery/october_20261202/s09_review.json).

## Eurostat electricity additive preservation — 2026-12-02

[Release manifest](electricity-prices/gap-recovery/final_20261202/release_manifest.json): two original packages and one normalized archive, all remote digests verified. Exact [owner evidence ZIP](electricity-prices/gap-recovery/final_20261202/WDS_ELECTRICITY_FINAL_20261202-132947_EVIDENCE.zip) and [review](electricity-prices/gap-recovery/final_20261202/s09_review.json) retained in Git. Baseline original unchanged.

ACI turnover [Release manifest](aci-fleet/gap-recovery/final_20261202/release_evidence.json) pins original acquisition, supplement, normalized archive and handoff. [Review](aci-fleet/gap-recovery/final_20261202/s09_review.json) preserves owner evidence ZIP hash and exact constituent identities; no duplicate outer envelope.

Eurostat regional [Release manifest](eurostat-charging/gap-recovery/regional_20261202/release_manifest.json): assets 823352975 and 823352976, both server digest/size and owner fresh retrieval verified. Six remote text SHA-256 checks PASS; canonical proof in Git, no independently received outer evidence ZIP. [Review](eurostat-charging/gap-recovery/regional_20261202/s09_review.json).

IEA Trends supplement [Release manifest](global-ev-trends/gap-recovery/supplement_20261202/release_manifest.json): assets 823857777, 823857768, 823857764; all server digest/size and owner fresh retrieval verified. Nine text SHA-256 pins match. [Review](global-ev-trends/gap-recovery/supplement_20261202/s09_review.json).

IEA Affordability supplement [Release manifest](vehicle-affordability/gap-recovery/supplement_20261202/release_manifest.json): assets 823975700 and 823975699, server sizes/digests and owner fresh retrieval verified. Nine text SHA-256 pins match. [Review](vehicle-affordability/gap-recovery/supplement_20261202/s09_review.json).

Final three [Release manifest](gap-recovery/final_20261202/release_manifest.json): assets 826165218/826165215. Uploaded original and normalized bytes, nine export hashes, 13 candidate blobs, server sizes/digests, owner fresh retrieval and evidence ZIP verified. [Review](gap-recovery/final_20261202/s09_review.json). Final release-wide B01 pending.
