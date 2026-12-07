# Category 5 — S02 decisions for `gdelt-news` (2026-12-04)

[Category](README.md) · [S01 decisions (D3, D8-D11)](S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md) · [gdelt-news](gdelt-news/README.md)

This file records an owner decision taken on 2026-12-04 on questions Q1-Q5 of the `gdelt-news` S02 assessment ([README](gdelt-news/README.md), "Questions for the owner"). It does not change D11.

**D12: settled 2026-12-04 by the project owner. The recommended option (a) of each of Q1-Q5:**
- **Q1 (a):** the 1.0/2.0 boundary is set by source file. GDELT 1.0 daily files run up to `20150218.export.CSV.zip`, and 2.0 files start from slot `20150219000000`. The 2.0 files of 2015-02-18 are listed as excluded. No day is lost, because 1.0 covers 2015-02-18 ([GN-001](gdelt-news/DISCREPANCIES.md)).
- **Q2 (a):** an F2 record matches when a D11 theme is in `V1THEMES` or `V2ENHANCEDTHEMES` and `IT` is the country field of a block in `V1LOCATIONS` or `V2ENHANCEDLOCATIONS`. The field that matched is recorded.
- **Q3 (a):** F2 rows from 2015-02-18 to 2015-03-01 12:00 UTC are kept, flagged with GN-002 and excluded from default analyses.
- **Q4 (a):** the two master file lists (over 100 MB each) are kept as original bytes in GitHub Release assets of this repository, with SHA-256 and asset ID in the manifest. They are file indexes, not the unfiltered feed, so this stays within D11/G3 (a). The upload itself is done only when the owner asks for it.
- **Q5 (a):** the bounded pilot runs first. The full F2 run, about 7.18 TB compressed, is decided by the owner afterwards, using the measured throughput.
