# EAFO recovery disposition — 2026-11-30

**Current recovery round certified for selected additions; unresolved source and extraction limitations carried forward explicitly.** [Recovery overview](README.md) · [Dataset discrepancy ledger](../DISCREPANCIES.md) · [Category register](../../gap-recovery/DISCREPANCIES.md).

| Checkpoint | Original material / scope | Certified positions |
| --- | --- | ---: |
| R1/R2 | 470 CSV occurrences, 436 distinct snapshot hashes | 11,583 |
| R3/R4 | 32 original objects, three XLSX + two selected HTML sources mapped; R4 acquired no new object | 5,841 |
| Residual | Eight selected news/PDF documents, printed values only | 136 |
| Combined | 483 documents, 449 snapshots, 12,162 infrastructure + 5,398 companion | 17,560 |

+5,977 physical positions over the original certificate; overlapping source vintages retained. 046 only schema change, no new table. [R3 certificate](CERTIFICATION_R3_EXTENSION.md) · [Residual certificate](CERTIFICATION_RESIDUAL.md).

## Remaining issue disposition

| Register ID | Evidence | Status / next action |
| --- | --- | --- |
| EAFO-013/022/026 | 25 old exact CSV URLs unresolved; two renewed HDV paths 404, Greece 429, 53 R4 jobs remain (52 unattempted, one stopped) | Open, rate-limited; preserve exact attempts and candidates in R3/R4 ZIPs; suspend repetitive direct requests. |
| EAFO-030 | 87 map references: zero exact prior URL matches, four prior paths and 83 paths absent from original CSV corpus. No path overlap with 53 pending R4 jobs. | Open, unacquired map vintages; four prior paths are not equivalence proof. See [comparison](recovery_20261130/residual/comparison.json). |
| EAFO-030 | Official [November 2025 HDV XLSX](https://alternative-fuels-observatory.ec.europa.eu/system/files/documents/2025-12/HDV%20data%20November%202025.xlsx) discovered in original article | Open, not downloaded; publisher contact or ordinary access after rate-limit recovery. |
| EAFO-020/024/028/029 | Eight old NULL Q4 totals have alternative annual workbook sums; Malta Q1 2024 101 vs prior NULL; ten annual residuals retained | Partial recovery, not replacement of old cells. 143/153 annual and 32/32 power-point comparisons agree. |
| EAFO-016/025 | 27 target values differ from workbook formula; older target scale unresolved | Open semantic discrepancy. Actual power now available from dated Q1 2024 and May 2026 sources. No compliance inference. |
| EAFO-027 | 1,113 fleet share fractions rounded by former decimal(20,4) | Resolved by 046, real regression PASS. |
| EAFO-031/032 | Monthly reporting subsets, Belgium preliminary incompleteness, June contextual geography, PDF denominator/date conflicts | Certified handling, source limitations retained. |
| EAFO-033 | 28 HTML pages, 266 configs, 313 numeric paragraph occurrences and 44 PDF pages inventoried; not exhaustive extraction | Open selected extraction: review country-specific prose, relevant exact printed labels and remaining road metrics; do not infer unlabelled chart heights. Vehicle material pp6–24 routed to [UNRAE](../italy-registrations/README.md), [ACI](../aci-fleet/README.md), [IEA Trends](../global-ev-trends/README.md) and [Ember](../ev-registrations/README.md) as contextual candidate evidence; price slides pp33–34 routed to [MIMIT costs](../public-charging-costs/README.md), with unit ambiguity retained. These routes are not certified extractions. |
| EAFO-001/005/012 | Source starts 2012, legacy/AFIR method break, publication dates and full monthly history unknown; latest quarter partial | Source-limited/documented; no pre-source history, no disaggregation. |
| C3-GAP-29/32 | Rights not blanket-verified, integrated DB and fresh retrieval of new artifacts pending | Cross-category final audit gates. |

Do not add these counts as a single missing-observation measure. A map path, publication, reference, job and numeric cell have different grains. The current round can be checkpointed without falsely closing the remaining items. Next scheduled dataset review is UNRAE; carry forward EAFO source-limited and unfinished extraction items into the category final audit. No new requests to the rate-limited site in this checkpoint. No category closure or claim of exhaustive EAFO coverage.
