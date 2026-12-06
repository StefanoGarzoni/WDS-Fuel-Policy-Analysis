# Category 4 — real SQL storage sample review (2026-12-06)

**PASS — bounded SQL sample and UNRAE/MASE replay. No new dataset S09.** Owner evidence [ZIP](evidence/WDS_CAT4_STORAGE_GATE_R2_20261206-142500-206102_EVIDENCE.zip), 4018 bytes, SHA256 bfb9ef69c801919517f753119e933c639dfe14434ef5eaa3064af1b485b5d4cf, Git blob 43b390f185147851159a6c5e91f7a1b5f8502261. Independent review of ZIP CRC, exact inventory, all six output SHA256 and byte counts PASS. Eight owner gates PASS; frozen runner SHA f40e4d868984a499f1726afb1ca4e5b75d845580c5638bf2729e55ab1004935e. SQL 16.0.4325.4, image sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f. 549162 positions, 2106 series, 11 flows. All three exact readbacks and both workloads match the frozen local sample QA; SQL execution performed by owner, not independently rerun. No full-size extrapolated benchmark.

| Layout | Rows | Used 8 KiB pages | Load s | Full readback s | Study query mean s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dense | 549162 | 1777 | 17.4 | 3.228 | 0.434771 |
| Hybrid | 325288 | 1270 | 6.881 | 19.432 | 2.973539 |
| RLE | 279849 | 1097 | 6.246 | 14.994 | 2.681508 |

Exact readback SHA 3b0c1947ba98fd6412009c41226a01881d5eb5e2707f145e23f59ea75c9cd1b0. Workloads: 74930 study numeric positions and 12 single-series cells, four runs each; timings include client transfer and hash. Space excludes shared axis/series, indexes beyond benchmark PK and typed projection. RLE uses 38.3% fewer pages but study query is 6.17x slower than dense. Hybrid benchmark also used a range join for numeric values, so does not measure separate direct numeric facts.

## Candidate physical decision

Split hybrid: directly indexed numeric rows with exact native token and nullable lossless decimal projection; separate contiguous missing-token runs. Common source snapshot, series and ordered axis. No extra duplicate analytical payload. Direct numeric view joins axis by equality, reconstruct missing positions only when requested. 42615214 numeric positions + 405782 missing runs expected from frozen full matrices (69917722 positions). Full-size disk, load/readback, numeric projection, constraints, source lineage and analytical joins still must be tested. No silent rounding, no missing-to-zero conversion, no implicit provider merge or regional month TOTAL conversion. Candidate not yet numbered DDL.

UNRAE/MASE replay: quantity equal 76, different 16; percentage equal 15, different 7 at reported precision. Exact comparison report reproduced by owner against pinned R4 and UNRAE CSV. MASE stays primary, no duplication. No new raw acquisition needed for this comparison.

Next: cumulative Cat4 SQL-ready normalization and physical implementation, remaining historical/document scope and filtered publication; integrate with main only at coordinated migration allocation. Category remains 1/7 S09.
