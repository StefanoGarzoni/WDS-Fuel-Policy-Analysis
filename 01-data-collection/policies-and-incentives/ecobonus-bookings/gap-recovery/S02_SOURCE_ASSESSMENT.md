# S02 — Source re-assessment (ecobonus-bookings, 2026-12-03)

Re-assessment against the [S01 requirements](../README.md#requirements-s01), after the first S09 version (one snapshot, [certificate](../CERTIFICATION.md)). It changes no raw, processed or certified artifact. Nothing was downloaded into `raw/`. All pages were read on **2026-12-03** with the agent's web-fetch and web-search tools. Statements below cover only what those reads returned.

Moved into `gap-recovery/` on 2026-12-03 (content unchanged except relative links). The open points below (reuse terms of `www.mimit.gov.it`, a systematic list of releases, the acquisition plan) are completed in the [P01/P02 research](README.md).

## URLs checked (retrieved 2026-12-03)

| # | URL | Result |
| --- | --- | --- |
| 1 | https://learn.microsoft.com/en-us/power-bi/collaborate-share/service-publish-to-web | Read (page `updated_at` 2026-11-20). See [Reuse and access terms](#reuse-and-access-terms) |
| 2 | https://powerbi.microsoft.com/terms-of-service | HTTP 403 to the fetch tool; **terms not read** |
| 3 | `https://web.archive.org/web/20251224000000*/ecobonus.mimit.gov.it/dati-e-numeri*` | Refused by the fetch tool ("unable to fetch from web.archive.org"). Not worked around; **the two captures remain unopened** |
| 4 | https://ecobonus.mimit.gov.it/dati-e-numeri | Read. Only the description "aggiornata quotidianamente"; no data file, no archive of earlier years. The only "Scarica" link points to the page itself. The iframe was not returned to the fetch tool |
| 5 | https://ecobonus.mimit.gov.it/note-legali | Read. CC BY 3.0 for texts unless stated otherwise, with attribution and the original URL where possible. No statement on data, statistics or embedded reports |
| 6 | https://ecobonus.mimit.gov.it/avvisi-notizie | Read. Nine notices, 2024-10-02 to 2026-07-28. None prints booking counts or booked or remaining amounts. The 2026-07-28 notice states 2026 allocations: EUR 40 million for commercial vehicles and EUR 4 million for retrofit |
| 7 | https://www.dati.gov.it/opendata/api/3/action/package_search?q=ecobonus | 0 datasets |
| 8 | https://www.invitalia.it/ | Home page only. No mention of Ecobonus data or statistics; transparency and publication sections not searched |
| 9 | https://www.mimit.gov.it/it/notizie-stampa/ecobonus-dopo-un-mese-utilizzate-il-61-delle-risorse-stanziate-l80-delle-prenotazioni-prevede-una-rottamazione | Read. **Official dated utilization figures**, see below |
| 10 | https://www.mimit.gov.it/it/notizie-stampa/al-via-lecobonus-per-i-veicoli-commerciali-a-basse-emissioni-e-al-retrofit-gpl-metano | Read (2026-07-28). Retrofit allocation of EUR 4 million "per il 2026"; bookings from 2026-07-29 12:00. No counts |
| 11 | https://www.mimit.gov.it/it/notizie-stampa/automotive-mimit-esaurite-in-poche-ore-risorse-ecobonus-veicoli-commerciali | Read (2026-07-29). Funds "rapidamente assorbite"; "oltre la metà" with scrappage. No count, amount or reference time |
| 12 | https://www.mimit.gov.it/it/notizie-stampa/ecobonus-dal-18-marzo-2026-prenotazioni-per-ciclomotori-e-motocicli | Read (2026-03-17). Allocations only (EUR 150 million 2021-2026 for L category); no counts |
| 13 | Web search "ecobonus MIMIT prenotazioni dati regionali 2026 veicoli prenotati" | No official regional series besides the portal; secondary press only |
| 14 | Web search `site:mimit.gov.it ecobonus prenotazioni esaurite fondi comunicato` | Found #9 and #11 and other press items. Secondary press (AGI, Sky TG24, ItaliaOggi and others) is not a source |
| 15 | Web search restricted to mimit.gov.it, invitalia.it, ecobonus.mimit.gov.it | Found #9 to #12; no official booking dataset |

## Findings

**MIMIT press releases are an official, dated source of utilization figures.** Release #9 was published 2024-07-05, with data "Al 2 luglio" and retrofit data "Al 3 luglio". It gives:
- 118,015 total bookings worth almost EUR 421 million, 61% of resources;
- 25,273 electric-car bookings;
- taxi/NCC: EUR 2.1 million booked of EUR 20 million;
- retrofit: 1,719 active bookings worth EUR 690,400 (LPG 1,712 / EUR 684,800; methane 7 / EUR 5,600) on a EUR 10 million allocation.

Invitalia is credited with processing the data, and there is no regional breakdown. These figures belong to the 2024 program, outside the current snapshot. They are the first official evidence found of **history** and of **money values** (EBB-005). Releases are irregular, and many give no numbers (#11, #12). They are not a continuous series.

**No official download.** The portal, dati.gov.it, the Invitalia home page and the MIMIT pages read offer no downloadable utilization file.

**Retrofit (EBB-002).** #6 and #10 state a EUR 4 million retrofit allocation for 2026, with bookings opening 2026-07-29. This is context only. It does not show that capture `172930` reports 2026 funds or when that capture was taken, so EBB-002 stays open and no correction is made.

## Reuse and access terms

- **Microsoft Learn (#1):** with Publish to web, "anyone on the Internet can view your published report"; viewing "requires no authentication". Microsoft states this includes detail-level data. The same page lists "Exporting data from visuals in a report that has been published to the web" as **not supported**. The report therefore offers viewers no official export, and its internal query API is not a documented public interface. EBB-001 stays open: no automated access is attempted.
- **Power BI terms of service (#2):** not read (HTTP 403). Whether they restrict viewers' reuse of the data is **unknown**.
- **Portal (#5):** CC BY 3.0 for texts; data in the embedded report is not addressed.
- **mimit.gov.it press releases:** the reuse terms of `www.mimit.gov.it` were **not checked**. They must be read before any S03 acquisition from that site.

## Candidates

| Candidate | Coverage seen | Decision |
| --- | --- | --- |
| Portal "Dati e numeri" Power BI report | Current program state only; earlier years not visible in reads | **Kept** as primary source; manual owner captures only (EBB-001) |
| MIMIT press releases (`/it/notizie-stampa/`) | Dated national aggregates, counts and EUR, at least July 2024 | **Candidate for S03** (not approved): needs a systematic list of releases and a check of the site's reuse terms |
| Portal notices (`/avvisi-notizie`) | Allocations, openings, closures; no counts | Context only (events and allocations belong to [ev-incentives](../../ev-incentives/README.md)) |
| Internet Archive captures of the portal page | Not opened (tool refusal) | **Open**; may show only the page shell, since values sit in the iframe |
| dati.gov.it, Invitalia home page | Nothing found | Not selected; Invitalia transparency pages not searched |

## Report views still to capture (owner, manual, new snapshot folder)

1. The report's list of pages or tabs, to inventory every view.
2. The information (ⓘ) panel on each page: source definitions of "attive" and "completate" (EBB-004).
3. Every `VAI AL DETTAGLIO` detail page.
4. The category page with the `Attive` and `Completate` filters toggled.
5. The retrofit page with any visible update time or funding year (EBB-002).
6. Any funding-year or program selector, for earlier years and for L-category funds (Budget Law 2021) as against 2026 DPCM funds (EBB-007).
7. Any view with euro amounts (booked, used or remaining) (EBB-005), and any passenger-car (M1) view.

## Fit to the S01 requirements

- **History since 1970-01-01:** none from the report; sparse official aggregates from 2024 in press releases. No continuous series was found, and no history is claimed.
- **RQ1 funding:** partially addressable only from press releases (dated euro totals), not from the captures.
- **RQ2 territory:** regional detail exists only in the portal report.
- **Database impact:** `wds.incentive_utilization.value_count` is an `int` count ([052](../../../database/schema/052_incentive_utilization.sql)). Euro amounts or press-release percentages would need a design change at S04. No change is made in this step.
