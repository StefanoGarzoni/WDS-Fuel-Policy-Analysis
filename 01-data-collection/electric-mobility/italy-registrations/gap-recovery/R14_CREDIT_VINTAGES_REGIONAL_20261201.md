# UNRAE R14 — Credit vintages and regional charts (2026-12-01)

**Historical S06 candidate; certified in [R14 S09](CERTIFICATION_R14.md).** [Current R13 S09](CERTIFICATION_R13.md) · [Frozen contract](recovery_20261130/r14_contract.json).

## Sources

All six official originals independently checked against archive bytes, PDF SHA-256, page count and title. Publication dates refer to official articles, not necessarily cover month. Five additional identities do not collide with 224 prior certified source snapshots.

| Edition | Article | Publication | Pages | R14 positions |
| --- | --- | --- | ---: | ---: |
| September 2023 | [6483](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/6483/osservatorio-credit-mobility) | 2023-11-09 | 36 | 93 |
| June 2024 | [6758](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/6758/osservatorio-credit-mobility) | 2024-06-17 | 41 | 96 |
| November 2024 | [6956](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/6956/osservatorio-credit-mobility) | 2024-12-03 | 41 | 96 |
| July 2025 | [7253](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7253/osservatorio-credit-mobility) | 2025-07-21 | 41 | 93 |
| February 2026 | [7529](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7529/osservatorio-credit-mobility) | 2026-02-19 | 41 | 197 |
| September 2026 | [7771](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7771/osservatorio-credit-mobility) | 2026-09-03 | 41 | 93 |
| Total | | | 241 | 668 |

Exact three archives pinned in contract. Existing February Release asset 817433862; two additional archive tags pending. No public redistribution right inferred. Private repository required. Existing asset must match pinned name, digest and size; never overwrite mismatches. Fresh byte retrieval before SQL. Retry archive has four originals; September archive has one original with two equivalent URL records.

## Selection and semantics

471 positions from five standard charts per new report: new-car request duration, new registration fuel shares/change, used request duration, used transfer fuel shares/change, commercial request duration. 197 regional positions from February pages 16, 28, 34, 35, 36 (40/39/39/40/39). Total 30 selected pages/charts, 12 metrics; 235 new, 240 used, 193 commercial. 174 native numeric labels with word bbox on nine pages; 494 frozen manual printed labels with chart bbox on 21 pages. No OCR or bar-length estimates.

Periods: September 2023 and November 2024 Jan–Sep; June 2024 new Jan–Apr, used/commercial Jan–Mar; July 2025 Jan–Apr; September 2026 duration/new fuel Jan–Jun, used fuel Jan–May. Read chart legends rather than assign title-wide period. Used-duration series order changes after 2023. February regional chart p35 transfers Jan–Nov; p34 provisional; p28 used growth and p36 commercial request growth only year labels (nominal annual bounds, full-year scope not established). 157 printed growth positions have uncertain basis; not derived from shares. 471 partial-year flags, 40 Jan–Nov, 78 year-only, 39 provisional. Three overlapped labels omitted: Lazio request growth p28, Toscana commercial registration growth p34, Valle d'Aosta commercial request growth p36.

17 same-window differing share groups (34 flagged positions), e.g. 2023 Jan–Sep new duration 2–3 years 18.8 vs 37.6; 2024 Jan–Apr gasoline 31.1 vs 30.8. Retain all source vintages; normalize label variants only for QA grouping. No causal inference or corrected values.

## QA and integration

77/77 arithmetic checks pass. Two deterministic replays from exact archives, three identical exports each; 18 semantic and three hash mutations rejected; four scripts compile. Archive create/existing/mismatch tested using simulated services. Replay checks original identity, native label coordinates and frozen manual transcription reproducibility, not independent manual pixel interpretation. Actual full prior preflight, private publication and SQL pending.

Expected 62,390 domestic + 255 European = 62,645 / 229, five new snapshots, 37 load groups, 60 R14 grouped checksums, three negative SQL mutations, exact readback twice and zero repeat inserts, prior proof regression and 464 view rows. 035/036/047 unchanged; 47 canonical migrations.

## Residual

February: 21/32 chart pages selected across R13 and R14; remaining pages 6–9, 17–18, 22–23, 29–30, 37; summary prose p3–4 and one obscured R13 label open. Five other editions: five selected charts each, other pages not extracted. Total 229 acquired identities / 3,960 pages, 224 certified before R14; full content coverage not claimed. Nine historic monthly gaps, 21 hints, 25 unverified original dates, full baseline replay and unified build/restore remain open.

Certification transition: both new private Releases published; all three credit archives freshly retrieved by owner. Independent remote artifact checks and two local normalization replays PASS; SQL owner PASS. 62,645 / 229. [Evidence](recovery_20261130/r14/fresh_release_retrieval.json) · [Review](recovery_20261130/r14/s09_review.json). Frozen contract retained.
