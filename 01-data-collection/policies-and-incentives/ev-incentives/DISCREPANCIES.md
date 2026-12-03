# Discrepancy Register — ev-incentives

Audit of the acquired scope, 2026-12-01. No source value was overridden, so [corrections.json](corrections.json) stays empty. `NNN` is the file prefix in `raw/20261201T145812Z/`; `gNNN` in `raw/20261201T151023Z/`.

| Issue ID | Source observation | Finding | Evidence | Decision | Status |
| --- | --- | --- | --- | --- | --- |
| EVI-001 | Undated row of the 29 November extraction | It was the generic notices index, not a legal act. The QA report said it was logged here; it was not. | First landing-page snapshot | Removed from legal events | Resolved |
| EVI-002 | First extraction of the landing page | DPCM 20 maggio 2024 was missed because only `/it/normativa/` links were kept. | Landing page link to Gazzetta `24A02694` | Acquired and normalized; regression test added | Resolved |
| EVI-003 | DPCM 10 giugno 2026 dates | The decree (025) is titled 10 June and carries a signature stamp of 5 June 2026. MIMIT (024) gives gazette publication on 7 July; the 27 July directorial decree (039) gives entry into force on 26 June, before that publication. | 024, 025, 039 | Dates kept as stated; `effective_date` from 039, `enacted_date` null; public from 26 June (site publication, 024) | Open |
| EVI-004 | DPCM 6 aprile 2022 amendment | DPCM 4 agosto 2022 adds a home-charger grant, a 50% ISEE increase for 2022 and car-rental beneficiaries, and replaces the 2022 ceilings. | Gazette n. 232 of 4 October 2022 (`g001`) | Acquired and normalized; original 2022 ceilings marked `annual_ceiling_replaced` | Resolved |
| EVI-005 | Completeness of 2019-2022 rules | The identified amendments are applied as dated rows. A first comma-range search missed c. 77 of Law 178/2020, found by chance; no systematic search for other grants or decree amendments has been done. | [AMENDMENTS_INVENTORY.md](AMENDMENTS_INVENTORY.md) | Applied rows usable with their flags; completeness not claimed | Open; blocks certification of complete data only, not S09 of the scoped version (see S09 decision below) |
| EVI-006 | MIMIT list dates | The list date can precede publication (DPCM 2022: listed 6 April, gazetted 16 May). | 000, 023 | `public_known_date` uses proven publication; list-only dates are flagged `MIMIT_LIST_DATE_UNPROVEN` | Mitigated |
| EVI-007 | Ecobonus portal labels | Labels read "Circ. 26 mag. 2024" (act of 27 May), "Circ. 28 dic. 2024" (2023 act) and "D.M 23 set." (a directorial decree on MIMIT). | 001 | Dates and types taken from the acts and MIMIT pages | Resolved |
| EVI-008 | Portal copy of DPCM 20 maggio 2024 (034) | Its PDF text layer is unreadable. | 034, 002 | Gazette issue (002) is the source; 034 kept, not parsed | Resolved |
| EVI-009 | 2023 ministry announcement: EUR 630 million | 650 (DPCM 2022) - 40 (DL 198/2022) + 20 (Law 178/2020 c. 691) = 630. | `020`, `066`, `m030`, `g004` | Both provisions normalized; regression test added. Funding rows stay separate and are not netted | Resolved |
| EVI-010 | Passenger cars from 2025 | The acquired decrees state no M1 new-car grant after 2024. Other measures are outside the acquired scope. | 002, 025 | The join returns NULL, not zero | Documented limit |
| EVI-011 | DPCM 4 agosto 2022, car-rental clause | The grant goes to rental companies "nel limite del 50 per cento"; the sentence does not say whether it limits each grant or the funds. | `g001` | Kept as `percent_limit_of_grant`, flagged `WORDING_NEEDS_INTERPRETATION` | Open |
| EVI-012 | Effective dates of DM 20 marzo 2019 and DPCM 4 agosto 2022 | No acquired official text states an entry-into-force date. | `g001`, `g002` | `effective_date` and the 2022 amendment's `valid_from` stay empty; visible from gazette publication | Documented limit |
| EVI-013 | Start of the 21-60 g/km band | Normattiva dates the new tables from 1 January 2020; L 8/2020, which inserts them, was gazetted on 29 February 2020. No retroactivity clause was seen in the pages read. | `m005`, `m019` | Normattiva date used, flag `EFFECTIVE_DATE_CONFLICT`; public from 29 February | Open |
| EVI-014 | August 2020 M1 tables | DL 34/2020 as converted gives three bands from 1 August; DL 104/2020, in force 15 August, replaces them with four for the same period. | `m021`, `m022` | Old table applied to 14 August, new from 15 August, flag `AUG_1_14_TABLE_UNCONFIRMED` on the new rows | Open |
| EVI-015 | c. 654 and c. 657 between 1 and 24 July 2021 | The original end is 30 June; the extension to 31 December entered into force on 25 July. | `m025`, `v002` | Extended rows start 25 July, flag `PERIOD_JUL_1_24_UNCONFIRMED`; the gap stays empty | Open |
| EVI-016 | Values applied by reference | Some acts extend an earlier grant without restating amounts (for example c. 691 and DL 198/2022). | `g004`, `m030` | Values copied, flagged `VALUES_BY_REFERENCE`, tested against the referenced act. Where only a price cap is by reference it stays empty and the condition says so | Documented |
| EVI-017 | 3 September 2024 retrofit funding lines and circulars | The publication date is not proven. The directorial decree `DD_20240923` is dated 23 September 2024; EVI-006 covers only generic list dates. | `DD_20240923` flag in the processed funding lines | Rows loaded and flagged, excluded from the certified scope; no value overridden | Open |

