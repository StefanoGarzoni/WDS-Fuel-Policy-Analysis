# Discrepancy Register — italy-registrations

**S09 review for defined national-table scope.** Historical coverage, source interpretation and redistribution limits remain explicit.

| ID | Risk / observed discrepancy | Decision |
| --- | --- | --- |
| UNRAE-001 | Public archive lists monthly reports from December 2012 and annual tables from 2000; 2025 summary contains annual total market from 1928 | Acquire all accessible relevant publications; investigate earlier history and missing monthly vintages; do not impute. |
| UNRAE-007 | Five Unicode article failures (2012-12–2013-04) and nine missing 2026 monthly article hints (January–September); four other article attachment failures | [Targeted recovery](recover_unrae.py); preserve base archive, verify scope after recovery. |
| UNRAE-008 | First recovery resolved all five Unicode failures, January and September 2026, and annual report 2023. February–August 2026 PDF links on mobile host returned 404 | All seven exact paths recovered on main/apex hosts; [acquisition review](ACQUISITION_REVIEW.md). Four attachmentless article pages are related publication notices: Book 2018 and May 2021 report linked in recovered HTML, 2021 summary linked, 2023 annual report recovered separately. |
| UNRAE-002 | Reported monthly, prior-year, YTD and annual figures can overlap or differ by vintage | Preserve publication identity, source date, scope and exact original measures; reconcile revisions before analytical selection. |
| UNRAE-003 | Powertrain definitions and nested categories evolve | Retain printed categories, distinguish parent from child and map only verified definitions. |
| UNRAE-004 | Ember October 2026 monthly values match UNRAE; Jan–Oct cumulative differences remain | [Ember EV-008](../ev-registrations/DISCREPANCIES.md); 40/40 monthly counts agree (Jan–Oct, BEV/PHEV/EV/total); Ember YTD equals sum of original monthly counts; UNRAE revises YTD. Administrative cause not established; preserve both. |
| UNRAE-005 | PDF extraction/layout, missing cells and rounding | Validate printed cell provenance, table structure and arithmetic; no guessed values. |
| UNRAE-009 | 222 monthly share, 20 monthly change and 31 annual share arithmetic exceptions; 6 one-unit legacy market-total residuals; 80 shares without usable counterpart; one printed #DIV/0! | Preserve exact reported tokens, flag each affected cell (no correction). Use count-based metrics and explicit vintage/denominator choices when deriving shares. [Normalization review](NORMALIZATION_REVIEW.md). |
| UNRAE-010 | Legacy probe: 14/35 original monthly publications recovered, 21 not located; February 2012 reverses current/prior column order | All 14 printed headings and geometry verified; year-order-aware parser, no guessed values. Prior-year columns provide observations for 25 distinct months from 2009-03. Unsuccessful probes do not establish nonexistence; nine 2010–2012 observation months remain without numeric monthly powertrain rows after comparison-year recovery. See [gap recovery](gap-recovery/README.md). |
| UNRAE-011 | Historical annual tables contain revisions (70 core year/metric groups with more than one numeric value); 1943–1945 printed as one missing interval; source publication dates unknown for 22 used PDFs | Preserve all 18 vintage tables and grouped missing interval, not three invented observations. Do not infer publication dates or prospective availability. |
| UNRAE-006 | Public documents carry copyright; reuse rights not yet verified | Retain research copies locally; review permissions before repository distribution. |

[Official historical archive](https://www.unrae.it/pubblicazioni/sintesi-statistica/5108/dati-storici) · [Phase 01 policy](../../README.md).

- **UNRAE-012:** 22 unused PDF documents screened: 16 Book vintages/variants, four press releases/analysis, one financing release, one combined October 2026 market report. Additional chart vintages or other breakdowns can be useful, but are not part of the certified selected tables; no claim of exact duplicate content. [Scope audit](gap-recovery/README.md).
- **UNRAE-013:** SQL R0 collation conflict 468 in Ember join; R1 explicit `Latin1_General_100_BIN2` projection, real SQL retest passed. No data values changed. [Evidence](processed/sql_integration_evidence.json).

- **UNRAE-014:** early Pocket Q1 2011 and 2012 publications identified; quarterly/annual fuel composition and monthly overall totals do not establish exact monthly powertrain counts. No disaggregation or substitution. [Research and inventory plan](gap-recovery/HISTORICAL_GAP_RECOVERY_20261130.md).
- **UNRAE-015:** 22 unused PDFs and unselected pages of the 199 used PDFs require full review; keyword census is not verified extraction. Publication dates of 22 used documents remain unknown unless corroborated by official article. Owner offline inventory pending.

- **UNRAE-016:** 17/32 annual Pocket share comparisons differ from Book 2012 counts beyond printed rounding; exact Q1 shares cannot identify missing months. Preserve both vintages without inferred correction.
- **UNRAE-017:** 53 exact-label/parent/period/metric auto-registration revision groups differ between Book vintages. All 179 reported auto-registration shares match counts within rounding; two original hydrogen counts absent. Preserve blanks and revisions, no assumption of zero. Separate channel denominators and nested fuel categories.
- **UNRAE-018:** Book 2013 variants match native text on 54/54 pages, but distinct PDF hashes; Book 2019 variants differ on 69/69 extracted-text pages. Do not deduplicate entire originals by filename or text alone. 43 original pages lack native text; additional tables remain open. [R3 review](gap-recovery/R3_HANDOFF_AND_EXTRACTION_20261130.md). Selected 930 cells certified in [additive S09](gap-recovery/CERTIFICATION_R3.md).

- **UNRAE-019:** R3 adds seven contributors, five with official article dates and two Pocket dates unknown; combined unknown publication dates 24. Keep NULL, exclude from prospective/as-of analysis unless verified. Release digest verified; fresh remote retrieval and full baseline PDF replay remain final audit work.
