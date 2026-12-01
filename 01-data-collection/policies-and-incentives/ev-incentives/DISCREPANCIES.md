# Discrepancy Register — ev-incentives

Audit of the acquired scope, 2026-12-01. No source value was overridden, so [corrections.json](corrections.json) stays empty. `NNN` is the file prefix in `raw/20261201T145812Z/`; `gNNN` in `raw/20261201T151023Z/`.

| Issue ID | Source observation | Finding | Evidence | Decision | Status |
| --- | --- | --- | --- | --- | --- |
| EVI-001 | Undated row of the 29 November extraction | It was the generic notices index, not a legal act. The QA report said it was logged here; it was not. | First landing-page snapshot | Removed from legal events | Resolved |
| EVI-002 | First extraction of the landing page | DPCM 20 maggio 2024 was missed because only `/it/normativa/` links were kept. | Landing page link to Gazzetta `24A02694` | Acquired and normalized; regression test added | Resolved |
| EVI-003 | DPCM 10 giugno 2026 dates | The decree (025) is titled 10 June and carries a signature stamp of 5 June 2026. MIMIT (024) gives gazette publication on 7 July; the 27 July directorial decree (039) gives entry into force on 26 June, before that publication. | 024, 025, 039 | Dates kept as stated; `effective_date` from 039, `enacted_date` null; public from 26 June (site publication, 024) | Open |
| EVI-004 | DPCM 6 aprile 2022 amendment | DPCM 4 agosto 2022 adds a home-charger grant, a 50% ISEE increase for 2022 and car-rental beneficiaries, and replaces the 2022 ceilings. | Gazette n. 232 of 4 October 2022 (`g001`) | Acquired and normalized; original 2022 ceilings marked `annual_ceiling_replaced` | Resolved |
| EVI-005 | Completeness of 2019-2022 rules | The identified amendments are applied as dated rows. A first comma-range search missed c. 77 of Law 178/2020, found by chance; no systematic search for other grants or decree amendments has been done. | [AMENDMENTS_INVENTORY.md](AMENDMENTS_INVENTORY.md) | Applied rows usable with their flags; completeness not claimed | Open, blocks S09 |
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