## Excluded from normalized rows

| Item | Reason |
| --- | --- |
| DPCM 2024 art. 2(1)(g) | No amount: left to a later decree (repealed by DPCM 2026 art. 7) |
| DPCM 2024 art. 6(3) and 6(6) | Conditional future reallocations without an amount |
| DPCM 2026 art. 2 and art. 8(2) | Supply-side investment funds and management costs, not purchase incentives |
| Law 145/2018 comma 1039 | Tax deduction for chargers, not a grant: belongs to `ev-tax-benefits` |
| Law 145/2018 commi 1042 onwards | CO2 registration tax (ecotassa), not an incentive |
| DM 20 marzo 2019, DM 17 ottobre 2023 and circulars | Procedural: kept as legal events, no separate grant term |
| Retrofit amounts in the 3 June 2024 directorial decree | Same 400/800 as DPCM 2024; not duplicated |
| Press releases, DOCX forms, legal notices, Gazette navigation pages (069-071) | Archived as evidence, not legal acts |

## S09 decision (2026-12-01)

Open issues stay open. Rows they affect are loaded and excluded from the certified scope; see [CERTIFICATION.md](CERTIFICATION.md). Where a row above says "blocks S09", it blocks certification of complete or affected data, not of the scoped version.

## Gap-recovery updates (2026-12-02)

Additive step in [gap-recovery/](gap-recovery/README.md). The rows above are not edited. [corrections.json](corrections.json) stays empty because no value of the v1 processed files is overridden; the exact-key date entries are in [gap-recovery/corrections.json](gap-recovery/corrections.json) with their evidence. File prefixes `NNN` refer to `raw/20261201T145812Z/`, `mNNN` to `raw/20261201T152746Z/`, `grNNN` to `raw/20261201T230017Z/`.

