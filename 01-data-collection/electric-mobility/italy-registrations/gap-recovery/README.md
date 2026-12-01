# UNRAE historical gap recovery

[Dataset](../README.md) · [Acquisition history](../ACQUISITION_REVIEW.md) · [Certificate](../CERTIFICATION.md).

| Archive (GitHub original, exact order for replay) | SHA-256 |
| --- | --- |
| `WDS_UNRAE_20261126_153548.zip` | `d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f` |
| `WDS_UNRAE_RECOVERY_20261126_160507.zip` | `bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a` |
| `WDS_UNRAE_FINAL_RECOVERY_20261126_160957.zip` | `3ea06cb934a6eb51250063d4c3fe5643e369c9840611022548388f5d51f57b27` |
| `WDS_UNRAE_LEGACY_20261126_162522.zip` | `0d4387846b6626b156b13946c4c2a2015ddd6f6e479c2a00bc2e9d47f1c33ca1` |

## Recovery decisions

- [Round 1](../recover_unrae.py): 5 Unicode URL failures, 2 2026 months and 2023 annual summary recovered.
- [Round 2](../recover_unrae_mobile_pdfs.py): all 7 remaining mobile PDF paths recovered via official main host. 167/167 indexed months with tables.
- [Legacy probe](../recover_unrae_legacy.py): 83 attempts, 14/35 reports recovered. 21 publication hints unresolved; no proof of nonexistence. Comparison columns and indexed reports provide numeric observations for 26/35 months in Jan 2010–Nov 2012. Nine actual powertrain observation gaps: 2010-01, 2010-02, 2010-06, 2010-08, 2010-09, 2011-01, 2011-07, 2011-09, 2011-11. A further targeted web search for early missing reports found no new verified original URL. Annual summaries supply national total monthly counts from 2000, not powertrain-specific monthly counts. Earlier periods remain unverified; 1943–1945 grouped historical missing interval preserved.
- Scripts stay at their original source-directory paths so existing imports and replay commands remain valid; this workspace links them rather than duplicating code.

## Baseline remaining source scope

22 unused PDFs (1,178 pages) screened by attachment filename and PDF text. See [inventory](supplementary_inventory.json) for hashes (unique 12-character prefixes within this corpus) and document families. Sixteen Book PDFs include overlapping annual series and additional charts/breakdowns (some image-only pages); four press reports contain context and selected counts; one finance release is outside national registration count scope; one combined October 2026 report contains market tables and model rankings, with the monthly totals already reconciled to the separately selected table. Not proof of exact duplicates or exhaustive extraction. Supplemental revisions/charts, finance, channel/model/geography, other vehicles, and undiscovered pre-index originals remain an extension, not S09-certified facts. Do not add graph-read values as exact observations without separate provenance and validation. No extra original URL confirmed for the nine gaps during final review.

Originals and complete derived CSVs are indexed in the [private GitHub archive manifest](../processed/github_archive_manifest.json); fresh retrieval passed. No public redistribution right inferred. Local copies are caches only. This workspace does not count as an additional dataset.

## R3 research and review — 2026-11-30

[Research report](HISTORICAL_GAP_RECOVERY_20261130.md) · [Owner offline inventory](profile_unrae_recovery.py). Targeted search found two early Pocket publications, not verified exact replacements for the nine missing months. Full 221-document page census and 22 original supplementary PDFs requested from GitHub-only replay; owner run pending. No new SQL or data certification.

## R3 owner archive and selected native candidate

[Review](R3_HANDOFF_AND_EXTRACTION_20261130.md) · [Frozen contract](recovery_20261130/r3_contract.json). Review ZIP verified; two new Pocket originals, 223 PDFs total; all 22 supplementary original text replays match. 930 selected positions / seven documents / 11 tables, 53 auto-registration revision groups and 17 Pocket share differences retained. Two byte-identical replays. SQL and archive publication pending. Nine months, 21 hints, 22 unknown base dates and remaining supplementary tables still open.

## R3 additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R3.md) · [SQL evidence](recovery_20261130/r3/sql_integration_evidence.json) · [Independent review](recovery_20261130/r3/s09_review.json) · [Private review archive manifest](recovery_20261130/r3/github_review_archive_manifest.json). 930 new positions; 51,685 combined, 206 contributing PDFs, 223 acquired. Exact readback twice, zero inserts on repeat, lineage, rollback, 464-row view regression and 40 Ember/80 MASE comparisons PASS. Seven local and 11 remote artifact checks; Release digest matches original. No new DDL. Further supplementary table review next, with 17 unused PDFs, 43 original textless pages, nine monthly gaps, 21 publication hints and 24 unknown contributing-PDF dates explicitly open.

