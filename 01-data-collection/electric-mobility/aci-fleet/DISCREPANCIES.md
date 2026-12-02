# Discrepancy register — aci-fleet

**S09 defined stock scope; retained source anomalies and limitations.** No source corrections applied.

| ID | Risk / observed issue | Decision |
| --- | --- | --- |
| ACI-001 | Indexed stock 2002–2025; 2006 note has national passenger-car fuel detail 1997–2006 | Profile earlier publications; [gap recovery](gap-recovery/README.md). |
| ACI-002 | Administrative year-end PRA stock differs from observed road use | Keep stock definition and compatible denominators. |
| ACI-003 | Euro 5/6 subclasses from 2024; fuel classification evolves | Retain source labels; do not split combined electric/hybrid (2013–2018) or generic hybrid into BEV/PHEV/HEV without evidence. |
| ACI-004 | 2025 user-based stock differs from owner-based geography | Separate basis and no double counting. |
| ACI-005 | Release years vs observation years; revisions/overlapping tables | Preserve original vintages and publication evidence. |
| ACI-006 | Seven old Annuario XLS and one ancillary ANFIA XLS failed FreeXL; nine national fuel-row totals unavailable through that reader | xlrd opens all eight historical Annuario chapter-3 editions; national fuel tables extracted; ancillary ANFIA not yet retested. No formula recalculation substituted. |
| ACI-007 | Open Data CC BY 4.0; ACI transparency metadata states CC BY 3.0 for Autoritratto and Annuario | Archive metadata and record applicability/attribution per publication. |
| ACI-008 | Binary acquisition blocked in reviewer environment | Indexed owner archive verified: 232/232 attachments. Historical recovery 4/4; ISTAT verified; MIT TLS failure documented. |
| ACI-009 | 2006 methodological note, p.7 table 3: 2002, 2003, 2004 printed totals below component sums by 9,302, 8,373, 8,553 respectively (exact ALTRO values) | Owner matrices and historical national totals agree; MIT CNIT 2004 table II.1.2 independently corroborates 33,706,153 / 34,310,446 / 33,973,147. Preserve discordant note totals, prefer reconciled matrix totals for national counts. |
| ACI-010 | Trailers/semitrailers under 3.5t excluded since 2009 | Preserve break in definition; no assumption that stock changes equal net flows. |
| ACI-011 | Historical workbook: six territorial residuals in Friuli Venezia Giulia in 1927, 1933, 1938 | Source note includes Fiume, Pola and Zara in regional totals; retain historical boundaries and residuals. |
| ACI-012 | Annuario 2008 TABIII05 B11: Liguria 1990 other fuels -48,827; other editions disagree | Preserve negative source value with negative_count state; exclude from valid stock analysis, no replacement. |
| ACI-013 | Autoritratto 2023 national ALTRE total missing in XLSX and ODS; row residual 606,774 | Preserve blank. Component sum 606,774 is a separate derived candidate, not original. |
| ACI-014 | Annuario 2008 TABIII03–06 absolute year 2007 vs index 2006; TABIII07 in 2010–2012 has narrower index years | Extract absolute count columns using their own headers; record index differences, indices outside current scope. |
| ACI-015 | Six gaps in 1970–1977 historical workbook | ISTAT tax-paid vehicle series acquired; all six years present, different population definition; do not splice PRA stock. |
| ACI-016 | COPERT 2017 AV per Area row 4, North-West petrol 1401–2000 cc: printed total 915,945; component sum 916,003 | Preserve original values and flag residual -58; compare alternative tables before any correction. |
| ACI-017 | ISTAT table 14.4: four residuals after visual transcription review (1932 overall +11, 1972 subtotal +1000, 1976 overall -1000 and subtotal +1000) | Preserve source values, no inference of corrected counts; overall arithmetic pattern includes trailers through 1950 and excludes them from 1951; this is an observed reconciliation pattern, not a confirmed methodology change. |
| ACI-018 | Pre-2005 COPERT layouts, 2003 only national pivot, 2007 regional national-total candidate not found by exact label; early municipal labels not always unique | Retain physical source rows and heading context, do not assign unverified territory keys, separate aggregate/detail and owner/user basis. |
| ACI-019 | MIT original PDF failed certificate verification in owner downloader | Preserve error, never disable TLS checks; official online table used as comparison only, no claimed frozen original or extracted data. |

| ACI-020 | Final matrix 37 residuals in six sheets: 2004 AS Area specialità (4), 2014 AB Fabbrica posti (17), 2014 MM MS Fabbrica anno (12), 2016 MC Fabbrica cilindrata (2), 2017 AV per Area (1), 2023 Categoria alimentazione (1) | Retain physical cells, exact residual and partial flag. Header-based extraction replaces first-row inference; no source corrections. |
| ACI-021 | 890 national fuel cells matched across 2019–2025 ODS and XLS/XLSX; 12 whitespace versus blank in 2020 | Preserve formats separately; zero numeric discrepancies. |
| ACI-022 | AV Euro4 2004 is first-registration flow; auxiliary side-by-side tables, historic geo/technical headings and non-count values can overlap | Raw stage retains all selected sheets; do not classify as stock facts without verified semantics. |
| ACI-023 | 2004 DOC and 2006 PDF note totals repeat 2002–2004 residuals | Six original flagged positions; 140 transcribed note cells. 2005 image-only note not extracted. |

| ACI-024 | First owner SQL attempt lacked one local original ZIP; PowerShell continued to the code-only push | Restored exact original bytes; wrapped test stopped on failure and emitted separate real SQL proof. Final SQL test PASS, no earlier false pass accepted. |
| ACI-025 | Tested 001 provenance SQL uses CRLF, Git canonical uses LF | Same text after line-ending normalization; stager accepts only exact frozen SHA-256. Canonical DDL unchanged. |

[OPV definitions](https://opv.aci.it/WEBDMCircolante/noteOPV.html) · [Autoritratto](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/) · [Open Data](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/).

ACI-015/020/023 post-S09 disposition: six early stock years remain source-limited (tax-paid comparison not equivalent); retain known residuals and missing/negative source values. Defer redundant note and exhaustive ancillary mappings. Material turnover/radiazioni acquisition and direct stock audit pending; [review](gap-recovery/POST_S09_REVIEW_20261202.md).

ACI post-S09: owner stock audit 0 physical duplicates, 2,677 repeated numeric semantic groups and 156 disagreements; retain original vintages. 254 local printed province/month annual total residuals (2024–2025), Annuario 2026 regional cohort ambiguity excluded from typed geography. Auto-Trend one missing month (2022-12) targeted in final gate. [Candidate](gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md).

ACI turnover final: 254 flagged territorial totals, 366 differing Auto-Trend overlap groups; no automatic correction. December 2022 recovered. Six PRA gaps retained and regional cohort ambiguity excluded from typed geography. [Certificate](gap-recovery/CERTIFICATION_POST_S09.md).
