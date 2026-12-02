# Eurostat electricity — complementary normalization checkpoint (2026-12-02)

**S06 candidate, not S09.** [Acquisition audit](POST_S09_REVIEW_20261202.md) · [Exact QA pins](complementary_candidate.json) · [Normalizer](prepare_complementary.py).

Owner package 547,554 bytes; SHA-256 `13f15cce7628eb8a912730055a0d7bd684fd3a9765501834d06d5b1a78ec063d`, ZIP CRC and all four object hashes independently verified. Household 204 refresh identical (compressed and decoded); do not duplicate. Three complete original rectangular datasets acquired:

| Dataset | Series | Physical cells | Numeric | Explicit missing |
| --- | ---: | ---: | ---: | ---: |
| 205 non-household | 3,729 | 287,133 | 95,895 | 191,238 |
| 204_c household components | 12,704 | 114,336 | 65,486 | 48,850 |
| 205_c non-household components | 17,046 | 153,414 | 78,997 | 74,417 |
| Total new | 33,479 | 554,883 | 240,378 | 314,505 |

All 43 geo codes per dataset; no physical duplicates or malformed cells. Preserve 59,026 numeric zeros and 2,234 negative values, original tokens, flags including @C, exact source row/column and dimension order. Both component datasets have four currency codes (EUR/NAC/NAT/PPS); do not equate NAT and NAC or silently map band codes KWH_LE15000 / MWH_LE149999 to other codes. No invented unit field in annual raw exports. EUR non-household target 2019-S1–2026-S1: 1,257/1,260 numeric positions; three missing DE highest band 2019-S1 across tax levels. Annual energy and network components have complete 36 medium-band EUR country-year values each per consumer class (2017–2025); VAT lacks DE 2017/18. Keep gaps, no inference or sum of overlapping allowance/tax components. Source-specific annual price components are not simple averages of semester prices.

Two fresh local normalizations byte-identical; reverse source locator checks 554,883/554,883; source hash mutation rejected for all three. Decoded CSV pins in candidate JSON; use decoded hashes for cross-platform gzip compatibility. No real SQL yet. Expected cumulative 793,968 physical cells / 324,303 numeric before any further historical findings. Retain separate source IDs and tables for non-household semester prices and annual components (shared component fact keyed by source ID and actual dimensions). Existing 030/031 unchanged: adding non-household TOT_KWH into original table would pollute household view. No migration number reserved before final design and current main check.

## Residual historical acquisition

Both legacy API codes returned 404. The downloaded methodology HTML does contain two direct historical price annex links ending in .gz; collector's extension filter missed them (annex_candidates=0). Correct filter; acquire only these two exact links with original archive validation, no repeat of other downloads. Direct reviewer request failed DNS. Historical transmission/distribution allocation remains deferred as low materiality. Compare historical originals against merged baseline before claiming closure; no assumption of new coverage. One cumulative actual SQL gate after annex disposition. No certification or original Release publication claimed yet.

Targeted [annex collector](recover_historical_annexes.py): local fixture tests passed (gzip success, 404, 429 stop), SHA-256 `1c3059031884d583a1d836f2cbfdaf2f4be7d1650d890ba2dcd8afbabf2f0ca5`. Exact two links, no other downloads; original package hash required. Live acquisition pending.

## Subsequent outcome

Both historic annexes were recovered. [Final cumulative candidate](FINAL_CANDIDATE_20261202.md) supersedes this preliminary scope and records the three-table design and final SQL gate.