## R4 selected native candidate — 2026-11-30

[Review](R4_REGIONAL_CO2_EXTRACTION_20261130.md) · [Contract](recovery_20261130/r4_contract.json). 1,239 region positions + 396 CO2/channel positions; 1,635 total, one original blank, five new and four reused R3 snapshots. 719 percentage checks and 69 sum checks, 124 count revision groups, two byte-identical replays. Real SQL pending; nine month gaps/21 hints unchanged. Other complementary source material remains open.

## R4 additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R4.md) · [SQL proof](recovery_20261130/r4/sql_integration_evidence.json) · [Review](recovery_20261130/r4/s09_review.json). 1,635 added positions, 53,320 combined, 211 contributing PDFs / 223 acquired; 12 unused PDFs, 25 unknown dates. 719 percentage checks, 69 sum checks (three partial), 124 regional revision groups. Exact joint SQL regression PASS, fresh owner Release retrieval PASS. No new DDL. Nine monthly gaps, 21 hints, 43 textless pages and other complementary tables remain open.

## R5 selected candidate — 2026-11-30

[Review](R5_PROVINCE_VEHICLE_CO2_EXTRACTION_20261130.md) · [Contract](recovery_20261130/r5_contract.json). 4,320 MIT province/brand + 792 vehicle fuel + 86 printed CO2 = 5,198 positions, nine reused snapshots, 412 blanks and five dashes. 437 percentage checks / 185 sums, 80 revision groups; two byte-identical replays, local R3/R4/R5 key checks PASS. 28 textless pages screened by topic, 15 require base archive bytes. At candidate freeze, real SQL was pending; 12 unused PDFs and historical gaps remain open.

## R5 additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R5.md) · [SQL proof](recovery_20261130/r5/sql_integration_evidence.json) · [Review](recovery_20261130/r5/s09_review.json). 5,198 added positions, 58,518 combined, 211 contributors / 223 acquired. Two independent original-archive replays, three exact export hashes, 11 artifact identities and joint SQL regression PASS. 437 share/change checks, 185 sums (120 partial), 80 revision groups; no new DDL. 12 unused PDFs, 25 unknown dates, nine monthly gaps, 21 publication hints and further extraction open. 28/43 textless pages screened by topic only; 15 need base originals. Full baseline replay and integrated database build/restore pending.

## R6 selected candidate — 2026-11-30

[Review](R6_FUEL_DEMAND_MILEAGE_CO2_20261130.md) · [Contract](recovery_20261130/r6_contract.json). 176 positions in nine existing contributor PDFs, fuel-demand and mileage provider/edition boundaries, historical CO2 with unspecified protocol; 34 rounding checks PASS, 15 revision groups preserved. Two identical replays. Real SQL pending; R5 remains authoritative. Owner handoff also requests seven baseline originals for the 15 textless pages; no new gap closure.

## R6 additive S09 and baseline textless review — 2026-11-30

[Certificate](CERTIFICATION_R6.md) · [Review](recovery_20261130/r6/s09_review.json) · [SQL proof](recovery_20261130/r6/sql_integration_evidence.json) · [Textless disposition](TEXTLESS_BASE_REVIEW_20261130.md). 176 added, 58,694 combined, 211 contributors. All 11 candidate artifact hashes and Git identities match; owner real SQL joint regression PASS. 15/15 baseline textless pages reviewed (14 entirely white renders, one 2013 cover), no quantitative extraction; other 28 screened by topic only. Remaining nine months, 21 hints, 12 unused PDFs, 25 unknown dates and unselected quantitative material open. Full baseline replay and integrated build/restore pending.

## R7 selected candidate — 2026-11-30

[Review](R7_REGIONAL_CO2_BANDS_20261130.md) · [Frozen contract](recovery_20261130/r7_contract.json). 1,197 regional CO2 + 420 band positions, 1,617 total, one blank; 240 regional revision groups. 179 same-label percentage checks and 30 sums zero residual/within rounding; two identical replays. Six reused baseline snapshots; no new DDL. SQL and publication of candidate code, exports and proof pending. R6 certified scope unchanged. Remaining supplementary material and historical gaps open.

