# UNRAE R15 — remaining February charts and native historical credit panels (2026-12-01)

**Historical S06 candidate; certified in [R15 S09](CERTIFICATION_R15.md).** [Current R14 S09](CERTIFICATION_R14.md) · [Frozen contract](recovery_20261130/r15_contract.json) · [Prior archive retrieval](recovery_20261130/r14/fresh_release_retrieval.json).

## Selection and sources

Reverified three pinned credit archives (assets 817433862, 817588060, 817589090) and six original PDF identities with R14 normalizer; selected new pages disjoint from R13/R14. Three contributing existing identities reused. No new original, snapshot or DDL.

| Source PDF prefix | Edition | Pages | R15 positions |
| --- | --- | ---: | ---: |
| ad5e47f8 | September 2023 | 12 | 332 |
| fc3b0fe1 | June 2024 | 12 | 334 |
| 5b4667d1 | February 2026 | 13 | 319 |
| Total | | 37 | 985 |

2023 pages 10,12,13,16,21,23,24,26,29,30,31,34; June 2024 pages 15,16,20,24,25,27,28,32,34,35,36,39. Native chart tokens with exact PDF word bbox and locator; region/series mapping based on visual reading, not native axis labels where rendered. Explicit Jan–Sep 2023, Jan–Mar/Apr 2024 and corresponding prior-year comparisons; year-only label bounds nominal, do not assert full-year data. Keep historic period denominators and commercial provisional flag. Source unitless -0,2 on 2023 p13 Valle d'Aosta registration change retained as literal in QA only; no percentage conversion. Inner used-market ring explicitly labelled Immatricolazioni; preserve separately with conflict flag. Age denominator unclear, literal balloon bins and reported growth retained.

February pages 3,4,6,7,8,9,17,18,22,23,29,30,37. 200 monthly printed labels, 108 map printed labels, 11 native prose claims. Monthly requests/registrations/transfers/grants separate metrics; chart-wide 2024–2025 shares distinct from annual shares, used chart denominator unspecified. Full map vs top-five maps not additive. Map labels identified by region shape; exact chart image bbox/digest retained. Preserve 124 repeated physical positions in 62 same-report groups; all agree, not independent samples. No trendline interpolation, bar-height estimation, reconstructed counts or inferred missing regions. Summary exact claims only; approximate 80% financing/34% age shares and category thresholds excluded. Used HEV summary period ambiguous; flag rather than equate with Jan–Nov chart.

## QA

985 positions, 677 native word bbox (666 chart labels + 11 prose claims), 308 frozen manual chart labels. 36 metrics, 82 technical grouped checksums, 388 new / 312 used / 285 commercial. 96 checks (34 native share sums, 62 repeated-label comparisons) pass. 144 omissions: 136 monthly unprinted or ambiguous grid positions, seven map labels, one unitless native token. Two independent executions of normalization, all three exports byte-identical; 20 semantic and three export hash negative mutations rejected per run. Four scripts compile; package CRC/member hashes pass. Actual 957 earlier credit rows (R13/R14) checked disjoint on source/page and IDs. Frozen R14 SQL body retained except signature and isolated DB/container naming; appended R15 gates. Complete prior baseline preflight and real SQL not run by reviewer. No second independent pixel reading.

Expected 63,375 domestic + 255 comparative = 63,630 / 229, 40 load groups, 82 technical checksums, three negative SQL mutations, exact readback twice and zero repeat inserts, all flags/scopes and previous regression fields. 464 original view rows. 035/036/047 unchanged, 47 canonical migrations. Wrapper retrieves already-certified private assets, no new archive publication.

## Residual

All 32 February chart pages now represented by selected printed labels, plus both summary pages; does not establish exhaustive point or label coverage. All six edition page inventory (241): 83 selected/certified across R13–R15, 42 context, 116 pending (remaining five editions). 229 original identities / 3,960 pages. Other historical native/raster Book charts, nine monthly gaps, 21 hints, 25 unverified dates, full baseline PDF replay and unified build/restore open. Prioritize material series relevant to study period, document genuinely unavailable or ambiguous values.

Certification transition: owner cumulative preflight and real SQL PASS; independent remote artifact checks and two additional local replays PASS. 63,630 / 229. [Review](recovery_20261130/r15/s09_review.json). Frozen contract retained.
