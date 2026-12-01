# UNRAE R10 — historical EV/hybrid printed chart labels (2026-11-30)

**Historical S06 candidate; subsequently certified in [R10 S09](CERTIFICATION_R10.md).** [Current R9 S09](CERTIFICATION_R9.md) · [Frozen contract](recovery_20261130/r10_contract.json) · [R3 original review archive](recovery_20261130/r3/github_review_archive_manifest.json).

## Inputs and selection

Pinned private Release 812472192 (89,050,817 bytes); full local archive SHA-256, CRC and 31 member hashes verified each replay. Seven previously unused original Book PDFs; each SHA-256/size/date checked against document_inventory. Original bytes already archived in baseline Release 811775968. Existing 215 Git snapshot identities checked for collisions: zero. No new raw bytes. Selected pages have native commentary but raster chart images; no native numeric chart table found on these pages. Visual transcription of explicitly printed values only, no OCR or bar-height estimation.

| Edition | PDF prefix | One-based hybrid/EV pages | Positions | Publication date |
| --- | --- | --- | ---: | --- |
| 2013 variant 1 | 06fe8d53 | 10/11 | 19 | 2014-01-17 |
| 2013 variant 2 | 1c68bb73 | 10/11 | 19 | 2014-01-17 |
| 2014 | 60375892 | 11/12 | 24 | 2015-01-22 |
| 2015 | 806f142d | 10/11 | 40 | 2016-01-22 |
| 2016 | a839b295 | 10/11 | 48 | 2017-01-24 |
| 2017 | 025111bc | 8/9 | 56 | 2018-02-12 |
| 2018 | b3600004 | 8/9 | 72 | 2019-02-05 |
| Total | Seven identities | 14 charts | 278 | |

76 count positions, 74 share positions, 68 printed year-on-year changes, 26 gasoline hybrid and 26 diesel hybrid components, eight plug-in subset counts. Year coverage 2010–2018. Do not equate historical hybrid label with modern HEV-exclusive definition or add plug-in subset to totals. Ten selected-grid positions absent or clipped omitted, including 2010 electric share in each 2013 variant; no imputation.

## Evidence and discrepancies

Source identity SHA-256, one-based page, table key, logical metric row/year column; bbox is the entire chart image region, not a native word bbox. QA records chart bbox, embedded image xref, decoded MD5, dimensions and each image part bbox. Decoded image digest supplements original PDF SHA-256, not a security substitute. Every position flagged manual_visual_printed_label;chart_region_bbox. Two 2013 variants have identical decoded chart parts for both charts, all 38 positions also flagged identical_chart_variant. Preserve separate PDF provenance but do not count these as independent observations. Manual reading from rendered charts is the basis of the frozen transcription; deterministic replay verifies source/image identity and reproduces frozen labels, not independent pixel interpretation. No claim that all chart contents were extracted.

21 differing kind/metric/year groups across report editions, e.g. EV counts 2014 1,097 vs 1,100, 2016 1,375 vs 1,377, 2017 1,965 vs 2,020; hybrids 2013 14,926 vs 15,156 and 2017 66,255 vs 66,361. Preserve original values and vintages. 84 checks (58 same-chart growth comparisons and 26 hybrid gasoline+diesel sums); 83 within tolerance/exact, one discrepancy: 2017 Book hybrid growth for 2016 prints 47.4%, counts imply 47.84668883%; retained with flag. First-year growth when previous year absent not independently reconciled; do not impute.

## Validation and integration

278 unique cell IDs and logical physical keys, seven noncolliding new report snapshots, 14 chart regions, six metric types, 51 technical grouped checksums. Two identical local replays, three identical exports each. 13 adversarial validation mutations and three export hash mutations rejected; four new Python scripts compile, package CRC and member identities match. Full prior baseline preflight and real SQL not run in reviewer environment. Owner wrapper fetches pinned R3 original archive, verifies scripts and exports, runs frozen R9 regression followed by R10 in the same disposable SQL Server, tests exact readback twice and zero repeat inserts, lineage, 51 grouped checksums, 278 visual flags, 38 variant flags, one discrepancy flag, two negative constraints and full prior fact/view readback. Expected 61,073 domestic + 255 comparative = 61,328 / 222, 464 original view rows, 40 Ember / 80 MASE pairs, 40 MIT / 51 R6 / 211 R7 / 48 R8 / 27 R9 technical grouped checks. 035/036/047 unchanged, 47 canonical migrations. No new DDL.

## Remaining

223 acquired PDFs / 3,719 pages, currently 215 contributing; after R10 S09 expected 222, one unused Experian/UNRAE financing report (8a19f7d5). Contributing identity coverage is not content coverage. The 18 previously inventoried quantitative textless panels are separate from these 14 chart pages and remain open. Other native/raster Book charts, remaining press content, finance metrics, nine historical monthly powertrain gaps, 21 publication hints, 25 unverified contributing publication dates, full baseline PDF replay and integrated build/restore remain open. No full-source or category closure claim.

Certification transition (2026-12-01): owner joint SQL PASS, independent remote artifact verification and two fresh frozen-transcription replays PASS. 222 contributing identities, one unused finance PDF, 61,328 combined cells. See [certificate](CERTIFICATION_R10.md). Replay does not independently reread pixels. Original frozen contract retained.
