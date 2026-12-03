# ecobonus-bookings gap recovery (2026-12-03)

[ecobonus-bookings](../README.md) · [S09 v1 certificate](../CERTIFICATION.md) · [discrepancies](../DISCREPANCIES.md) · [S02 re-assessment](S02_SOURCE_ASSESSMENT.md) · [post-S09 protocol](../../../POST_S09_RECOVERY.md) · [additive certificate](CERTIFICATION_GAP_RECOVERY.md)

## Execution status (S03-S09, P03-P07, 2026-12-03)

The HTTP part of the plan below has been executed and is certified as an additive scope, `ecobonus-bookings-S09-gr1`: 34 rows from two MIMIT releases of 2024 ([certificate](CERTIFICATION_GAP_RECOVERY.md)).

| Stage | Evidence |
| --- | --- |
| S03 | `raw/20261203T155510Z/`, 7 files, HTTP 200, [manifest](../raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv) with SHA-256, size, UTC retrieval time, URL, final URL and content type. Script: [acquire_gap_recovery.py](acquire_gap_recovery.py). No existing raw file touched |
| S04 | [Profile and design](processed/GR_S04_PROFILE.md). New table `wds.incentive_utilization_reported` ([069](../../../database/schema/069_incentive_utilization_reported.sql)). P1 is not loaded (allocation table; avoids double counting with ev-incentives, EBB-010) |
| S05 | [QA](processed/GR_S05_QA_REPORT.md): 9 tests pass ([JSON](processed/GR_S05_QA_REPORT.json)); v1 suite still 8/8 |
| S06 | [Normalization](processed/GR_S06_NORMALIZATION_NOTES.md): [34 rows](processed/gr_utilization_reported.csv); no correction |
| S07-S08 | [Validation](processed/GR_S08_INTEGRATION_VALIDATION.md): disposable SQL Server 2022, double load, 16/16 gap checks, 14/14 v1 checks, three negative checks ([log](processed/GR_S07_S08_SQL_RUN.log)) |
| S09 / P07 | [Additive certificate](CERTIFICATION_GAP_RECOVERY.md) |

**P03 (complementary review).** R1's June 2024 registration figures belong to Electric Mobility and were not transcribed here. The figures in the releases cover bookings only; no regional figure exists outside the Power BI report.

**Still open: the owner's manual Power BI captures (part 2 of the plan).** They were not attempted. Until they exist, regional detail, status definitions (EBB-004), the retrofit date (EBB-002) and the current euro values (EBB-005) stay uncovered.

This is the workspace for the [post-S09 protocol](../../../POST_S09_RECOVERY.md) of this dataset. It is not a dataset of its own. This step covers **P01** (baseline and gaps) and the research part of **P02** (authoritative sources for the gaps, reuse terms, one acquisition plan). It completes S02 for the gaps.

**What the research step (P01/P02) did not do** (the later execution is described above):
- Nothing was downloaded into `raw/` or `processed/`.
- No capture was taken.
- No SQL was run, and no DDL or `database/` file was changed.
- No certified artifact was changed.

Every page was read on 2026-12-03 with the agent's web-fetch and web-search tools. Statements below cover only what those reads returned.

## P01: frozen baseline and gaps