## R7 additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R7.md) · [SQL proof](recovery_20261130/r7/sql_integration_evidence.json) · [Independent review](recovery_20261130/r7/s09_review.json). 1,617 positions added, 60,311 combined / 211 contributors. All 11 remote artifact identities and SHA-256 values match; two independent replays from exact baseline PDF transport; owner joint real SQL PASS (18 load groups, 211 R7 aggregates, unchanged 464-row view). R3 review archive reattached and all 31 member identities verified. No new DDL or closure of remaining historical/supplementary gaps.

## R8 selected European companion candidate — 2026-11-30

[Review](R8_EUROPEAN_MARKET_20261130.md) · [Frozen contract](recovery_20261130/r8_contract.json). 255 additional native positions, 240 country and 15 four-market comparator, 9 reused contributors / 17 pages; 255 exact token readbacks, two byte-identical replays, 76/80 reconciliation/range checks pass, four cross-edition CO2 changes flagged and retained, four repeated printed volume labels flagged. Proposed additive 047 companion table with nullable geo for exact aggregate; 035/036 unchanged. Expected 60,311 domestic + 255 comparative = 60,566 / 211. 12 unused PDFs / 453 pages and 28 textless panels re-inventoried; 18 quantitative panels still open. Real SQL, canonical migration and candidate artifact publication pending. R7 S09 remains authoritative.

## R8 additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R8.md) · [SQL proof](recovery_20261130/r8/sql_integration_evidence.json) · [Independent review](recovery_20261130/r8/s09_review.json). All 14 remote artifact hashes and Git identities match; two independent normalization/profile replays, three exact export hashes each. Canonical 047 applied twice on SQL Server, 19 load groups idempotent, 48 R8 aggregates, five negative checks and trusted constraints PASS. 60,311 domestic + 255 comparative = 60,566 / 211. No changes to 035/036; all residual historical and quantitative gaps remain open.

## R9 selected press tables — 2026-11-30

[Review](R9_PRESS_CO2_MARKET_20261130.md) · [Frozen contract](recovery_20261130/r9_contract.json). 484 numeric positions from four unused acquired PDF identities / seven pages / 14 table blocks. Four new contributing snapshots with known publication dates; no new raw bytes. 190 arithmetic checks (147 pass, 43 cross-vintage count differences explicitly flagged), two byte-identical normalizations, 14 negative offline checks (11 validation mutations and three export hash mutations). Reuse 035/036/047; expected 60,795 domestic + 255 comparative = 61,050 / 215. Full prior preflight and real SQL pending. Remaining eight unused PDFs conditional on R9 certification, 18 quantitative image-only panels, unselected prose/tables and historical gaps open.

## R9 additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R9.md) · [SQL proof](recovery_20261130/r9/sql_integration_evidence.json) · [Review](recovery_20261130/r9/s09_review.json). 484 additional domestic positions, four newly contributing already archived PDFs; 61,050 combined / 215. Twelve remote artifact pins, two independent replays / three exact hashes each, 22 owner real SQL load groups, 27 R9 technical aggregates, 43 revision flags and two negative SQL checks PASS. No new DDL. Eight unused PDFs remain (seven Books and one financing report); 18 quantitative image-only panels, historical gaps and full integrated replay remain open.

## R10 selected historical raster chart labels — 2026-11-30

[Review](R10_HISTORICAL_RASTER_EV_HYBRID_20261130.md) · [Frozen contract](recovery_20261130/r10_contract.json). 278 visually transcribed printed values, 14 charts across seven previously unused archived Books; seven new contributing snapshots with known dates. 21 cross-edition difference groups; 38 positions in two identical-chart 2013 PDF variants explicitly flagged. 84 arithmetic checks, 83 pass and one retained discrepancy. Two byte-identical transcription replays (not independent pixel readings), 13 offline negative validation tests plus three hash mutations. Expected 61,073 domestic + 255 comparative = 61,328 / 222. 035/036/047 unchanged. Real prior preflight/SQL pending; one unused finance PDF expected after certification, 18 quantitative image-only panels and other content remain open.

## R10 additive S09 — 2026-12-01

[Certificate](CERTIFICATION_R10.md) · [SQL proof](recovery_20261130/r10/sql_integration_evidence.json) · [Review](recovery_20261130/r10/s09_review.json). 278 additional domestic chart-label positions, seven newly contributing archived Books; 61,328 combined / 222. Twelve remote artifact pins, two local frozen-transcription replays / three exact hashes each, 25 owner real SQL load groups, 51 R10 technical aggregates, 278 visual / 38 variant / one discrepancy flags and two negative SQL checks PASS. No independent pixel interpretation or new DDL. One unused finance report, 18 quantitative image-only panels, historical gaps and full integrated replay remain open.