| Issue ID | Finding | Evidence | Decision | Status |
| --- | --- | --- | --- | --- |
| EVI-003 (update) | The Gazette of 7 July 2026 (GU n. 155, notice 26A03342) prints only a notice of the decree "del 10 giugno 2026"; art. 9(2) of the DPCM publishes the text on the ministry site, with a notice in the Gazette. The 26 June entry into force (stated by the 27 July directorial decree, which also cites the Corte dei conti registration of 25 June) does not precede a gazette publication of the text. The "5 June signature stamp" noted above was not re-examined; two official documents give 10 June. | `gr012`, `025`, `039` | `enacted_date` 2026-06-10; `gazette_publication_date` is the date of the notice. Rows of the DPCM added to the certified scope ([additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | Resolved (additive) |
| EVI-017 (update) | The directorial decree of 23 September 2024 has a notice in GU n. 230 of 1 October 2024 (24A05100): "decreto del direttore generale ... del 23 settembre 2024". | `gr011` | `enacted_date` 2024-09-23, first proven public date 2024-10-01 (`GAZETTE_NOTICE`); the stored 2024-09-24 stays an unproven list date. The two funding lines are added to the certified scope; use 2024-10-01 for leakage-safe joins | Resolved (additive) |
| EVI-005 (update) | Bounded systematic search: text scan of the 12 acquired issues (22 passages, 0 new provisions), official act lists, 26 Normattiva versions of DL 83/2012 arts 17-bis..17-terdecies. | [gr_amendment_scan.csv](gap-recovery/processed/gr_amendment_scan.csv) | No missed 2019-2022 provision found; the search covers only acquired issues and the official lists | Open: completeness still not claimed |
| EVI-013, 014, 015 (update) | Re-read L 8/2020 art. 12 c. 2-bis, DL 104/2020 art. 74 and L 106/2021 art. 73-quinquies: no transitional or retroactive clause; no official statement found for 1-14 August 2020 or 1-24 July 2021. | `m019`, `m022`, `m025` | Unchanged | Open |
| EVI-018 | L 190/2014 changed art. 17-undecies c. 1 of DL 83/2012 (Normattiva version 4 in force 1 January 2015 shows no 2015 allocation; the Gazette note to c. 222 prints the text "come modificato dalla presente legge" without 2015). The operative sentence was not located in the issue text. | `gr005`, `gr` Normattiva sub 11 v4 | No funding row created; a missing 2015 amount is not stored as zero | Open |
| EVI-019 | L 228/2012 c. 422 makes art. 17-decies start 30 days after the entry into force of the DM of art. 17-undecies c. 4. The DM of 11 January 2013 states no entry-into-force date. | `gr002`, `gr003` | `valid_from` empty for that wording, `applies_from` falls back to its Gazette date (29 December 2012); press dates not used | Documented limit |
| EVI-020 | `known_before_first_publication` in `validate_ev_incentives_s08.sql` expects no term visible on 2018-12-30; with the additive set loaded it returns 18. | [SQL run log](gap-recovery/processed/S07_S08_GAP_RECOVERY_SQL_RUN.log) | By design, not a data error. Closed: the unmodified v1 S08 applies to the v1-only database; [validate_ev_incentives_s08_source_filtered.sql](gap-recovery/validate_ev_incentives_s08_source_filtered.sql) applies to the combined database | Closed (2026-12-02) |
| EVI-021 | Pre-2019 history is only partly covered: 2013-2015 scheme normalized; L 244/2007, DL 5/2009, L 33/2009, DL 40/2010 and L 73/2010 acquired but not transcribed (no electric-vehicle grant found by keyword scan; L 244/2007 needs OCR); earlier and 2016-2018 measures not searched. | `gr006`-`gr010` | Deferred, with reasons in the [README](gap-recovery/README.md) | Open |
| EVI-022 | c. 77 of L 178/2020: efficacy subject to Commission authorisation (c. 79-bis, art. 108(3) TFEU, inserted by L 156/2021); no decision or ministry statement found. | `m027` | The two wordings of c. 77 stay outside the certified scope | Open |

## S02 gap-search updates (2026-12-03)

Read-only source assessment; no file was downloaded and no processed value changed. Details in the [README S02 table](README.md#gap-search-for-1970-2006-and-2016-2018-s02-2026-12-03) and [gap-recovery/README.md](gap-recovery/README.md#d-source-assessment-for-1970-2006-and-2016-2018-s02-2026-12-03). All pages read on 2026-12-03.

| Issue ID | Finding | Evidence | Decision | Status |
| --- | --- | --- | --- | --- |
| EVI-021 (update) | One candidate national measure before 2007 was found: DM Ambiente 27 marzo 1998 (GU n. 179 of 3 August 1998), art. 6, 9 billion lire for citizens' purchases of electric two-wheelers. It was read only in a secondary copy. For 2016-2018 the Commission's [Alternative Fuels Observatory](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/incentives-legislations) lists no national purchase grant before 2019; the 2017 and 2018 budget laws (L 232/2016, L 205/2017) were not read. Gazette reuse terms are now seen on [its home page](https://www.gazzettaufficiale.it/home): reproduction allowed with source citation. | [secondary copy](https://web.unipv.it/mobilita/950003947decreto_27_marzo) | Acquire GU n. 179/1998 and read L 232/2016 and L 205/2017 in a separate approved S03 step; nothing recorded as absent | Open |
| EVI-022 (update) | Source of record identified: the [Commission competition case search](https://competition-cases.ec.europa.eu/search) (State aid register), cross-checked with the Italian [Registro Nazionale Aiuti](https://www.incentivitalia.gov.it/rna). The Commission search page did not render for the automated reader, so no decision was looked up. Web search found no Commission decision for this measure. | pages above | Run the search for an Italian measure under L 178/2020 c. 77-79-bis; until then c. 77 stays outside the certified scope | Open |
