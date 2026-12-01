# Discrepancy Register — local-emission-zones

**Audit status: S05 completed on 2026-12-01 for the acquired scope only.** No correction was applied ([corrections.json](corrections.json) is empty). An open issue restricts the rows or claims it names.

| Issue ID | Source observation | Finding and evidence | Decision | Status |
| --- | --- | --- | --- | --- |
| LEZ-001 | Comune di Milano website | `https://www.comune.milano.it/robots.txt` answered HTTP 403 (Azure Application Gateway) to a generic client on 2026-12-01. No further request by any tool | Area B and Area C not acquired. No substitute from press | Open, blocked |
| LEZ-002 | DGR 4843/2025, Annex 1 | The act approves Annex 1, but the regional page offers only the act and Annexes 2-4. An older `wps/wcm/connect` URL on the official host, found by web search, returned a non-PDF response ([manifest](raw/SNAPSHOT_MANIFEST_20261201T171201Z.csv)). Not retried by other means. The search summary of that URL was not used as evidence | No annex rules for 4843. Only its Euro 5 area (act) and its calendar as restated in the recitals of DGR 6846 (`CALENDAR_FROM_LATER_ACT_ANNEX_NOT_ACQUIRED`); hours and season null | Open |
| LEZ-003 | DGR 4843 and 6846 start | Both annexes apply from publication in the BURL; BURL not acquired | `effective_date` of 6846 annex rows and end of the 2634 text are null. It is not established whether the 2634 Euro 5 date of 2025-10-01 was replaced before that day | Open |
| LEZ-004 | DGR 6846 Euro 5 | Operative point 1 postpones restrictions on "veicoli diesel Euro 5" to 2027-10-01 and states no category, area or hours; its Annex 1 contains no Euro 5 text. The FAQ of November 2026 repeats the single date. The recital refers to a decree-law approved on 24 September 2026; the FAQ names DL 167 of 28 September 2026 (national act, not acquired) | One `POSTPONEMENT` row, category `NOT_BROKEN_DOWN`. Do not derive a 2028 or 2029 category calendar, and do not read 2027-10-01 as a restriction already defined | Open |
| LEZ-005 | Zone definition | The annexes, including 6846, define zones by DGR 2578/14 (not acquired). The lists are the "settembre 2026" version aligned with DGR 5444/2025. DGR 4843 names San Giuliano Milanese among Fascia 2 municipalities over 30,000 inhabitants when describing the earlier scope; the 2026 list has it in Fascia 1 | Lists apply to their own vintage only. Never join them to earlier restriction dates. The over-30,000 filter is not derived: no population data acquired | Open |
| LEZ-006 | Exclusions, 2634 vs 6846 | Besides removing Euro 5, the 6846 annex limits the gas/LPG exclusion for non-exclusive systems to petrol combinations and no longer lists the exclusion of four-stroke mopeds and motorcycles. Verified by text comparison. The intermediate 4843 annex is missing | Both texts stored verbatim. No interpretation, no attribution to 4843 or 6846 | Open |
| LEZ-007 | DGR 6846 MoVe-In reference | Annex 1 section C refers to MoVe-In thresholds in "Allegato 2 al presente provvedimento"; operative point 4 names Allegato 2 as the agreement with Comune di Milano, which is not in the file | Condition text kept verbatim; thresholds not modelled | Open |
| LEZ-008 | Amendment history | The acts cite further acts (for example 2055/2019, 4173/2020, 6545/2022, 6661/2022, 2578/14) that were not acquired | The rows are texts of five acts, **not** a proven in-force history; no "restriction in force on date X" view | Open |
| LEZ-009 | DGR 1008 Euro 4 diesel | The recital speaks of extending the ban to summer "from 1 October 2023"; the operative part brings Annex 1 into force on 2024-04-01 | The annex start stated by the operative part is stored | Open, source ambiguity |
| LEZ-010 | Area wording | The bullet for Euro 0-2 says "nei Comuni"; the following clause applies the stop to the road network in the urban areas of the municipalities concerned, with road exclusions | Both kept (`area_text_original`; `APPLICATION_AREA` condition). Do not read an area code as the whole municipal territory | Open, source ambiguity |
| LEZ-011 | Excluded road sections and derogation maps | Street lists, decrees and maps are stored but not normalized; 13 maps have no extractable text | Spatial extent is not modelled | Open |
| LEZ-012 | Fascia 2 list numbering | Numbers jump from 279 to 281 and end at 354, in both `pdftotext` layout and content-order modes. At S09 a second AI agent viewed the rendered pages: the official table itself goes from 279 to 281, so the gap is in the source | 353 rows with printed positions; whether a municipality is missing is unknown | Open; extraction cause excluded |
| LEZ-013 | Reuse terms | The regional legal notice reserves all rights unless a licence is stated; study citation with credit is allowed | Originals kept in the private repository for study; owner review needed before any redistribution | Open, owner review |

## S09 decision (2026-12-01)

Open issues stay open. Rules and condition texts without a proven start date or taken only from a later act's recitals are loaded and left outside the certified scope; see [CERTIFICATION.md](CERTIFICATION.md). LEZ-013 does not change any value; it restricts redistribution and remains for the owner to review.

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.