## R11 selected credit/market press claims — 2026-12-01

[Review](R11_CREDIT_MOBILITY_PRESS_20261201.md) · [Frozen contract](recovery_20261130/r11_contract.json). 26 exact numeric native prose claims from the last unused acquired PDF; one new contributing snapshot with known publication date. 10 new-car, 13 used-car, three commercial positions. 26 native token/coordinate checks, two byte-identical normalizations, 15 offline negative validation tests plus three hash mutations; fixture-only combined preflight and optional acquisition success/failure paths tested with synthetic prior context. Expected 61,099 domestic + 255 comparative = 61,354 / 223. 035/036/047 unchanged. Real prior preflight/SQL pending; all original 223 acquired identities would contribute, not exhaustive content coverage. Full Credit & Mobility report is a newly discovered 41-page source, original byte download pending. Other 18 quantitative image-only panels, historical gaps and integrated replay remain open.

## R11 additive S09 — 2026-12-01

[Certificate](CERTIFICATION_R11.md) · [SQL proof](recovery_20261130/r11/sql_integration_evidence.json) · [Review](recovery_20261130/r11/s09_review.json). 26 native prose claims; 61,354 combined / 223. Twelve remote artifact checks, two independent replays / three exact hashes each, 28 real SQL load groups, 13 R11 grouped checks and two negative SQL constraints PASS. No new DDL. All previously acquired identities contribute. [Full report retrieval status](recovery_20261130/r11/full_report_acquisition_status.json): optional acquisition rejected by page/title gate, independent of SQL. Other content and historical gaps remain open.

## R12 selected historical textless panels — 2026-12-01

[Review](R12_HISTORICAL_TEXTLESS_PANELS_20261201.md) · [Frozen contract](recovery_20261130/r12_contract.json). 334 manual printed-label positions, 18 panels from two reused R10 PDFs with identical embedded images (167 positions per variant). All 94 arithmetic/rank checks PASS; two identical replays, 14 validation mutations + three hash mutations rejected. Fixture-only combined preflight and optional acquisition quarantine/failure paths tested with synthetic context. Expected 61,688 / 223, 035/036/047 unchanged. Real SQL pending. R12 would resolve the previously selected 18 quantitative textless panels, not all other image-embedded content. Linked full report separately pending; owner retry saves unreviewed bounded original and cover diagnostics, never auto-promotes.

## R12 additive S09 — 2026-12-01

[Certificate](CERTIFICATION_R12.md) · [SQL proof](recovery_20261130/r12/sql_integration_evidence.json) · [Review](recovery_20261130/r12/s09_review.json). 334 printed positions, 61,688 / 223; all 18 selected quantitative textless panels represented. Twelve remote artifact checks, two frozen-transcription replays, 31 real SQL load groups, 28 R12 aggregate checks, 334 visual/variant flags each, 50 Jan–Sep and 16 provisional flags, two negative SQL constraints PASS. No independent pixel interpretation or new DDL. [Full report status](recovery_20261130/r12/full_report_acquisition_status.json): owner quarantine ready; bytes not yet independently reviewed.

## R13 selected Credit & Mobility full report — 2026-12-01

[Review](R13_CREDIT_MOBILITY_FULL_20261201.md) · [Frozen contract](recovery_20261130/r13_contract.json). Verified owner quarantine ZIP SHA-256 944735d0…; official original 1,996,828 bytes, 41 pages, PDF SHA-256 5b4667d1…; title on page 2. 289 printed positions / 16 chart pages / 18 graphs, 146 new / 113 used / 30 commercial. Two deterministic frozen-label replays, 40/40 distribution/subtotal checks, 16 semantic + three hash mutations rejected. Conditional comparisons and one obscured label documented. One new source snapshot, expected 61,977 / 224, 035/036/047 unchanged. Owner handoff archives exact ZIP in private release, verifies fresh download, runs joint SQL; create/existing/mismatch archive and optional other-vintage quarantine paths tested with synthetic services. Actual SQL and remote archive pending. Sixteen chart pages plus two summary pages and five other editions open.

## R13 additive S09 — 2026-12-01

[Certificate](CERTIFICATION_R13.md) · [SQL](recovery_20261130/r13/sql_integration_evidence.json) · [Review](recovery_20261130/r13/s09_review.json) · [Credit Release](recovery_20261130/r13/credit_release_manifest.json). 289 positions, 61,977 / 224. 13 artifact checks, two frozen-transcription replays, 34 SQL groups, 38 aggregates, three negative checks PASS. No new DDL. [Other editions](recovery_20261130/r13/other_editions_review.json): one verified quarantine original, four pending URL retries.

