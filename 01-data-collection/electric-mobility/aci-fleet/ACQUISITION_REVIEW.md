# ACI acquisition review — 2026-11-26

[Dataset](README.md) · [Aggregate evidence](processed/acquisition_profile_summary.json).

| Gate | Result |
| --- | --- |
| Owner ZIP | SHA-256 `89ece425a56aa7e5d3bdc4b641189b099aefea51169502be7f0bd9e92753e26e`; CRC PASS; 237 members |
| Manifest | 236/236 SHA-256 and byte-size matches (4 HTML + 232 attachments) |
| Archive traversal | 350 file members, 350 unique hashes, depth 2; no ZIP/RAR read errors |
| Selected workbook screening | 59 attachment roots; 222 members/standalone files; 96 XLS/XLSX attempted, 88 readable; 1,520 XLS and 1,340 XLSX sheet samples, 1,919 ODS sheet names |
| Core stock | 2,398 sheets in 24 owner-based archives; 73 sheets in 2025 user archive |
| Fuel table | 24/24 national category × fuel tables identified. 15 printed passenger-car totals exposed and equal component sums; nine totals not exposed by FreeXL, not asserted missing. |

Preliminary scripts [aci_profile.py](aci_profile.py) and [aci_inventory.py](aci_inventory.py) were run locally on Linux. First 10 rows only; ODS names only. Nested ODS archive data, seven historical Annuario XLS readers and one ancillary ANFIA XLS need further profiling. No complete observation census. All 232 original attachments remain local, with exact manifest and checksums; upload/redistribution review pending.

National fuel coverage extends to 1997 via an original ACI methodological note already acquired, not an inferred time series. See [historical recovery](gap-recovery/README.md) and [discrepancies](DISCREPANCIES.md).

## 2026-11-27 historical recovery

Recovery ZIP SHA-256 `412b4606418ce49291f8619a75b287123589ec027913c828f33ba72dfafe61b1`: CRC PASS, 4/4 manifest attachments verified. Historical workbook SHA-256 `e77a067949048c422e4492dc3402eaeeb1e52c49a35823ac2f41deca6377dead`; metadata and catalogue acquired. Offline xlrd 2.0.2 wheel hash pinned and verified. Both historical stock sheets extracted (11,880 positions). Eight Annuario XLS editions 2007–2014, 233 sheets, now readable. Scoped national fuel matrices and Annuario regional counts extracted (17,907 positions). See [checkpoint](processed/historical_recovery_summary.json). Full technical/territorial stock scope not yet extracted.

## Early comparison and territorial review — 2026-11-27

`WDS_ACI_EARLY_COMPARISON_20261127_093221.zip`: SHA-256 `9ce86cf6be7c4c26283dc59b98763aaddb9766524cbf2993b9f143483751d5b5`, CRC PASS; ISTAT PDF SHA-256 `035985f419d9383f2298d023a6763ce22b625ffe82e5b74f156c3f7bff0b0041`, 7,564,122 bytes / 99 PDF pages, manifest verified. MIT request failed TLS certificate verification. [Gap review](gap-recovery/README.md).

[Territorial profile summary](processed/territorial_profile_summary.json): 134 standard-layout and five legacy COPERT sheets extracted; 476,242 numeric-containing rows, 5,342,085 selected value positions. This is a source-coordinate intermediate, not exhaustive sheet census or a final normalized fact table. Exact physical headings and source values retained; semantic row hierarchy and independent read-back QA still pending.

## Frozen normalization

Full selected-workbook inventory and source-coordinate QA completed; [normalization review](NORMALIZATION_REVIEW.md) and [manifest](processed/sql_candidate_manifest.json). The previous profiling counts are historical checkpoints, not additive. SQL pending.

Final [S09 review](processed/s09_review.json) independently verified the frozen archive/export hashes again, ZIP part CRCs, delivery and repository code correspondence, and real owner SQL proof. See [certificate](CERTIFICATION.md) for the defined scope and remaining limitations.
