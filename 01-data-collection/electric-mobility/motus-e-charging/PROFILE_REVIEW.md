# Motus-E initial profiling — 2026-11-29

**S04 in progress.** Verified initial archive; reproducible intermediate extraction, not final analysis-ready data.

| Check | Result |
| --- | ---: |
| Original XLSX occurrences / distinct hashes / sheets | 16 / 10 / 20 |
| Raw populated or formula cells | 1,157 |
| Formula cells / external-reference formulas | 34 / 2 |
| Mapped positions / regional subset / blanks | 764 / 520 / 30 |
| Nonintegral count tokens | 129 |
| Regional and class sums | 31/31 within 1e-8; 26 exact |
| HTML article contents / charging blocks | 142 / 85 |
| HTML positions / explicit periods / unresolved period | 234 / 204 / 30 |
| HTML period/metric conflicts | 6 |
| PDFs / total pages / pages with text | 9 / 249 / 244 |
| Independent repeat of intermediate export generation | byte-identical |

Source workbook physical key SHA + sheet + cell. Original OOXML type, style, value token, decoded label and formula attributes preserved for every populated/formula cell. Historical Excel serial/date labels remain source-native until date normalization; absent historical locations explicit blanks. HTML key SHA + heading ordinal + measure ordinal; original heading/label/token and publication candidates retained. PDF page 9 of VII visually checked: 73,047 installed and 62,145 active; no full PDF transcription claim. All 998 mapped workbook/HTML positions overlap across publication vintages; not independent statistics.

[Workbook profiler](profile_motus_workbooks.py) and [HTML profiler](profile_motus_html.py) (beautifulsoup4==4.14.3); each accepts `--archive <R1.zip> --out <new-directory>`. Output hashes in [initial manifest](processed/acquisition_r1_summary.json). Recovery of 58 additional public assets required before final semantic normalization. Need preserve exact source token when any SQL decimal representation rounds, and extend locator lineage if needed. No SQL test.

## Consolidated R2 and selected report profile

R2: 50 additional raw workbook cells (three formulas), 28 mapped numeric positions. Overall 1,207 raw cells, 792 mapped workbook positions. Explicit month labels and Excel serial dates converted to reference months, original header tokens retained. All 101 distinct images visually screened for relevant chart content; selected explicit table and headline/power/motorway/macroarea labels transcribed, no map-color inference. Nine PDFs retained, selected numeric report text/tables/figures mapped; no exhaustive PDF transcription. 631 additional positions, 77 arithmetic/rounding checks, five retained residuals. [S06 normalization](NORMALIZATION_REVIEW.md).

Final replay reproduced all five profile hashes and all five normalized CSV hashes; SQL proof passed. Visual transcriptions remain selected and single-pass; see [certificate](CERTIFICATION.md).
