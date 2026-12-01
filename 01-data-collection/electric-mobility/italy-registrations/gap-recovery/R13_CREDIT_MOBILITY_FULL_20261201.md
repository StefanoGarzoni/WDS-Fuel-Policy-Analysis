# UNRAE R13 — Credit & Mobility full report selected charts (2026-12-01)

**Historical S06 candidate; certified in [R13 S09](CERTIFICATION_R13.md).** [Current R12 S09](CERTIFICATION_R12.md) · [Frozen contract](recovery_20261130/r13_contract.json).

## Original and identity

[Official article 7529](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7529/osservatorio-credit-mobility), published 2026-02-19, Jan–Dec 2025 reference period. [Original PDF](https://unrae.it/files/Osservatorio%20Credit%20%20Mobility%20-%20Febbraio%202026%20-%20finale_6996d806a9b29.pdf). Owner quarantine ZIP `WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip`, 1,651,904 bytes, SHA-256 `944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8`. CRC and three-member inventory verified; PDF 1,996,828 bytes, SHA-256 `5b4667d17ace8791779a008c84f53515650f61c03645795d86bc9b60a0f175bc`, manifest and rendered cover match. 41 pages, p1 logo-only cover, p2 native title and month. Explains prior native-title rejection; distinct from R11 press release. Checked all 223 prior snapshot IDs on main: no collision. One new verified source, pending private archive and SQL. Site copyright reserved; no open redistribution license established. Owner wrapper checks private repository, retains exact ZIP as private research archive, creates immutable Release tag `electric-mobility-unrae-credit-mobility-20260219` if absent, never overwrites an existing mismatching asset. Requires asset digest, size and fresh byte readback; candidate retains manifest with IDs. No public redistribution right inferred.

## Selection

All 41 pages visually screened by rendered contact sheets; selected chart images inspected enlarged. 16 selected chart pages / 18 graphs; 16 additional chart pages and 2 summary-prose pages pending; 7 context pages. Chart graphics are image-embedded, not native tables. Frozen manual transcription of printed labels only, no OCR or bar-height estimation; chart-region bbox, embedded image digest and logical row/column. All 289 selected values numeric.

| PDF pages | Scope | Positions |
|---|---|---:|
| 10–15, 19–20 | New/lease/rent: gender, age, duration, price, balloon, fuel, segment | 146 |
| 24–27, 31–32 | Used: gender, age, duration, price, fuel, segment | 113 |
| 38–39 | Commercial: duration, requested amount | 30 |
| Total | 16 pages / 18 charts | 289 |

2024/25 observation periods, 72 Jan–Nov flags; 2025 report vintage, publication in 2026. Preserve vehicle-price vs requested-credit amount, requests vs registrations/transfers, no grant or disbursement assumption. Shares separate from source-reported changes and pp; ECV subtotal overlaps BEV/PHEV+Rex; age denominator not specified; literal balloon amount bins not inferred as exact intervals. Eight used-chart positions with printed legend “Immatricolazioni” flagged instead of silently relabeling as transfers. Ten pp values on p27 identical in both series, comparison period unspecified. P14 prose 47% vs chart 6.5+39.9=46.4% for vehicle price up to EUR 25k, 2 flagged positions; retain chart, no correction. P26 five conditional growth checks based on same-denominator assumption with page 4 total request growth +4.5% and printed rounding; four within tolerance, 4–5-year category printed +1.2% vs conditional interval +1.4586 to +2.5442%, all 15 duration-chart positions flag uncertain growth basis. No claim that identical denominator is established. P32 B-BERLINE growth label overlaps category text: omit exactly one grid position. No imputation.

## QA and integration

Two independent runs reproduce frozen transcription and original image identities, **not independent pixel interpretation**. Three identical export hashes each; 40/40 distribution/subtotal checks, separate conditional comparisons; 29 metric names, 38 technical grouped checksums. 16 validation mutations plus three export hash mutations rejected. All four scripts compile, package CRC/member pins pass. Combined preflight fixture uses real R13 data with simulated prior 61,433 domestic / 255 comparative / 223 snapshot context; rejects cross-table ID and prior snapshot collisions. Archive create/existing/mismatch and optional acquisition success/dedup/failure exercised with simulated services; actual remote archive publication, prior baseline preflight and SQL pending. Retained R12 SQL body except signature and isolated database/container naming. Joint SQL expected 61,722 domestic + 255 comparative = 61,977 / 224, 34 load groups, exact readback twice and zero repeat inserts, 38 R13 aggregate checks, 3 negative constraint checks, all semantic flag counts and full prior regression. 464 original view rows, 40 Ember / 80 MASE pairs. 035/036/047 unchanged, 47 canonical migrations.

## Residual and new acquisition candidates

Pending chart pages: 6–9 (monthly new/lease/rent), 16–18 (new regional), 22–23 (used monthly), 28–30 (used regional), 34–37 (commercial regional). Pages 3–4 summary prose and one obscured p32 label remain review candidates. No full-report or category closure. Other public official edition articles identified from [index](https://unrae.it/pubblicazioni/osservatorio-credit-mobility) and search:

| Article | Listed publication date / hint | Data period |
| --- | --- | --- |
| [6483](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/6483/osservatorio-credit-mobility) | 2023-11-09 | Jan–Sep 2023 |
| [6758](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/6758/osservatorio-credit-mobility) | 2024-06-17 | Jan–Apr 2024 |
| [6956](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/6956/osservatorio-credit-mobility) | 2024-12-03 | Jan–Sep 2024 |
| [7253](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7253/osservatorio-credit-mobility) | 2025-07-21 | Jan–Apr 2025 |
| [7771](https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7771/osservatorio-credit-mobility) | 2026-09 (month hint) | First half 2026 |

No full original bytes yet for those editions. Optional owner retrieval after R13 candidate push collects bounded official PDFs and cover previews into single quarantine ZIP with provenance/hashes; duplicate bytes deduplicated, distinct variants retained, no automatic archive or SQL load. Previous source universe: 223 PDFs / 3,719 pages, all contributing. R13 verified additional original raises acquired identities to 224 / 3,760 pages, 224 contributing expected only after S09. Nine monthly observation gaps, 21 legacy publication hints, 25 unverified dates, other content, full baseline replay and unified build/restore remain open.

Certification transition: owner private Release retrieval and SQL PASS; independent remote artifact verification and frozen-transcription replays PASS. 61,977 / 224. [Other editions review](recovery_20261130/r13/other_editions_review.json).
