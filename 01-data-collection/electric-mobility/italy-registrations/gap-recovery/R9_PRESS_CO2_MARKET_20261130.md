# UNRAE R9 — press CO2 bands, channels and market infographic (2026-11-30)

**Historical S06 candidate; subsequently certified in [R9 S09](CERTIFICATION_R9.md).** [Current R8 S09](CERTIFICATION_R8.md) · [Frozen contract](recovery_20261130/r9_contract.json) · [R3 review archive](recovery_20261130/r3/github_review_archive_manifest.json).

## Inputs and selection

Pinned private Release 812472192 (89,050,817 bytes). Exact local archive SHA-256, CRC and all 31 member identities validated on each replay. Four previously unused PDFs; original bytes already retained in base Release 811775968 and copied byte-identically into R3 review transport. All four PDF hashes/metadata verified against document_inventory; no collision against 211 Git snapshot IDs. Native numeric tokens and bounding boxes from PyMuPDF 1.26.7, visual render review of seven selected pages; no OCR or graph-height inference.

| Original | SHA prefix | PDF pages | Positions | Publication date |
| --- | --- | --- | ---: | --- |
| December 2018 press, stock of self-registrations by fuel | a3c53c4e | 3 | 18 | 2019-01-02 |
| November 2020 press, monthly/YTD CO2 bands by channel | d4a72683 | 2 | 192 | 2020-12-01 |
| December 2020 press, monthly/YTD CO2 bands by channel | 91cead0d | 2 | 192 | 2021-01-04 |
| December 2024 press, market/user/fuel/electric/CO2/area/fleet infographic | eac6f7b8 | 4–7 | 82 | 2025-01-02 |
| Total | Four new contributing identities | Seven pages, 14 blocks | 484 | |

2018 stock is self-registered vehicles as at 31 Aug 2018, not circulating fleet or monthly registrations. Hybrid children and overlapping totals retained. 2020 tables: count and literal year-on-year % for Privati/Noleggio/Società/Totale, 12 bands/subtotals/total, monthly and YTD windows separately. No inferred measurement protocol or reconstructed prior count. 2024 headline market, method-UNRAE users/fuels and electric counts/shares/changes, annual CO2 and areas (with and without rental), estimated fleet stock shares as of 30 June 2024. Visual labels attached to native values in two raster-labeled rows flagged label_visual. Fleet pie duplicate text tokens at identical coordinates collapsed, two distinct totals retained; no summing repeated totals. Other raster-only waterfall labels, age history and narrative figures not extracted in this selected round.

## Discrepancies

96 internal CO2 channel/band total and subtotal checks pass exactly. Of 48 cross-vintage checks (November YTD + December month vs December YTD), 43 differ: total 1,392,982 vs 1,393,556 (574). Mark corresponding December YTD count cells, preserve all original vintages, no repair. 2024 headline December count 105,715 and channel/fuel sum 107,645 represent separately printed headline and method-UNRAE scopes; latter is a QA-derived denominator, not an extra extracted fact. No causal inference from press commentary. 14 identical-coordinate duplicate PDF text layer tokens collapsed; the two 40,438,000 estimated fleet total labels are distinct printed cells. All 484 selected values numeric, including printed zeros. No artificial observations.

## Schema and tests

Existing 035 fact, shared provenance and 036/047 unchanged. Four new report snapshot rows in each provenance table. Indexed press observations use report_month and source-native month/YTD period dates; stock uses point date with annual family and no report_month. Metric prefixes isolate the 036 monthly EV view. 484 unique physical IDs/coordinates, 484 native token matches, 19 metric types, 27 technical grouped checksums. Two deterministic replays, three identical exports each. 190 arithmetic checks: 147 pass, 43 cross-vintage documented differences. Independent offline validator passed with actual R9 exports, 11 negative mutations and three negative export hash checks; four scripts compile and package CRC passed. No actual full prior preflight or real SQL in reviewer environment. Owner wrapper uses pinned R8 runner semantics and 047 unchanged, runs full R8 regression first, loads R9 in same isolated SQL Server, exact readback twice and zero repeat inserts, lineage, 27 grouped checksums, 43 flag checks, two negative R9 constraint tests and final full prior fact/view readback. Expected 60,795 domestic + 255 comparative = 61,050 / 215; 464 original view rows, 40 Ember / 80 MASE pairs, 40 MIT / 51 R6 / 211 R7 / 48 R8 grouped checks. No new DDL.

## Remaining

223 acquired PDFs / 3,719 pages, currently 211 contributing; after R9 certification expected 215 contributors, eight unused PDF identities (seven Books and one finance report); four press PDFs still have unselected narrative/raster/other content. The 18 quantitative image-only panels remain open, as do other tables, nine historical monthly powertrain observation gaps, 21 publication hints, 25 unverified contributing publication dates, full baseline PDF replay and integrated build/restore. No full-source or category closure claim.

Certification transition: owner joint SQL PASS, independent artifact verification and two fresh replays PASS. 215 contributing identities, eight unused PDFs, 61,050 combined cells; see [certificate](CERTIFICATION_R9.md). Original frozen contract retained.
