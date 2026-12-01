# Discrepancy Register — ecobonus-bookings

Audit of the four captures of 2026-12-01. No value was overridden, so [corrections.json](corrections.json) stays empty. Open issues restrict the [certified scope](CERTIFICATION.md).

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| EBB-001 | Utilization report, 2026-12-01 | Access (no data value affected) | The portal page holds no values, only an embedded Power BI public report. The working environment's permission control denied a request to its internal data API as unauthorized access. No other tool or browser automation was used to get around it. No official downloadable utilization file was identified in the limited [S02 search](README.md#source-assessment-s02-2026-12-01) | None | [Portal page](https://ecobonus.mimit.gov.it/dati-e-numeri) | Open for automated access. Mitigated for this snapshot by owner screenshots |
| EBB-002 | Retrofit capture `172930` | Report date and funding year | Neither is shown, and its counts have no arithmetic tie to the dated capture | None | [Manifest](raw/SNAPSHOT_MANIFEST.csv) | **Open**; 5 rows loaded, flagged, not certified |
| EBB-003 | Captures `172843`, `172901` | Report date and funding year | Not shown. Group, subcategory and regional sums equal the totals of capture `172808`, which shows both | None; both taken from `172808`, flagged `AS_OF_TIED_BY_TOTALS` | [QA](processed/S05_QA_REPORT.md) | Documented inference |
| EBB-004 | All captures | Definitions of active and completed | The information panel and detail pages were not captured | None | — | **Open**; statuses mapped from labels, no further meaning assumed |
| EBB-005 | All captures | Commitments, used and remaining budget | No money value is visible, so the funding part of RQ1 cannot be answered from this snapshot | None; not derived from counts | — | Documented limit |
| EBB-006 | Capture `172808` | Report update time `01/12/2026 06:19:28` | No time zone is stated | None; stored as printed, not used as publication time | — | Documented limit |
| EBB-007 | Whole dataset | History, other views | One point in time; earlier funding years and uncaptured views were not acquired | None | — | **Open**; no completeness claim |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.
