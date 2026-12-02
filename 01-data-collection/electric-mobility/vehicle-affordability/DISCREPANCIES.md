# Discrepancy Register — IEA Vehicle Affordability

**S09 for defined native annual/chart scopes; real SQL and independent replay review passed.** [Frozen candidate contract](processed/sql_candidate_manifest.json).

| Issue | Finding | Decision |
| --- | --- | --- |
| AFF-01 | No direct CSV download; 33 HTML charts have native embedded data | Preserve source HTML/attributes; extract 29 matrices and five explicit option-series representations (one mixed); no fabricated downloads. |
| AFF-02 | Mixed axes, repeated category labels, negative values, boxplots and ragged rows | Keep physical coordinates and source axis metadata; retain 88 negatives and 134 zeros; separate missing states; 18 absent CSV support cells in mixed spending chart are not extra facts. |
| AFF-03 | 2020 missing everywhere; Italy and France end 2022; Germany through 2025; Spain absent | No imputation or aggregate-to-country backfill. Recover complementary original series in category gap stage. |
| AFF-04 | 3,425 API-only sample-sales keys; 1,238 canonical blank geographies; all native unit fields blank | Preserve original tokens; workbook defines MSRP 2025 USD price unit; sample sales scope/unit not national registrations. |
| AFF-05 | 4 PDFs / 790 pages; 136 keyword-hit pages; PDF-only values not fully extracted | Original PDFs preserved inside acquired ZIP. Index candidate pages; additional extraction in recovery. |
| AFF-06 | Government spending chart reports conflicting axis/unit context; expected-model chart global unit percent versus axis available models | Retain labels/values as chart-native; do not assign harmonized unit until source definition reconciled. |
| AFF-07 | Announced models through 2029 and launch/available groups in two other charts | Preserve explicit time status; exclude announcement rows from historical analyses. |
| AFF-08 | Potential source-specific rights and publication date uncertainty | Keep private; retain credits/terms and retrieval date. No inferred exact publication times or public license for workbook/report data. |
| AFF-09 | Shared annual table formerly allowed price rows into Trends canonical view | 045 explicitly isolates Trends source ID in canonical and legacy views; all four prior views equal before/after loading affordability. Real SQL regression PASS. |

Open recovery issues AFF-03–08 remain scientifically relevant; no complete 1970–present history or harmonized chart units. [Review](processed/s09_review.json).

AFF-03–08 post-S09 review: [selected acquisition](gap-recovery/POST_S09_REVIEW_20261202.md). Preserve missing MSRP keys and separate TCO and modelled savings; investigate official 2026 corrigenda. No new certification.

AFF-03–08 selected candidate: 2020/IT/FR/ES native MSRP gaps remain; TCO chart duplicate Slovakia, absent Estonia, no reassignment; eight corrected operating-cost labels retained alongside originals, signed plotting placeholders flagged. [Review](gap-recovery/CUMULATIVE_CANDIDATE_20261202.md).

AFF-03–08 selected recovery closed: MSRP gaps remain, TCO duplicate Slovakia/missing Estonia preserved, original/corrected operating-cost pairs and native chart scope retained. [Certificate](gap-recovery/CERTIFICATION_POST_S09.md).
