# EAFO normalization review — 2026-11-27

**Historical S06 review; S07–S09 subsequently passed (2026-11-29).**

| Check | Result |
| --- | --- |
| Frozen archive CRC/SHA and manifest references | 2/2; 666/666 |
| CSV URL occurrences / unique hashes | 470 / 436 |
| Physical value readback and unique keys | 11,583/11,583; 0 duplicates |
| Numeric states | 8,401 positive, 244 real zero, 221 negative growth, 2,717 blank |
| Label repairs | 328 positions: only exact mojibake strings â‰¤ / â‰¥ to ≤ / ≥; original header retained |
| AFIR growth | 1,790/1,790 adjacent quarter matches within rounding tolerance; 17/1,584 YoY |
| Legacy annual growth | 206/206 YoY |
| Annual power-class sums vs Q4 | 398/398 complete matches; 78 partial skipped |
| EU27 aggregate | 33/34 complete; one legacy 2019 residual -25,075; 30 partial |
| Replay | Two full original CSV normalizations byte-identical; third preflight matches frozen hashes |
| SQL candidate | 436 shared snapshots; 470 documents; 10,527 infrastructure cells; 1,056 companion cells; 952 quarterly view rows expected; six Italy Q4 / Ember annual BEV flow pairs expected |

Target power scale, vintage conflicts, source publication dates, HDV and monthly-history gaps documented in [discrepancies](DISCREPANCIES.md). No original numeric changes. Source-native comparative observations not assumed time-compatible. All numeric counts are integral and nonnegative except growth rates. Decimal values exact to source scale. [Frozen hash manifest](processed/sql_candidate_manifest.json). Owner SQL proof subsequently passed; see [certificate](CERTIFICATION.md).

## Final independent evidence review

Owner terminal proof: preflight, two exact imports and all analytical/rollback checks PASS. Reviewer rehashed both original ZIPs and 666 manifest objects, independently parsed all 470 original CSVs (436 byte hashes), recomputed all 11,583 value states and per-family counts, and verified the local Ember bytes. Owner output hashes match frozen manifest. Git Python SHA-256 exact; all three DDL hashes match the Windows CRLF representation of canonical LF text. No SQL rerun by reviewer; no independent second retrieval from EAFO. [SQL proof](processed/sql_integration_evidence.json) · [Review](processed/s09_review.json).