**Baseline.** The baseline is `ecobonus-bookings-S09-v1`. On 2026-12-03, `sha256sum` was re-run on:
- the eight fingerprinted artifacts listed in the [certificate](../CERTIFICATION.md#version-fingerprints);
- the four raw screenshots, checked against the [manifest](../raw/SNAPSHOT_MANIFEST.csv).

All twelve hashes match. The CSV has 79 data rows: 74 certified and 5 retrofit rows, which are flagged.

| Gap | Size | Requirement | Issue |
| --- | --- | --- | --- |
| History | One point in time (report update 2026-12-01 06:19:28, zone not stated). Since 1970-01-01, no other date has been acquired | [S01 period](../README.md#geography-period-and-grain) | EBB-007 |
| Money values (booked, used, remaining) | 0 rows. No euro value is visible in the captures | RQ1 | EBB-005 |
| Status definitions | Not captured | RQ2, accuracy | EBB-004 |
| Retrofit date and funding year | 5 rows not certified | RQ1 | EBB-002 |
| Passenger cars (M1) | No M1 view in the captures. This is not evidence of zero bookings | RQ2, RQ3 | EBB-007 |
| Automated access | The Power BI report has no official export | — | EBB-001 |

## Reuse and access terms (re-verified)

| Site | Read | Finding |
| --- | --- | --- |
| [www.mimit.gov.it/it/note](https://www.mimit.gov.it/it/note) ("Note legali", no update date shown) | Yes | Texts are under "licenza CC-BY 3.0" (link to the 3.0/it legal code) "salvo ove diversamente indicato", and are reusable if the source is cited, with the original URL where possible. Images, logos, trademarks and third-party content "non possono essere riprodotti senza il loro consenso". Viewing or downloading "dati pubblicati" implies acceptance of their licence. There is **no specific clause on press releases or statistics**, and the release pages read show no different notice. |
| [www.mimit.gov.it/robots.txt](https://www.mimit.gov.it/robots.txt) | Yes | `User-agent: *` disallows technical folders, `/search`, `/ricerca`, `/index.php/it/ricerca` and `/it/ricerca`. `/it/notizie-stampa/` and `/it/ecobonus-aggiornamenti` are not disallowed. The site search was therefore **not used**. |
| [ecobonus.mimit.gov.it/robots.txt](https://ecobonus.mimit.gov.it/robots.txt) | Yes | Disallows `/core/`, `/admin/`, `/search/`, `/user/*` and similar paths. `/avvisi-notizie`, `/domande-frequenti` and `/dati-e-numeri` are not disallowed. |
| Power BI terms of service, Internet Archive | No | Unchanged from the [S02 re-assessment](S02_SOURCE_ASSESSMENT.md): HTTP 403, and the fetch was refused. Neither block was worked around. |

[ev-incentives/README.md:56](../../ev-incentives/README.md) records "texts CC BY 3.0 IT unless stated; images and logos excluded". Re-verification **confirms** that wording for texts, images and logos. It adds the clause on "dati pubblicati" and the absence of a press-release clause. The figures listed below are printed in release text, so the CC BY 3.0 text licence applies to them, with attribution. Photos on release pages are excluded.

## Search bounds and queries

**Bounds:**
- Two official listings were read in full:
  - the MIMIT [Ecobonus updates list](https://www.mimit.gov.it/it/ecobonus-aggiornamenti?limit=0): 20 items, from 2022-04-06 to 2026-07-29;
  - the portal [news list](https://ecobonus.mimit.gov.it/avvisi-notizie/notizie), pages `?page=0` to `?page=4`: 40 items, from 2019-03-01 to 2026-05-06.
- Eight web searches (Q1-Q8) were run, restricted to official domains.
- Search-result summaries were **not** used as evidence. One of them misdated the 2024 figures to 2025. Every figure below comes from a direct read of the page.

| # | Query (web search, domains) | Official pages found |
| --- | --- | --- |
| Q1 | `ecobonus prenotazioni risorse utilizzate comunicato MIMIT` (mimit.gov.it) | R1, R3, allocation and opening releases |
| Q2 | `ecobonus auto elettriche esaurite risorse prenotazioni milioni Urso` (mimit.gov.it) | R1, R2, portal notices |
| Q3 | `ecobonus 2025 bonus auto elettriche 597 milioni prenotazioni voucher dati` (mimit.gov.it) | R1, R2. No 2025 utilization release |
| Q4 | `ecobonus "prenotazioni" esauriti fondi auto elettriche 3 giugno 2024 comunicato` (mimit.gov.it) | R1, R2, acts. No first-day release |
| Q5 | `ecobonus 2022 2023 prenotazioni fondi residui milioni utilizzati comunicato stampa` (mimit.gov.it, mise.gov.it) | P1 (portal FAQ), 2023 allocation release |
| Q6 | `ecobonus 2019 2020 2021 prenotazioni contributi veicoli elettrici dati MISE comunicato` (mise.gov.it, mimit.gov.it) | Old MISE release URLs (see "Not reachable") |
| Q7 | `ecobonus esauriti fondi fascia 61-135 prenotazioni 2021 comunicato ministero sviluppo economico` (mimit.gov.it, ecobonus.mimit.gov.it) | 2021 refinancing notices only |
| Q8 | `Urso ecobonus prenotazioni "milioni" risorse prenotate dati Invitalia 2024 2025 2026` (mimit.gov.it) | R1, R2. Also a bonus colonnine release, which is out of scope (charging-grants) |

## Inventory: official pages with utilization figures

The table quotes the source's own wording. Nothing in it is acquired or transcribed into data.

| ID | URL | Published | Data refer to | Measures and original units | Programme / funds |
| --- | --- | --- | --- | --- | --- |
| R1 | [MIMIT release](https://www.mimit.gov.it/it/notizie-stampa/ecobonus-dopo-un-mese-utilizzate-il-61-delle-risorse-stanziate-l80-delle-prenotazioni-prevede-una-rottamazione) | 2024-07-05 | "Al 2 luglio" (vehicles); "Al 3 luglio" (retrofit). The electric-car figure has no as-of date ("in meno di 9 ore" after the opening on 3 June) | **Vehicles:** 118.015 bookings, "quasi 421 milioni di euro", 61% of resources. **Electric cars (0-20 g/km):** 25.273 bookings, "oltre 200 milioni" exhausted. **Taxi/NCC:** EUR 2,1 milioni booked of 20 milioni; 155 car bookings, of which 152 electric. **Retrofit:** 1.719 active bookings; GPL 1.712 for 684.800 euro, metano 7 for 5.600 euro, against a 10 milioni allocation. **Shares (%):** 84, 79, 44, 26,7, 39, 61,7, 25,9, 35,6, 38,3, 90. Invitalia is credited with processing the data. No regional breakdown | DPCM 20 May 2024 (2024 funds) |
| R2 | [MIMIT release](https://www.mimit.gov.it/it/notizie-stampa/automotive-urso-verso-nuovo-piano-incentivi-programma-sara-pluriennale) | 2024-08-07 | **Not stated** ("a due mesi dall'apertura … lo scorso 3 giugno") | **Electric cars:** "quasi 230 milioni", "oltre 25.000 prenotazioni". **Shares (%):** 83, 42, 77, 72, "un quarto", 41, 49. All values are approximate in the source's own wording | 2024 funds |
| P1 | [Portal FAQ](https://ecobonus.mimit.gov.it/domande-frequenti), section "Contributo Prenotabile" (DPCM 20 May 2024); page reported as updated 2026-09-17 | Not stated | Fund year only, no as-of date | Tables "Residuo 2022" (total 330.278.133,53, two lines) and "Residuo 2023" (total 262.270.932,81, twelve lines by category, band, taxi/NCC reserve, used cars, retrofit), in euro with cents. The last 3,383 characters of the page were not read | 2022 and 2023 funds, residuals carried into 2024 |

Releases and notices read that give **no** count, booked, used or remaining amount:
- MIMIT releases of 2023-01-02, 2024-05-25, 2025-03-17, 2026-03-17 (in S02), 2026-07-28 (in S02) and 2026-07-29 (in S02, qualitative only).
- Portal notices of 2019-12-09, 2020-06-17, 2020-07-17, 2021-05-11, 2021-09-13, 2024-10-02 and 2026-03-23.

The other 33 portal notices and 13 MIMIT list items were **excluded on their titles**: openings, acts, circulars, allocations. Their texts were not read.

**Not reachable.** The old `www.mise.gov.it/index.php/...` release URLs answer 301, then 404 on `www.mimit.gov.it`. `mise.gov.it` without `www` did not resolve (DNS). The ministry's own 2019-2022 release archive was not reached by those URLs, and archived copies would need the Internet Archive, which is blocked. **This is not evidence that no utilization figures were published in 2019-2023.**

## Decisions

| Candidate | Decision | Reason |
| --- | --- | --- |
| R1 | **Select for S03** | Official, dated (reference and publication dates both stated), counts and euro. It is the only dated money evidence (EBB-005) and the only dated history before 2026 (EBB-007). National only. Text licence CC BY 3.0 |
| R2 | **Select for S03 as evidence; transcription decided at S04** | Official and published, but has no reference date, and every value is approximate in the source ("quasi", "oltre"). If transcribed, a value must keep the qualifier and leave the reference date null. It must not be read as a precise count. Its EUR 230 million for electric cars and R1's "oltre 200 milioni" are two statements at different times. They are to be checked at S05, not reconciled now |
| P1 | **Select for S03; table assignment decided at S04** | Official euro residuals of the 2022 and 2023 funds answer "remaining budget" (RQ1). They have no as-of date. Their 2022 total equals the base amount of ev-incentives funding lines F035/F036 (DPCM 20 May 2024, art. 6(1)), so the totals overlap ev-incentives. The twelve 2023 lines and the 2022 split are not in ev-incentives. S04 must decide whether they are utilization facts or legal funding lines, so that the same fact is not loaded twice |
| Power BI views 1-7 ([S02 list](S02_SOURCE_ASSESSMENT.md#report-views-still-to-capture-owner-manual-new-snapshot-folder)) | **Select; owner manual capture** | The only regional and current-status source. No official export exists (EBB-001) |
| Releases and notices without figures | **Exclude** | No utilization value. Allocations and dates belong to ev-incentives |
| Bonus colonnine releases (Q8) | **Exclude here** | Different programme; owned by charging-grants |
| 2019-2023 ministry release archive | **Defer** | Old URLs fail and the Internet Archive is blocked. Reopen only with a working official URL |
| Other programmes not named Ecobonus (e.g. other ministries' EV grants) | **Not searched** | Outside this bounded search. No claim either way |

## Consolidated acquisition plan (one S03 handoff; part 1 executed 2026-12-03, part 2 open)

Requires separate approval. It creates one new snapshot folder `raw/<UTC timestamp>/` and a new manifest, and never touches the existing snapshot.

**1. HTTP archive of the source pages (agent):**
- the HTML of R1, R2 and P1;
- the two legal-notice pages, as terms evidence.

For each file, record the URL, the retrieval time in UTC, the SHA-256 and the size. Images and logos are not archived, because their reuse is excluded.

**2. Owner capture of the Power BI report in one session**, with the screen clock or report update time visible:
- the seven views of the [S02 list](S02_SOURCE_ASSESSMENT.md#report-views-still-to-capture-owner-manual-new-snapshot-folder);
- any funding-year selector set to each available year.

Also record the browser, the filters set and the time zone. The captures must be untouched files.

**3. Gates after acquisition:**
- S04 design for euro amounts, printed shares, approximate wording, reference dates and residual lines. 052 `value_count int` cannot hold them.
- S05 checks: R1 internal sums; R1 against R2; P1 against ev-incentives F035/F036.

## Database sync

No `database/` change in this step. The S04 design need for money, shares and qualifiers is recorded above and in the [S02 re-assessment](S02_SOURCE_ASSESSMENT.md#fit-to-the-s01-requirements).
