# Traffic and tourism — R1 audit / R2 targeted recovery (2026-12-05)

**Status:** partial selected acquisition verified; R2 targeted recovery staged. No S03 completion, final normalized fact census or SQL certification. Main checked `55fe199de0f88bb3546d43ce45bab0fd9a54a93d`; no edits to main, no new migration.

R1 archive `WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip`, 175,879,045 bytes, SHA-256 `629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b`. All 69 ZIP members CRC PASS, manifest/receipts exact equality, 86 receipts (78 OK, 8 failed), 66 distinct raw objects, all SHA/size and raw inventory independently verified; 368,059,795 raw bytes. Types: 32 PDF, 10 HTML, 9 ZIP/Office containers, 6 structures, 5 SDMX, 4 compressed TSV. All 9 inner ZIP CRCs PASS. 9 issues include an irrelevant discovered article without selected links. No owner-only raw dependency will be accepted at certification; R1 original publication awaits rights and scope review, including public ANAS PDFs marked internal-use information.

## Actual data and overlap

| ISTAT native flow | Physical positions | Missing | Native frequency A / M |
| --- | ---: | ---: | ---: |
| TUR_11 | 14,730 | 0 | 2,754 / 11,976 |
| TUR_12 | 2,160 | 0 | 720 / 1,440 |
| TUR_13 | 20,169 | 0 | 108 / 20,061 |
| TUR_3 | 480,240 | 149 | 42,498 / 437,742 |
| TUR_7 | 592,802 | 3,191 | 154,052 / 438,750 |

Actual annual and monthly observations coexist even in nominally annual/monthly-labelled flows. Native FREQ authoritative; overall monthly extent 1987-01 through 2026-09. [audit_tourism_native.py](audit_tourism_native.py) two full actual runs, byte-identical [QA](tourism_native_r1_qa.json) SHA-256 `37e0c30490e463eefdec2e5e798edd40eb071aaafeaf952bdd3c4005f0b5fd5e`. All 1,110,101 positions independently read, 625,547 distinct native keys (11 dimensions + period), 484,554 equal repeats (exact token + series and observation attributes), no conflicting keys and no within-flow duplicate series or period. Preserve original physical evidence for all repeats, no multiple fact copies, no inferred unit equivalence or final cross-provider dedup claim. 3,340 missing original positions before overlap removal. Further DSD code validation and exact lineage SQL tests remain.

Eurostat four original TSV owner profiles: road_go_ta_tott 67,673 numeric / 30,499 missing, road_go_tq_tott 267,171 / 260,049, tour_occ_arm 305,015 / 592,245, tour_occ_nim 311,871 / 581,595. Original SHA/size verified; independent full TSV profile pending. Fifth flow metadata valid, data response rejected by prior parser. DSD ESTAT:TOUR_OCC_NIN2M:76.0 exact SHA `be95cbcebf71faa6b417077dbdb7617c4a2f33483bb94e88374a61f1bbfb22ee`, dimensions freq,c_resid,nace_r2,month,unit,geo,TIME_PERIOD. Native annual frequency A with year axis and separate month codes, not a monthly-axis TSV. Confirmed by public catalogue series example. R2 checks exact DSD version/ordered dimensions and codelist membership; retains native years and every month code including aggregate codes; only exact M01–M12 derive calendar-month diagnostic. No converting annual totals to months.

Historical originals obtained: CNIT 2005, 2008, 2022–23, 2023–24 and appendices; MIT 2020–2026 Q2 selected reports; 2009/2010 tourism XLS archives (51 and 52 members), notes and indexes; ISTAT 2026 editorial PDF and actual XLSX (seven figures plus index), including historic 1924–2025 nights series with gaps and scope changes. Preserve exact original units and chart/workbook scale discrepancies until reviewed; no extrapolated levels. Full table profiling and historical coverage audit pending.

## Dispositions and R2

- MIT Q2 2024 failed unescaped URL: alternate official encoded publication URL already acquired in R1 (SHA starts a7dd06160eec); same report label, not a claim of exact bytes at failed alias. No redundant retry.
- Irrelevant PINQuA article: excluded from selected traffic scope, not a data gap.
- Eurostat regional nights: R2 corrected annual-axis parser and exact native code validation; no other TSV or metadata redownload.
- ANAS TGM ZIP + metadata HTTP 503: one bounded retry of original URLs, plus CKAN package metadata endpoint probe. Successful JSON still requires package identity review; no replacement of missing shapefile by metadata.
- Two ANAS archive URLs HTTP 404: do not repeat; seven additional publicly indexed direct monthly PDF URLs (Dec 2024, Apr/Jun/Jul/Aug/Sep/Nov 2025). Public documents may carry internal-use marks; rights and quantitative suitability review required before publication. No claim of continuous ANAS coverage.
- ISTAT historical index HTTP 500 and method non-PDF: bounded retry, official alternate history and glossary PDFs; if index returns, up to 30 matching linked files. If inaccessible retain explicit gap, not invented file links; R1 actual historic workbook remains available.

[recover_traffic_tourism.py](recover_traffic_tourism.py) SHA-256 `9a311144265f6f59aa2f247e3a982c83ecd33c28afdaeb950f2abf7b57396960`, blob `1e91bcdf17ffcca60dc6221b0635db5ba4a9dc92`. Uses unchanged pinned R1 collector module for HTTP/format validation/cache, replaces only regional profile for this delta. Baseline verification of all 66 originals and regional DSD plus eight fixture tests with actual codelists PASS on reviewer Linux; live data and full integrated recovery on Windows not yet run. Output is separate delta archive, original R1 untouched. Return even if partial. No more broad acquisition repeats.

## Publication

Eurostat macro R2 release `cat4-eurostat-macro-s03-20261205`, release 470496204, asset 837489279, target cf9f8ae874a8ab9d157c97522e12505062f9d3cc, 74,878,857 bytes, SHA-256 `55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1`. Owner fresh readback PASS and independent reviewer GitHub API digest MATCH. No reviewer fresh remote binary download. No repeat publication needed. ISTAT controls publication and MASE S09 unchanged. Category 4 remains 1/7 S09; integrated build and main migration-number reconciliation pending.

R2 owner recovery returned all five selected Eurostat data tables across base/delta. [R3 audit and remaining dispositions](TRAFFIC_TOURISM_R3_20261206.md) supersede prior pending regional status. Publication filtered, no further identical retries.
