# MIMIT Ecobonus programs

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **ev-incentives**

**Stage: S09 · Analysis Ready for a defined subset only** (105 of 171 grant terms, 87 of 110 funding lines): read [CERTIFICATION.md](CERTIFICATION.md) before use. Completeness is not claimed; see [open issues](DISCREPANCIES.md). The [gap-recovery additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) adds 21 grant terms and 23 funding lines (EVI-003, EVI-017) and the 2013-2015 scheme (18 terms) without changing v1.

## Source and purpose

- **Official source:** [MIMIT Ecobonus programs](https://www.mimit.gov.it/it/incentivi/ecobonus-automotive)
- **Original temporal grain:** Grant rounds
- **Role in the study:** Eligibility, budgets, planned grant amounts, scrappage rules and dates.

## Requirements (S01)

**Status: confirmed by the dataset owner on 2026-12-01.** The questions and thresholds below are derived from the [project research focus](../../../README.md#research-focus) and the [Phase 01 contract](../../README.md); they are requirements, not claims about acquired data.

### Research questions

They refine the project question "How do fiscal and EV policies relate to prices and demand?"

1. **RQ1 — Policy chronology:** which national Ecobonus measures applied in Italy, and when was each announced, enacted, effective and closed?
2. **RQ2 — Incentive intensity:** what grant amount and funding applied to each eligible vehicle category and beneficiary over time, and under which scrappage conditions?
3. **RQ3 — EV adoption:** how are changes in availability, amount or funding associated with EV registrations? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 — Forecast information:** which policy information was already public at a given forecast date?

Uptake (reservations, used and remaining budget) belongs to [ecobonus-bookings](../ecobonus-bookings/README.md), and registrations to [Electric Mobility](../../electric-mobility/README.md).

### Variables

| Group | Variables |
| --- | --- |
| Identity | program, measure round, legal act (type, title, official URL) |
| Eligibility | vehicle category, beneficiary (including household conditions), scrappage rule, other published conditions |
| Money | grant amount, allocated funding and later changes to it, in the original units (EUR where published) |
| Legal time | `announced_date`, `enacted_date`, `effective_date`, opening and closing dates, kept separate |
| Information time | publication time and retrieval time, kept separate from legal and validity dates |
| Lineage | `source_id`, `source_snapshot_sha256` |

### Geography, period and grain

- **Geography:** Italy, national measures. A territorial limit stated by a measure is kept as an eligibility condition. This national source has no France, Germany or Spain comparator.
- **Period:** from 1970-01-01 through the latest published official observation at each acquisition, only where the source actually covers it. No rows are fabricated before the source begins; authentic earlier records are retained. The scientific comparison is 2019–2025, but it does not limit acquisition, QA or SQL.
- **Target grain:** grant terms have one row per program, measure round, vehicle category, beneficiary condition and amount band, with a validity interval; further published conditions that change the amount extend the key. Legal events have one row per legal act. A revision is preserved as a new dated version, not an overwrite.

### Required accuracy

- Amounts, dates and eligibility conditions match the cited official act exactly: no rounding, estimation or imputation.
- Every value traces to an official document in an immutable snapshot with its SHA-256. Legal values are checked against the primary act; a summary web page alone is not enough where the act is available.
- A value that is not published or not verified stays null and is documented in [DISCREPANCIES.md](DISCREPANCIES.md). A date in a link title is not an announcement, enactment or effective date.
- Natural keys are unique, and every legal act in the acquired scope is either represented or listed as excluded with a reason.

## Source assessment (S02, 2026-12-01)

| Source | Use | Authority and coverage seen | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| [MIMIT Ecobonus updates and act pages](https://www.mimit.gov.it/it/ecobonus-aggiornamenti) | Act list, PDFs, publication statements | Competent ministry; list starts April 2022 | [Legal notice](https://www.mimit.gov.it/it/note): texts CC BY 3.0 IT unless stated; images and logos excluded | HTTP download | Selected |
| [Ecobonus portal legislation](https://ecobonus.mimit.gov.it/normativa) | Act PDFs, DPCM 2026 | Ministry portal; 2022-2026 listed | [Legal notice](https://ecobonus.mimit.gov.it/note-legali): CC BY 3.0 IT wording | HTTP download | Selected |
| [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/eli/id/2024/05/25/24A02694/sg) | Official text of the 2018 and 2020 budget laws, DM 2019, DPCM August 2022 and DPCM 2024; DM 2023 page | Official gazette | Legal-notice requests were rejected by the site; terms **not verified** | Only ELI pages and PDF issues of specific acts | Selected for those acts |
| [Normattiva](https://www.normattiva.it/) | Primary laws | Consolidated texts, declared non-authentic | [Notice](https://www.normattiva.it/staticPage/legal): reuse citing source and non-authentic nature | Article-version pages by HTTP in one session; `robots.txt` allows act pages | Selected for amendment history only |
| Press releases | Context only | Ministry statements | As MIMIT | HTTP download | Evidence only, never the source of a legal value |

### Gap search for 1970-2006 and 2016-2018 (S02, 2026-12-03)

A bounded, read-only search; nothing was downloaded into `raw/`. All pages were read on 2026-12-03. Decisions per source are in [gap-recovery/README.md](gap-recovery/README.md#d-source-assessment-for-1970-2006-and-2016-2018-s02-2026-12-03).

| Source | Use | Authority and coverage seen | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| [Gazzetta Ufficiale home](https://www.gazzettaufficiale.it/home) | Reuse terms of the Gazette | Official gazette | The home page body reads "La riproduzione dei testi forniti nel formato elettronico è consentita purché venga menzionata la fonte", with the non-authentic, free nature indicated; "l'unico testo definitivo è quello pubblicato sulla Gazzetta Ufficiale a mezzo stampa". No separate legal-notes page is linked in the footer | HTTP read | Terms **seen** (2026-12-03): reproduction allowed with source citation |
| DM Ambiente 27 marzo 1998 "Mobilità sostenibile nelle aree urbane", GU n. 179 of 3 August 1998 | Candidate pre-2007 national measure: art. 6 earmarks "9 miliardi di lire per l'acquisto da parte di cittadini di veicoli elettrici su due ruote" and 5 billion lire for the extra cost of electric, natural-gas or LPG fleet vehicles | Read only in a secondary copy ([University of Pavia](https://web.unipv.it/mobilita/950003947decreto_27_marzo)); the Gazette issue is not acquired | As Gazette once acquired | Gazette PDF of GU n. 179/1998 | Candidate; acquisition needs a separate approved S03 step |
| [Alternative Fuels Observatory, Italy incentives](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/incentives-legislations) | Context for 2016-2018 | European Commission observatory; the visible timeline starts with the 2019 Ecobonus | Not assessed | HTTP read | Context only: no national purchase grant listed before 2019, which is not proof that none existed |
| [Commission competition case search](https://competition-cases.ec.europa.eu/search) | State aid decision for c. 79-bis of L 178/2020 (EVI-022) | Official Commission register of State aid cases | Not assessed | Interactive search; the page did not render for the automated reader | Selected as the source of record for EVI-022; search not yet executed |
| [Registro Nazionale Aiuti (RNA)](https://www.incentivitalia.gov.it/rna) | Italian register of authorised aid measures, cross-check for EVI-022 | MIMIT; its transparency section is public without login | Open-data section states some datasets have no reuse restriction; exact terms not read | Public transparency search | Selected as the secondary check for EVI-022; search not yet executed |

## Acquisition (S03)

- 2026-11-29: landing page, [first manifest](raw/SNAPSHOT_MANIFEST.csv).
- 2026-12-01: 72 files, 0 failed requests, [manifest](raw/SNAPSHOT_MANIFEST_20261201T145812Z.csv) with URL, referrer, retrieval time, SHA-256 and size. Script: [acquire_ev_incentives.py](acquire_ev_incentives.py); each run writes a new folder.
- 2026-12-01, second run: 5 Gazzetta Ufficiale files, 0 failed, [manifest](raw/SNAPSHOT_MANIFEST_20261201T151023Z.csv): Laws 145/2018 and 178/2020, DM 20 marzo 2019, DPCM 4 agosto 2022. Their URLs were found by web search or follow the Gazette ELI pattern; every file comes from the official site.
- 2026-12-01, third run: 32 files, 0 failed, [manifest](raw/SNAPSHOT_MANIFEST_20261201T152746Z.csv): 17 Gazette issues of amending and conversion acts (about 116 MB) and Normattiva pages with article versions (non-authentic). Identified changes are normalized: see the [amendment inventory](AMENDMENTS_INVENTORY.md).
- 2026-12-01, fourth run: 7 Normattiva version pages, 0 failed, [manifest](raw/SNAPSHOT_MANIFEST_20261201T153545Z.csv). This is still not proven to be the full history.
- 2026-12-01/02, gap-recovery batch: 43 files, 0 failed ([manifest 1](raw/SNAPSHOT_MANIFEST_20261201T230017Z.csv), [manifest 2](raw/SNAPSHOT_MANIFEST_20261201T230922Z.csv)): the 2012-2014 acts of the 2013-2015 scheme, five 2007-2010 acts (assessed), the two Gazette notices that resolve EVI-003 and EVI-017, and 26 Normattiva article versions. See [gap-recovery/](gap-recovery/README.md).
- The files are local until committed; the [storage contract](../../README.md#large-immutable-source-archives) requires the GitHub repository.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 version, certified rows, exclusions and limits |
| [AMENDMENTS_INVENTORY.md](AMENDMENTS_INVENTORY.md) | Applied and excluded amendments, and limits of the search |
| [amendments_ev_incentives.py](amendments_ev_incentives.py) | Dated rows created by the 2019-2022 amending acts |
| [normalize_ev_incentives.py](normalize_ev_incentives.py) | Builds `processed/` and the SQL loader from raw files (needs `pdftotext`) |
| [test_ev_incentives.py](test_ev_incentives.py) | S05/S06 checks; `--report` writes the QA JSON |
| [run_sql_validation.sh](run_sql_validation.sh) | S07/S08 in a disposable SQL Server container ([log](processed/S07_S08_SQL_RUN.log)) |
| [gap-recovery/](gap-recovery/README.md) | Additive step 2026-12-02: 2013-2015 scheme (4 events, 18 terms, 9 funding lines), date resolutions, amendment scan, [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) |
| [processed/](processed/) | Program, 28 legal events, 171 grant terms, 110 funding lines and stage reports |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** program, eligible vehicle/household, grant amount, funding, opening and closing dates.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Table | Rows from this source | Natural key | DDL |
| --- | ---: | --- | --- |
| `wds.incentive_programs` | 1 | program | [048](../../database/schema/048_incentive_programs.sql) |
| `wds.policy_events` | 28 | legal act | [049](../../database/schema/049_policy_events.sql) |
| `wds.incentive_grant_terms` | 171 | measure, article, vehicle category and condition, beneficiary, scrappage, component, cap, valid from | [050](../../database/schema/050_incentive_grant_terms.sql) |
| `wds.incentive_funding` | 110 | measure, article, item, fiscal year, kind | [050](../../database/schema/050_incentive_grant_terms.sql) |
| `wds.v_incentive_terms`, `wds.incentive_terms_known_at` | views | one row per term | [051](../../database/schema/051_incentive_views.sql) |

- Every table keys on `(source_id, source_snapshot_sha256)` plus a local ID; the natural key is enforced by the tests, not by SQL. Source ID `POLICIES_AND_INCENTIVES__EV_INCENTIVES` ([registry](../../database/source_catalog.csv)).
- `measure_item` is the letter or article **of the decree that states the funding line**. Funding kinds (ceilings, reallocations, shares, reserved subsets, residuals) must not be summed together.
- **Filter by `applies_from` and `applies_to` of the view, never by `valid_from` alone** (empty where no start date is proven; `applies_from` then uses the publication date). `valid_to` is the date the act states; `applies_to` also applies a later replacement. Check `quality_flag`. Fund increases, ceilings, splits, reserves and reductions (negative) overlap: do not sum across kinds or acts. For percentage increases (ISEE, taxi/NCC), `vehicle_condition` names the base article.
- **Database state:** verified only in a disposable SQL Server 2025 container on 2026-12-01; no persistent deployment is claimed.

## Integration

Eligibility, budgets, planned grant amounts, scrappage rules and dates. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
