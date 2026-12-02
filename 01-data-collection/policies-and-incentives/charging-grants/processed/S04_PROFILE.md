# S04 profile and source-to-SQL mapping — charging-grants (2026-12-02)

## Raw profile

| Snapshot | Files | Bytes | Content |
| --- | ---: | ---: | --- |
| `raw/20261202T142548Z` | 105 ok, 6 failed (DNS/timeout) | 47,718,746 | 2 MIMIT measure pages, 19 MIMIT act/FAQ/notice pages, 23 MIMIT PDFs/forms, MASE Investment 4.3 page, 55 MASE PDFs/archives, 2 legal notices, 1 GU ELI page (no act text) |
| `raw/20261202T143111Z` | 6 ok | see manifest | Retry of the 6 failed 2026 MIMIT documents (DPCM 10 giugno 2026, DD 4 agosto and 11 settembre 2026, avviso 27 ottobre 2026, form) |
| `raw/20261202T143240Z` | 1 ok | 6,407,526 | Gazzetta Ufficiale n. 232 of 4 October 2022 (DPCM 4 agosto 2022) |
| `raw/20261202T151359Z` (v2) | 14 ok | 5,446,773 | Invitalia business/professional bonus pages, DL 104/2020 GU copy, DM 358/2021, DD 10 ottobre 2023 (x2), DD 7 marzo 2024, Invitalia legal notes, Normattiva art. 17-septies, 2 GU ELI pages and 1 GU PDF (PNIRE), MIMIT press release, Invitalia FAQ |

All PDFs yield text with `pdftotext`; none is image-only. v2: the main decree PDF (and, for DD 222, Allegato 1) inside the seven 2026 MASE archives is read with libarchive bsdtar into a temporary folder; each archive holds only PDFs (decree, Allegato 1 beneficiaries, Allegato 2 obligation form). `.docx` forms are preserved, not parsed.

## Entities, keys and mapping

| Processed file | SQL table | Rows | Natural key (tested) | DDL |
| --- | --- | ---: | --- | --- |
| `charging_grants_programs.csv` | `wds.incentive_programs` | 4 | program | 048 |
| `charging_grants_events.csv` | `wds.policy_events` | 63 | legal act / call document | 049 |
| `charging_grants_terms.csv` | `wds.incentive_grant_terms` | 19 | measure, article, infrastructure, condition, beneficiary, valid_from | 050 |
| `charging_grants_funding.csv` | `wds.incentive_funding` | 49 | measure, item, fiscal year, kind | 050 |
| `charging_grants_windows.csv` | `wds.incentive_application_windows` | 16 | measure, window label | **059 (new)** |
| `charging_grants_snapshots.csv` | `wds.source_snapshots` | 68 | snapshot SHA-256 | 001 |

Shared-column use: `vehicle_category` holds the infrastructure type, `vehicle_condition` the condition, `scrappage_condition='none'`, `component='percent_of_cost'`; `cap_eur` = maximum grant per applicant (MIMIT), `price_cap_eur` = maximum eligible cost per charging station (MASE). Each fact row carries the SHA-256 of the act that states it (FK to its event); date proofs from other files are in `date_evidence_sha256` / `effective_evidence_sha256`.

Original units: EUR and percent as written; window times are Europe/Rome local time as written. Coverage (v2): acts dated 2012-08-07 to 2026-10-27 (source-limited; no national charging grant before DL 83/2012 identified). v2 `price_cap_eur` for the flat-rate professional is the maximum infrastructure value (DM 358 art. 5(1)(a)); PNIRE and DM 358 percentages have no cap.
