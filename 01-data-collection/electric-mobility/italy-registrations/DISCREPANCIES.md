# Discrepancy Register — italy-registrations

**S03 acquisition in progress; base archive integrity verified; coverage and cell review pending.**

| ID | Risk / observed discrepancy | Decision |
| --- | --- | --- |
| UNRAE-001 | Public archive lists monthly reports from December 2012 and annual tables from 2000; Book 2013 contains total market from 1978 | Acquire all accessible relevant publications; investigate earlier history and missing monthly vintages; do not impute. |
| UNRAE-007 | Five Unicode article failures (2012-12–2013-04) and nine missing 2026 monthly article hints (January–September); four other article attachment failures | [Targeted recovery](recover_unrae.py); preserve base archive, verify scope after recovery. |
| UNRAE-008 | First recovery resolved all five Unicode failures, January and September 2026, and annual report 2023. February–August 2026 PDF links on mobile host returned 404 | Retry exact original path on main/apex UNRAE hosts; [targeted retry](recover_unrae_mobile_pdfs.py). Four attachmentless article pages are related publication notices: Book 2018 and May 2021 report linked in recovered HTML, 2021 summary linked, 2023 annual report recovered separately. |
| UNRAE-002 | Reported monthly, prior-year, YTD and annual figures can overlap or differ by vintage | Preserve publication identity, source date, scope and exact original measures; reconcile revisions before analytical selection. |
| UNRAE-003 | Powertrain definitions and nested categories evolve | Retain printed categories, distinguish parent from child and map only verified definitions. |
| UNRAE-004 | Ember October 2026 monthly values match UNRAE; Jan–Oct cumulative differences remain | [Ember EV-008](../ev-registrations/DISCREPANCIES.md); acquire all 2026 reports and previous-year columns, compare source vintages without unsupported corrections. |
| UNRAE-005 | PDF extraction/layout, missing cells and rounding | Validate printed cell provenance, table structure and arithmetic; no guessed values. |
| UNRAE-006 | Public documents carry copyright; reuse rights not yet verified | Retain research copies locally; review permissions before repository distribution. |

[Official historical archive](https://www.unrae.it/pubblicazioni/sintesi-statistica/5108/dati-storici) · [Phase 01 policy](../../README.md).
