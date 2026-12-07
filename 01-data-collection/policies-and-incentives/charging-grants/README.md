# Charging infrastructure grants (MIMIT, MASE, MIT)

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **charging-grants**

**Stage: S09 · Analysis Ready for a defined subset only, v2** (63 events, 19 grant terms, 49 funding lines, 16 application windows, acts 2012-2026): read [CERTIFICATION.md](CERTIFICATION.md) before use. **Post-S09 reviewed (P01-P07, 2026-12-03):** additive certificate [charging-grants-GR1](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) adds the 2000-2001 Ministry of Environment grant and the 2018 PNIRE regional amounts under a companion source; not committed yet. Completeness is not claimed; see [open issues](DISCREPANCIES.md).

## Source and purpose

- **Official sources:** [MIMIT Bonus colonnine domestiche](https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche) ([2022-2024 edition](https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche-2022)) and [MASE PNRR Investimento 4.3](https://www.mase.gov.it/pagina/investimento-4-3-installazione-di-infrastrutture-di-ricarica-elettrica-0); v2: [Bonus colonnine imprese e professionisti](https://www.invitalia.it/incentivi-e-strumenti/bonus-colonnine-imprese-e-professionisti) (MiTE/MASE acts, Invitalia manager) and [PNIRE, DL 83/2012 art. 17-septies](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2012-06-22;83~art17septies!vig=2013-01-01) (MIT fund)
- **Original temporal grain:** Grant windows
- **Role in the study:** Public/domestic charger subsidies and funding windows where documented.

## Requirements (S01)

**Status: confirmed by the dataset owner on 2026-12-02.** Owner-decided scope: grants for private/domestic chargers **and** grants for public charging infrastructure. Questions are derived from the [project research focus](../../../README.md#research-focus) and the [Phase 01 contract](../../README.md); they are requirements, not claims about acquired data.

### Research questions

Refining the project question "How do fiscal and EV policies relate to prices and demand?":

1. **RQ1 — Grant chronology:** which national charging-infrastructure grants applied in Italy, and when was each announced, enacted, effective, opened and closed?
2. **RQ2 — Grant intensity:** what subsidy amount, ceiling or share and what funding applied to each infrastructure type and beneficiary over time?
3. **RQ3 — EV adoption and charging supply:** how are changes in grant availability, amount or funding associated with charging-point deployment and EV registrations? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 — Forecast information:** which grant information was already public at a given forecast date?

### Scope

- **Included:** national grants for private/domestic charging equipment (MIMIT domestic charger bonus) and national grants/calls for public charging infrastructure (MASE/MIT PNRR calls), each where an official act or call documents it.
- **Excluded, owned elsewhere:** AFIR deployment obligations and targets ([afir-charging-mandates](../afir-charging-mandates/README.md)); vehicle purchase and scrappage grants ([ev-incentives](../ev-incentives/README.md)); tax and ownership benefits ([ev-tax-benefits](../ev-tax-benefits/README.md)); charging points and tariffs ([Electric Mobility](../../electric-mobility/README.md)).
- **Open for S02:** the exact acts, calls, competent authorities, official URLs, first available year and reuse terms of both strands are not yet identified; S02 must establish them from primary sources. Regional or municipal charger grants are out of scope unless S02 shows a national act governing them. *S02 outcome (v2):* the private strand also covers the national business/professional bonus (DL 104/2020, DM 358/2021), and the public strand the MIT PNIRE fund (2012 onwards), both national acts.

### Variables

| Group | Variables |
| --- | --- |
| Identity | program, call/window, competent authority, legal act or call document (type, title, official URL) |
| Eligibility | infrastructure type (private/domestic, public; power class where published), beneficiary type, eligible costs, other published conditions |
| Money | subsidy amount, percentage, ceiling, allocated funding and later changes to it, in original units (EUR where published) |
| Legal time | `announced_date`, `enacted_date`, `effective_date`, application opening and closing dates, kept separate |
| Information time | publication time and retrieval time, kept separate from legal and validity dates |
| Lineage | `source_id`, `source_snapshot_sha256` |

### Geography, period and grain

- **Geography:** Italy, national measures. A territorial limit stated by a measure (e.g. a regional allocation of a call) is kept as a condition/qualifier, not as a separate geography source. No France/Germany/Spain comparator is required for this source.
- **Period:** from 1970-01-01 through the latest published official observation at each acquisition, only where the source actually covers it. No rows are fabricated before the source begins; authentic earlier records are retained. The 2019–2025 scientific comparison does not limit acquisition, QA or SQL.
- **Target grain:** grant terms — one row per program, call/window, infrastructure type, beneficiary type and amount band, with a validity interval; further published amount-changing conditions extend the key. Legal events — one row per legal act or call document. A revision is a new dated version, not an overwrite.

### Required accuracy

- Amounts, percentages, ceilings, dates and eligibility conditions match the cited official act or call exactly: no rounding, estimation or imputation.
- Every value traces to an official document in an immutable snapshot with SHA-256 and retrieval time. Legal values are checked against the primary act; a summary web page or press release alone is not enough where the act is available.
- An unpublished or unverified value stays null and is documented in [DISCREPANCIES.md](DISCREPANCIES.md). A date in a link title is not an announcement, enactment or effective date.
- Natural keys are unique; every act or call in the acquired scope is either represented or listed as excluded with a reason.

## Source assessment (S02, 2026-12-02)

| Source | Use | Authority and coverage seen | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| [MIMIT Bonus colonnine domestiche 2022-2024](https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche-2022) and [2026-2030](https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche) | Measure pages, linked directorial decrees, notices, FAQ, PDFs | Competent ministry; editions from DPCM 4 agosto 2022 and DPCM 10 giugno 2026 | [Legal notice](https://www.mimit.gov.it/it/note): texts CC BY 3.0 IT unless stated (as assessed for ev-incentives) | HTTP download | Selected (strand A, private/domestic) |
| [MASE PNRR M2C2 Investimento 4.3](https://www.mase.gov.it/pagina/investimento-4-3-installazione-di-infrastrutture-di-ricarica-elettrica-0) | DM 10/11 2023, DM 109/110 2024, 2023-2024 calls, ranking/amending decrees, FAQ, annex archives | Competent ministry (DG IE / DG PIF); 2023-2026 documents listed | [Legal notice](https://www.mase.gov.it/portale/note-legali-e-informativa-privacy): data CC-BY 4.0 unless stated; documents "conformi agli atti originali" | HTTP download (`robots.txt` returns 403, not a disallow rule; pages served normally) | Selected (strand B, public) |
| [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/eli/id/2022/10/04/22A05633/sg) | DPCM 4 agosto 2022 official text | Official gazette | Not verified (site rejected legal-notice requests for ev-incentives) | ELI page only | Selected for that act |
| [Invitalia, Bonus colonnine imprese e professionisti](https://www.invitalia.it/incentivi-e-strumenti/bonus-colonnine-imprese-e-professionisti) | DL 104/2020 (GU copy), DM MiTE 358/2021, DD MASE 10 ottobre 2023 (x2), DD 7 marzo 2024 | Measure manager (in-house agency) hosting the signed ministerial acts; measure is MiTE/MASE, not MIMIT (corrects v1 CG-002); 2020-2024 | [Legal notes](https://www.invitalia.it/note-legali): no commercial reproduction, cite the source (CG-013); acts are official texts | HTTP download | Selected in v2 (private strand, businesses/professionals) |
| [Normattiva](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2012-06-22;83~art17septies!vig=2013-01-01) and [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/eli/id/2018/06/20/18A04300/sg) | DL 83/2012 art. 17-septies as in force 1 Jan 2013; DPCM 26 settembre 2014 and DPCM 1 febbraio 2018 (ELI pages and GU PDF of Allegato A) | Official legal databases; 2012-2018 | Official acts (L. 633/1941 art. 5); GU terms not verified | HTTP download | Selected in v2 (public strand, PNIRE) |
| DM/DD 503/2015 (PNIRE assignment to regions) | Regional allocation | Text not found online | — | — | Not acquired: CG-014 |
| DD MiSE 27 giugno 2022 on Invitalia site | — | Concerns L. 181/1989 crisis areas, not charging | — | — | Rejected (out of scope) |
| Invitalia, press, trade sites | Context | Manager / secondary | — | — | Evidence only, never the source of a legal value |

## Acquisition (S03)

- 2026-12-02: 105 files saved, 6 failed on DNS/timeout, [manifest](raw/SNAPSHOT_MANIFEST_20261202T142548Z.csv) with URL, referrer, UTC retrieval time, SHA-256 and size. Script: [acquire_charging_grants.py](acquire_charging_grants.py); each run writes a new folder and never touches existing ones.
- 2026-12-02, retry: the 6 failed 2026 MIMIT documents, 0 failed ([manifest](raw/SNAPSHOT_MANIFEST_20261202T143111Z.csv)).
- 2026-12-02: Gazzetta Ufficiale n. 232 of 4 October 2022 (DPCM 4 agosto 2022 text; the ELI page has no act text), 0 failed ([manifest](raw/SNAPSHOT_MANIFEST_20261202T143240Z.csv)).
- 2026-12-02 (v2): 14 files, 0 failed ([manifest](raw/SNAPSHOT_MANIFEST_20261202T151359Z.csv)): Invitalia business/professional bonus pages and acts, Invitalia legal notes, Normattiva art. 17-septies, GU pages/PDF for the PNIRE DPCMs, the MIMIT press release and Invitalia FAQ for the first 2024 window. The seven 2026 MASE archives already in `20261202T142548Z` are read in place (members extracted to a temporary folder only).
- About 60 MB, committed to the GitHub repository under `raw/` as the [storage contract](../../README.md#large-immutable-source-archives) requires: all 126 manifest files and the 4 manifests are tracked at commit `47b0372`, and every git blob equals its manifest SHA-256 ([P01 baseline](gap-recovery/P01_BASELINE_20261203.json)). The S07/S08 SQL logs in `processed/` were excluded by the root `.gitignore` rule `*.log` (CG-017); since 2026-12-03 a dataset-local [.gitignore](.gitignore) un-ignores them, and they are published once committed.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 version, certified rows, fingerprints and limits |
| [corrections.json](corrections.json) | Exact-key corrections (empty: none applied) |
| [acquire_charging_grants.py](acquire_charging_grants.py) | S03 download into new immutable snapshots |
| [normalize_charging_grants.py](normalize_charging_grants.py) | Builds `processed/` and the SQL loader from raw files (needs `pdftotext`, and libarchive `bsdtar` for archive members) |
| [test_charging_grants.py](test_charging_grants.py) | S05/S06 checks; `--report` writes the QA JSON |
| [run_sql_validation.sh](run_sql_validation.sh) | S07/S08 in a disposable SQL Server container ([v2 log](processed/S07_S08_SQL_RUN_v2.log), [v1 log](processed/S07_S08_SQL_RUN.log)) |
| [validate_charging_grants_s08.sql](validate_charging_grants_s08.sql) | Cross-dataset and temporal checks with ev-incentives |
| [processed/](processed/) | Programs, events, terms, funding, windows, snapshots CSVs, [S04 profile](processed/S04_PROFILE.md), QA report |
| [gap-recovery/](gap-recovery/) | Post-S09 P01: [first frozen baseline](gap-recovery/P01_BASELINE_20261203.json) and [completed baseline r2](gap-recovery/P01_BASELINE_20261203_r2.json) (inspections, ledger status, every open gap quantified), built read-only by [build_p01_baseline.py](gap-recovery/build_p01_baseline.py); P02-P07 (search log, acquisition, additive rows, date resolutions, SQL gate, [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) in the [gap-recovery README](gap-recovery/README.md) |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** program, infrastructure type, subsidy amount, application windows and scope.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Table | Rows from this source | Natural key (tested) | DDL |
| --- | ---: | --- | --- |
| `wds.incentive_programs` | 4 | program | [048](../../database/schema/048_incentive_programs.sql) |
| `wds.policy_events` | 63 | legal act / call document | [049](../../database/schema/049_policy_events.sql) |
| `wds.incentive_grant_terms` | 19 | measure, article, infrastructure type, condition, beneficiary, valid from | [050](../../database/schema/050_incentive_grant_terms.sql) |
| `wds.incentive_funding` | 49 | measure, item, fiscal year, kind | [050](../../database/schema/050_incentive_grant_terms.sql) |
| `wds.incentive_application_windows` | 16 | measure, window label | [059](../../database/schema/059_incentive_application_windows.sql) (new) |

- Source ID `POLICIES_AND_INCENTIVES__CHARGING_GRANTS` ([registry](../../database/source_catalog.csv)); every row keys on `(source_id, source_snapshot_sha256)` of the act that states it. Column use and units: [S04 profile](processed/S04_PROFILE.md).
- MIMIT `cap_eur` is the maximum grant per applicant; MASE `price_cap_eur` is the maximum eligible cost per charging station and `percent_value` an upper bound (CG-009). Do not sum funding across kinds or acts. v2 kinds: `fund_endowment` (statutory fund), `earmark`, `resource_share` (percent of a fund), `call_allocation`, `concession_total` (EUR granted by a concession decree, re-determined at final payment); for the business bonus `fiscal_year` is the 2020 fund year, for concession totals the decree year.
- Window times are Europe/Rome local time as written; MASE call windows have rule text only (CG-004). `public_known_date` is NULL unless proven (CG-008).
- **Database state:** verified only in a disposable SQL Server 2022 container on 2026-12-02; no persistent deployment is claimed.

The source has a distinct identifier even when its observations join other sources in the same SQL table. Its legal/reporting dates and validity intervals remain explicit.

## Integration

Public/domestic charger subsidies and funding windows where documented. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
