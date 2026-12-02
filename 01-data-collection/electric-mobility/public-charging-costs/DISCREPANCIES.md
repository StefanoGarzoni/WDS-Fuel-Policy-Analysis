# MIMIT charging price reports — discrepancy register

**S09 review complete for selected extraction scope; source observations unchanged.** [QA](processed/qa_summary.json) · [Source inventory](processed/source_inventory.json)

| ID | Finding | Treatment |
| --- | --- | --- |
| MIMIT-01 | Five 2025 indexed URLs returned 404 on both official paths | Wayback official-URL captures retrieved, archive hashes, capture timestamps and URLs retained; current-source binary equality unverified. |
| MIMIT-02 | No indexed reports before August 2025 or after September 2026 in frozen index; speculative URLs returned 404 | Not proof of no publications. November 2024 onward observations recovered from retrospective plots. |
| MIMIT-03 | August 2025 stddev plot stops at May 2025; August/September 2026 plots start January 2025 | Preserve observed axis ranges; no invented months. |
| MIMIT-04 | Raster charts vs printed text/vector source | All vintages p2/8 and p6/7; endpoint p3–5 manual labels/extrema; 36 intermediate raster charts and four p9 raster charts still pending. Manual readings not independently retranscribed. |
| MIMIT-05 | Approximate values and multiple vintages | Preserve physical facts, separate latest exact/estimate views. 84 same-edition checks within 0.008 EUR/kWh; 227 PUN groups within 0.006; 186 extrema groups within 0.02. No silent repairs. |
| MIMIT-06 | Release dates and reuse rights not fully verified | Do not treat PDF metadata or Wayback capture as first publication; retain originals/exports locally; no blanket redistribution claim. |

R1 test-only repair: the initial real SQL run passed all three table loads but failed the MASE temporary-table join (collation 468). R1 sets both temporary text keys to `Latin1_General_100_BIN2`; all SQL gates passed without DDL or export changes.

Category recovery: complete the outstanding raster scope, seek primary structured tables and latest releases, compare earlier/later vintages and recertify additions. Working digitization allowances are not statistical confidence intervals or independent accuracy guarantees.

MIMIT-04/05 post-S09 disposition: 40 series, no internal calendar gaps, 32 complete 23-month target series, six complete exact mean-price series, 477 repeat groups (324 differing values; vintages/methods retained), no exact mean-price conflicts. Defer redundant raster vintages; originals preserved. [Audit and final conditional gate](gap-recovery/POST_S09_REVIEW_20261201.md).

MIMIT-01/02 bounded refresh: October 2026 original recovered; five old live URLs and both November probes still 404. Prior archived captures retained; absence of indexed November is not proof of no publication. MIMIT-04/05 October-only selection: 45 physical positions, repeated historic vintages deferred; [candidate](gap-recovery/OCTOBER_CANDIDATE_20261201.md). SQL pending.

MIMIT-01/02/04/05 post-S09 selected disposition: October added; November and five archived URLs 404, 40 repeated raster vintages deferred, approximate values and provenance flags retained. [Certificate](gap-recovery/CERTIFICATION_POST_S09.md). No further marginal search intended.