### Credit edition URL retry

[Recovery-only script](retry_unrae_credit_editions.py): encode four known official PDF URL paths, try official host aliases, keep exact bytes and acquisition/cover manifest in quarantine. Run `python retry_unrae_credit_editions.py --self-test` and `python retry_unrae_credit_editions.py --out <new-directory>` from this directory. Synthetic test PASS (encoding/idempotency, fallback, partial failure, dedup and CRC/member hashes); real retry pending because reviewer DNS failed. No SQL, no Git publication of downloaded PDFs. Script SHA-256 `3e5a76a295508f134028fe90c608c4d26e3e207393dc4e67f2569967305451c5`.

## R14 selected credit vintages and regional charts — 2026-12-01

[Review](R14_CREDIT_VINTAGES_REGIONAL_20261201.md) · [Frozen contract](recovery_20261130/r14_contract.json). 668 positions, six PDFs, 30 charts/pages, five new snapshots. 174 native and 494 manual printed labels, 77 arithmetic checks PASS; 17 cross-vintage groups, 34 flagged positions, three omitted obscured labels. Two deterministic replays, 18 semantic and three hash mutation tests PASS. Expected 62,645 / 229; actual prior preflight/SQL and two new private archive publications pending. 035/036/047 unchanged.

## R14 additive S09 — 2026-12-01

[Certificate](CERTIFICATION_R14.md) · [SQL](recovery_20261130/r14/sql_integration_evidence.json) · [Review](recovery_20261130/r14/s09_review.json) · [Release retrieval](recovery_20261130/r14/fresh_release_retrieval.json). 668 positions, 62,645 / 229. Twelve remote artifact checks, two fresh deterministic replays, 37 SQL groups, 60 aggregates, three negative checks PASS. Three credit archive assets verified. No new DDL; remaining content and historical gaps open.

## R15 selected residual and native historical credit panels — 2026-12-01

[Review](R15_CREDIT_RESIDUAL_NATIVE_20261201.md) · [Frozen contract](recovery_20261130/r15_contract.json). 985 additional positions, 37 pages, three reused snapshots; 677 native / 308 visual; 96 checks PASS, 124 repeat-label flags, 144 omissions. Two deterministic replays, 20 semantic and three hash mutation tests PASS. Expected 63,630 / 229; actual prior preflight/SQL pending. All three raw credit archives already pinned in private Releases; no new DDL.

## R15 additive S09 — 2026-12-01

[Certificate](CERTIFICATION_R15.md) · [SQL](recovery_20261130/r15/sql_integration_evidence.json) · [Review](recovery_20261130/r15/s09_review.json). 985 positions, 63,630 / 229. Twelve remote artifact checks, two new local replays, 40 SQL groups, 82 aggregates, three negative checks PASS. 47 migrations unchanged. 116 other credit pages remain pending.

## R16 selected credit demographics and native monthly series — 2026-12-01

[Review](R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md) · [Frozen contract](recovery_20261130/r16_contract.json). 794 positions, 44 pages, five reused PDFs; 177 native / 617 frozen visual. 103 conforming checks, one documented source discrepancy, 11 revision groups, 24 repeat-label flags. Two deterministic replays, 24 semantic and three hash mutation tests PASS. At freeze expected 64,424 / 229; actual cumulative preflight/SQL was pending. 72 other credit pages pending.

## R16 real SQL and remote review — 2026-12-01

[Review](R16_SQL_REVIEW_20261201.md) · [SQL proof](recovery_20261130/r16/sql_integration_evidence.json) · [Audit](recovery_20261130/r16/remote_sql_review.json). 64,424 / 229; owner SQL, 12 remote artifact and 18 export/evidence checks PASS. Original replay pending; R15 remains last S09. [R17 exact 72-page queue](recovery_20261130/r17_pending_page_inventory.json).

## R17A selected summaries and treemaps — 2026-12-01

[Review](R17A_SUMMARIES_TREEMAPS_20261201.md) · [Evidence](recovery_20261130/r17a/offline_review.json). All 72 residual pages screened, 13 selected, 59 pending extraction. 86 additional positions (51 native, 35 manual), two identical replays, six negative tests PASS. 64,510 expected including R16; real SQL pending. R16 original-input replay PASS twice, canonical replay pending. No new DDL/snapshots. Combine further R17 recovery before SQL.
