# ACI fleet — bounded post-S09 review (2026-12-02)

**P01 preliminary audit complete from frozen QA and certificate; owner direct audit and acquisition pending.** Existing stock S09 unchanged. [Baseline certificate](../CERTIFICATION.md) · [Collector](collect_post_s09.py).

| Baseline layer | Frozen census |
| --- | ---: |
| Typed core positions (ACI / ISTAT comparison) | 30,485 (29,927 / 558) |
| Numeric / blank / dash / whitespace / negative | 28,978 / 1,436 / 21 / 49 / 1 |
| Source snapshots / sheets / workbooks | 63 / 3,969 / 124 |
| Populated source rows / cells including formulas | 4,194,257 / 26,801,148 |
| Source-native matrix positions / numeric | 15,576,021 / 11,338,211 |
| Final matrix residuals | 37 |

Do not sum overlapping layers. Existing SQL exact readback twice and zero repeat inserts for all six tables, 10 historic/owner overlap values, seven Ember annual comparisons, 890 ODS/XLSX fuel positions matched (12 whitespace/blank differences). No complete second original extraction claimed. Owner collector verifies the three core CSV hashes, key uniqueness, lineage, value/state census, annual owner coverage, historical gaps and reports physical/semantic repeat and differing-value groups (diagnostic, not automatic deduplication). This audit has not yet been executed against the full frozen CSVs in this review.

## P02 historical disposition

National stock continuous 1978–2025; six gaps in 1970, 1972–74, 1976–77. Existing ISTAT tax-paid comparison covers those years, but differs in definition. [ACI historical source](README.md) and [discrepancies](../DISCREPANCIES.md); pre-1983 tax-based statistics are not necessarily comparable to later PRA stock. No verified equivalent original for six missing years located in bounded public review. Retain gaps; do not splice. Early 2005 image-only note is redundant in temporal coverage, not worth a new extraction solely to duplicate 2004/2006 note series. MIT TLS failure remains documented, no insecure bypass. Preserve 37 residuals, negative count and missing 2023 ALTRE; no arbitrary correction. Exhaustive model/municipal semantic mapping deferred because original cells and selected matrix are already preserved and the research does not require that granularity. Revisit only material analytical need.

## P03 material new coverage

Annual deregistrations and their age, category, geography and cause dimensions can inform turnover/scrappage analysis; total deregistrations are not scrappage. Reuse annual Autoritratto deregistration archives and Annuario chapter 4 spreadsheets already in the 232-attachment original archive. No duplicate acquisition. Also acquire official [Auto-Trend](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/auto-trend/) monthly publication series, to support timely policy/event comparisons:
- [2000–2019 historic series](https://aci.gov.it/app/uploads/2025/02/Auto-Trend-serie-storica-2000-2019.pdf);
- [December 2022 report](https://aci.gov.it/app/uploads/2024/05/Auto-trend1222.pdf);
- [December 2025 report](https://aci.gov.it/app/uploads/2025/12/autotrend-12-25.pdf);
- fresh index discovery of latest 2026 report, with [November-labelled fallback](https://aci.gov.it/app/uploads/2026/11/autotrend-11-26.pdf).

Actual month coverage and table grain pending original review, no assumption of continuous coverage or date from file name. First registration flows already available in Ember/UNRAE; do not duplicate indiscriminately. Source-specific first registrations may be used for reconciliation. Preserve source vintage, flow vs stock and reporting basis, explicit reasons and denominators. Prefer selected useful flow dimensions rather than exhaustive extraction of ancillary tables. ER design after inspection; no new migration or source IDs until actual normalization. One cumulative actual SQL gate after all selected additions; baseline regression and integrated build/restore remain separate.

## P04 single owner handoff

Collector standard library only, pinned archive identity and CRC, selected member hashes, official HTTPS allowlist, bounded 429 stop, fresh index and selected PDFs. Fixture self-test and compile passed. Reviewer direct source DNS failed; large pinned private original cannot be downloaded in reviewer environment. Owner uses cached original or authenticated gh Release retrieval (270,334,689 bytes), then emits one review ZIP with selection manifest, stock audit and source originals. No SQL yet. All new data still unverified until package review. Script SHA-256 `b6618becd0b99f62475b3463e9b73f01622100d03e6ca33eb52c5d2a8a481108`, Git blob `81a831e07686c981051bdc4689ee311e7a967e6b`.
