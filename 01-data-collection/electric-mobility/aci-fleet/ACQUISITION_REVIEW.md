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
