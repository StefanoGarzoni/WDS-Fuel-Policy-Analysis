# Historical recovery — original handoff and first structured extraction (2026-11-25)

**Historical evidence document.** Statements of pending work refer to the dated checkpoint. Current status: additive S09 passed on 2026-11-26; [current recovery overview](README.md) and [final SQL review](README.md#final-additive-s09-review--2026-11-26) govern.

**Milestone: recovery archive integrity verified, four FIGISC national documents normalized as candidate data.** Existing 13/13 S09 certificates apply only to previously frozen scopes; these new candidates have not been integrated or recertified.

## Acquired archive

- Original owner-provided `WDS_CIF_MED_GAP_RECOVERY.zip`: 228,289,667 bytes, SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Archive manifest SHA-256 `d1dcd5d4dfd948f547c5e4f8547975c16a6ce379ba247d3fcecdb62c77174b97`.
- 189/189 internal SHA-256 checks match, complete member inventory, each of 188 source/metadata members independently checked against its manifest path, size and hash. 145 unique PDFs, 18 HTML files, 25 JSON archive-lookup results. All 145 PDFs opened and native text extracted page-by-page: 13,940 pages, 64 without extractable text (not claimed relevant or fully parsed). Original source document and relevant keyword-page inventory in [inventory.json.gz](recovery_20261125/inventory.json.gz). The 145 PDF count describes acquired distinct bytes; not all content has been scientifically validated.
- Frozen base archive reference matches prior certified source SHA. Recovery archive retention completed through the dedicated Git archive branch (see final verification below); base Release unchanged.

| Family | Acquired | Missing | Interpretation |
| --- | ---: | ---: | --- |
| MIMIT | 22 | 2 | All acquired through Wayback replay of exact original ministerial URLs; report text identifies corresponding publication periods. Missing June 2024 and January 2024 report vintages. |
| FIGISC | 7 | 0 | Direct PDF attachments successful, including both previously failing plugin endpoints. |
| IEA | 11 | 11 | Official year archives 2001–2011 acquired; 1990–2000 candidate landing URLs returned 404. |
| OPEC | 105 | 3 | April 2004, April 2005, January 2008 report candidates absent; monthly values in neighbouring reports may still cover them. |
| Total | 145 | 16 | 24/26 previously missing MIMIT/FIGISC PDFs recovered; new historical candidates add a separate acquisition scope. |

The archive holds original and actual final URLs, source/lookup SHA, retrieval times, and failed-attempt metadata. A failed guessed landing page is not evidence of historical nonexistence. Missing MIMIT vintages are not missing months in the previously certified 2022–2026 combined series.

## Actual FIGISC content and extraction decisions

| Document | Real structured content | Action |
| --- | --- | --- |
| [Dinamiche monthly Jan 2000–May 2024](https://www.figisc.it/wp-content/uploads/2024/06/GREGGIO_RAFFINATI_PREZZI-ITALIA_MENSILI_2000_2024.pdf) | Table 1 pp. 2–11: all 293 months, petrol/diesel CIF MED USD/t and EUR/klt. Tables 2 pp. 16–25 and 3 pp. 27–36: 293 months per fuel, CIF MED and gross margin in EUR/klt, with pump price, taxes and industrial price context. | Extracted 1,172 benchmark quote cells + 586 independent component quote cells + 586 published gross margin cells; preserve table and original unit. No missing months. |
| [Annual 1996–2022](https://www.figisc.it/wp-content/uploads/2023/01/NEWSLETTER_PREZZI_009_2023_MEDIE_ANNUE_1996_2022.pdf) | p. 7 annual quotes USD/t and EUR/klt; p. 6 annual industrial-price components EUR/L including `RICAVO IND.LE`. All 27 years for both fuels. | Keep industrial residual measure separate from service-mode gross margins. |
| [Annual 1997–2024](https://www.figisc.it/wp-content/uploads/2025/01/NEWSLETTER_PREZZI_015_2025_PREZZI_1997_2024.pdf) | pp. 8 and 10: all 28 years; component and detailed quotes plus annual industrial margin. LPG columns exist but not part of petrol/diesel scope. | Keep full 2024 separate from prior partial Jan–Jul 2024 observation. |
| [Annual 1997–2025](https://www.figisc.it/wp-content/uploads/2026/01/NEWSLETTER_PREZZI_015_2026_PREZZI_1997_2025.pdf) | Front cover actually says **1998–2025**, table of contents and tables pp. 9–12 show **1997–2025**, including separate continuation row for 2025. | Use actual row years, not file name, title or page count. Verified all 29 years. |
| FIGISC network statistics, 3 publications | Theoretical gross and net-of-biofuel margins, product, network, service mode and brand. Annual 2015–2025, monthly 2024 Q1 and 2025 (partial/full vintages). | Original files acquired; numeric normalization still pending. Need explicit network/brand and basis semantics; net-of-biofuel not distributor profit. |
| MIMIT recovered dashboards | Native text, exact archived publication URLs and month-specific cover text. | Document inventory verified. Chart extraction and comparison to certified MIMIT report series pending. |
| OPEC historical reports | E.g. June 2006 p. 26 lists Mediterranean cargo prices 50 ppm; December 2004 p. 17 lists unleaded 95 / 0.15 g/l premium and gasoil 0.5% sulfur. Table periods overlap across report vintages; some 2003/early 2004 reports lack the same table layout. | Preserve grade, delivery basis, source and report vintage separately; extraction and header/column reconciliation pending. No presumed equivalence to CIF MED. |
| IEA year bundles | E.g. 2001 PDF p. 33 labels Mediterranean – Basis Italy, Cargoes FOB; p. 49 has multimonth price series. | FOB differs from CIF, grades vary; date headers and issue vintages need verification. Extraction pending. |

## Candidate extraction proof

[Extractor](extract_figisc_historical.py), [candidate export (CSV gzip)](recovery_20261125/figisc_historical_observations.csv.gz), [QA](recovery_20261125/figisc_historical_qa.json).

- 3,016 literal source cells: **2,262 quotes and 754 margins**, unique observation IDs, 293 months Jan 2000–May 2024 (both fuels) and **30 full years 1996–2025** (both fuels, annual detailed quotes and annual industrial residual). Annual vintages overlap; source-cell counts are not independent periods.
- All original numbers, original unit and table/period/column locator retained. EUR/klt → EUR/L division by 1,000 is exact, no FX or density conversion. EUR/L detailed and coarser component quote series remain separate. Every monthly component quote equals the detailed quote; every annual component quote is within 0.0005 EUR/L of detailed quote. No same-series conflicts among the newly extracted national tables.
- One arithmetic anomaly: petrol Jan 2002, monthly PDF p. 16: industrial price 285.30 EUR/klt, quote 154.96 and gross margin 130.20; residual 0.14 EUR/klt, beyond 0.01 tolerance. Retain all printed values; no silent correction.
- Exact period inventory, row widths, unique keys, positive quotes, archive and per-PDF hashes checked. Repeated extraction produced byte-identical CSV gzip and QA. Candidate export SHA-256 `9686bb867128f50326f0c4df6dcaa31114ee93bb6725d1e69d01412faad4779a`.
- Not yet SQL validated. Existing table 026 does not retain original unit independently when the normalized unit differs; use an additive migration and explicitly verified conversion contract before integration. New observations must be reconciled with previously certified outputs and kept distinct where units/precision/methodology differ. The old S09 certificates remain unchanged. Next steps: retain archive, normalize remaining source families, validate all new rows and source lineage in real SQL Server 2022; then certify expanded scopes. No hosted Actions.

## Archive retention follow-up

Initial Release creation returned HTTP 504, then HTTP 500; graphical upload also failed. The exact tag was created, but no Release asset was obtained. Git archive fallback succeeded.

**Retention PASS (2026-11-25).** [Pinned original archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) at `9cdd2804edeac8c4aa2e7a49238c847a6254ae41`, branch `archive/cif-med-gap-recovery-20261125`. All seven binary parts (228,289,667 bytes total) are present. Original SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Owner's actual fresh remote clone verified every part and full concatenated archive; independently recomputed SHA-256 of all seven slices of the supplied original ZIP matched the remote manifest and all seven Git blob IDs matched the live remote tree. [Machine-readable retention evidence](recovery_20261125/archive_retention_evidence.json). The original Release attempt failed and was superseded; no Release asset is claimed. No merge of archival branch, no force push, no LFS.

## Recovered corpus extraction — 2026-11-26

[Extraction completion and discrepancies](EXTRACTION_COMPLETION_20261126.md): 10,147 candidate original printed cells (5,495 quotes + 4,652 margins), including 3,016 prior national FIGISC cells and 7,131 newly extracted MIMIT/network/IEA/OPEC cells. 127 contributing PDFs, 153 source-ID/PDF snapshots; double replay identical; 0 layout errors. 182 nonapplicable/unverified records and 36 conflicting groups retained in QA. No new S09 yet. Real SQL integration and final source routing remain pending.
