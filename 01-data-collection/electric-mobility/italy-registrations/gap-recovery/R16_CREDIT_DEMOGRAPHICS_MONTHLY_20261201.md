# UNRAE R16 — credit demographics and native monthly series (2026-12-01)

**S06 selected candidate; cumulative preflight/real SQL pending.** [Current R15 S09](CERTIFICATION_R15.md) · [Frozen contract](recovery_20261130/r16_contract.json) · [Prior archive retrieval](recovery_20261130/r15/fresh_release_retrieval.json).

## Selection and sources

Three existing credit archives (assets 817433862, 817588060, 817589090), five existing contributing source identities reused.

| Source PDF prefix | Edition | Pages | R16 positions |
| --- | --- | ---: | ---: |
| ad5e47f8 | September 2023 | 7 | 118 |
| fc3b0fe1 | June 2024 | 4 | 75 |
| 190684e2 | November 2024 | 11 | 187 |
| 576a88a7 | July 2025 | 11 | 207 |
| 99b7bf0e | September 2026 | 11 | 207 |
| Total | | 44 | 794 |

2023 pages 6–9,18–20; June 2024 pages 10,11,22,23; three later editions pages 10,11,12,14,15,20,24,25,27,32,39. 35 visual chart pages (617 printed labels), nine native pages (177 exact native tokens, 138 monthly and 39 demographic positions). 30 metrics; 422 new, 327 used, 45 commercial. Original coordinate/image provenance retained. No OCR, bar-height estimation or interpolation.

Periods 2022–2026. Preserve chart-specific windows (November 2024 p15 eight months; July 2025 p15 three months; September 2026 used prices/segments transfer five months vs request six months where labelled). Twelve 2023 ring labels have no explicit period, nominal report window flagged as inferred. Native 2023 monthly shares are chart-window Jan 2022–Sep 2023, not annual shares; June 2024 used monthly share denominator unspecified. Forty pp positions lack explicit comparison period; ten repeated pp labels across distinct denominators retained. Used-market legend conflict and age denominator ambiguity retained.

## QA

103/104 checks conform (91/92 share sums, 12/12 repeated-label pairs). Original November 2024 p14 registration price shares sum to 97.3% (tolerance 0.25 pp), all five positions flagged; no rescaling. Eleven differing same-window cross-vintage groups (22 positions), 24 repeated-chart flags, 138 unprinted/ambiguous monthly grid slots omitted. Omitted slots are not a count of underlying missing observations. Two new deterministic replays reproduce three export hashes; 24 semantic and three hash mutations rejected per run. Four scripts compile; handoff CRC/member hashes pass. Compared actual 1,942 prior credit rows (R13–R15, pinned export hashes): no page or ID overlap. SQL runner retains frozen R15 body except signature and isolated database/container naming, then appends R16 gates. Actual complete baseline preflight and real SQL pending. Manual replay reproduces frozen labels, not independent pixel interpretation.

Expected 64,169 domestic + 255 comparative = 64,424 / 229, 43 load groups, 112 technical grouped checksums, three negative SQL mutations, exact readback twice and zero repeat inserts, all flags/scopes and previous regression fields, 464 original view rows. 035/036/047 unchanged; 47 canonical migrations. Wrapper retrieves already-certified private assets; no new archive publication.

## Residual

All six edition page inventory (241): 127 selected across R13–R16, 42 context, 72 pending. Other historic Book content, nine monthly gaps, 21 publication hints, 25 unverified dates, full baseline PDF replay and integrated build/restore open. 229 acquired/archived contributing PDFs / 3,960 source pages does not imply exhaustive extraction.

## Post-freeze status — 2026-12-01

Owner cumulative preflight and real SQL PASS, independent remote artifact review PASS. [Review](R16_SQL_REVIEW_20261201.md). Independent original replay remains pending; R15 is last S09. Frozen design and contract above retain their original scope.
