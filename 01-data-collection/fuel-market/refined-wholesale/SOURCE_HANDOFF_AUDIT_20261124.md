# CIF MED / retail margins — original source handoff review (2026-11-24)

Status: partial acquisition independently inspected; neither dataset advances from S02 yet. Original owner-supplied ZIP is held outside Git; the following review is a record of inspection, not a claim that the raw 70 MiB package has been durably published in repository storage.

- Handoff created 2026-11-24T12:07:35+00:00; ZIP SHA-256 `ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d`.
- ZIP CRC verification passed; 46/46 SHA256SUMS entries match; exact member inventory; all 45 source files' sizes and SHA-256 match manifest.
- 38 PDFs and 7 HTML pages. All 1,266 PDF pages contain extractable text.
- MIMIT monthly: 10 of 34 PDFs, Jan–Oct 2026. All 24 Jan 2024–Dec 2025 links returned HTTP 404. The successful Jan 2026 dashboard nevertheless includes month labels Jan 2024–Jan 2026 for both products, and later vintages extend to Oct 2026. Printed label completeness and overlapping revision reconciliation remain to be checked.
- MIMIT quarterly: all 13 national reports plus 13 General/North 1 chart supplements, 2023 Q3–2026 Q3, acquired. 39 regional-only supplements intentionally not collected by this national-scope collector.
- FIGISC: 2 of 4 PDFs; both missing reports returned HTTP 500 via obsolete download plugin URLs. The downloaded original article HTML instead exposes the following direct attachment paths, not yet confirmed downloaded:
  - [Monthly Jan 2000–May 2024](https://www.figisc.it/wp-content/uploads/2024/06/GREGGIO_RAFFINATI_PREZZI-ITALIA_MENSILI_2000_2024.pdf)
  - [Annual 1996–2022](https://www.figisc.it/wp-content/uploads/2023/01/NEWSLETTER_PREZZI_009_2023_MEDIE_ANNUE_1996_2022.pdf)
- FIGISC 2011–2026 PDF pp. 9–15: 190 distinct monthly labels Jan 2011–Oct 2026, each twice (petrol and diesel), four market columns US Gulf/Rotterdam/Mediterranean/Singapore, USD/barrel. Do not assert identity with the Staffetta CIF MED 10 ppm EUR/L series; distinguish source/market/units. Refinery throughput margins and crack spreads are not distribution margins.
- FIGISC 2000–2024 PDF p. 6 and p. 9: annual CIF MED tables (2000–2023 plus Jan–Jul 2024 partial), USD/tonne and EUR/L. Page 6 diesel-volume header says GASOLIO $/LT despite heading EUR/L; page 9 says PLATT'S CIF MED GASOLIO EUR/L. Record original header and independently reconcile matching values before resolving unit inconsistency. Pages 21 and 23 contain annual gross margins by served/self, 2000–2023 plus partial 2024. Daily graphs without individually printed values do not supply exact daily observations.
- MIMIT quarterly 2023 Q3 chart supplement glossary describes subtraction in reverse order compared with monthly dashboard and later quarterly reports; preserve literal definition and reconcile explicit values/signs instead of silently harmonizing.
- PDF extraction: native text plus coordinates, layout-aware table parsing and chart label alignment; no OCR presently needed. Missing labels remain missing at source, not estimated from plot height. Preserve vintage, page, period, original unit and reported precision. Independent source records and coverage gaps remain separate.
- Suggested owner checks: both direct FIGISC attachment URLs above, and alternate MIMIT path prefix /images/documenti/ for Dec 2025 and Jan 2024. Alternate MIMIT paths are hypotheses (not verified downloads). No need to re-download successfully acquired quarterly PDFs.

Open: durable original byte retention in GitHub, remaining-source recovery and historical search back to provider availability within 1970–latest, complete extraction/QA, SQL design and real SQL verification. No new Actions.
