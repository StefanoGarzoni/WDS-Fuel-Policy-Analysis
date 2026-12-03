# City/regional ZTL and LEZ

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **local-emission-zones**

**Stage: S09 · Analysis Ready for a defined subset only** (48 of 67 rule rows, 17 of 23 condition texts, 560 list rows as printed; [certificate](CERTIFICATION.md)). It does **not** include the 2026 annex or say which rules apply today. The data are the Regione Lombardia regional vehicle limitations as written in five Giunta acts (2020, 2023, 2024, 2025 partially, 2026). They are **not** an in-force history, and **no** city ZTL or LEZ is covered (including Milan Area B and Area C), nor any other region. The S04 ER entry and the shared database documents were synchronized on 2026-12-01. Read the [open issues](DISCREPANCIES.md) before use. **Post-S09 (2026-12-03):** P01-P07 reviewed; additive [`local-emission-zones-GR1`](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) certifies 3 more rows (DGR 4843/2025 Euro 5 calendar; 16 rules and 6 condition texts loaded, not certified) in the [gap-recovery workspace](gap-recovery/README.md). Open: BURL publication dates and acts before 2020 (owner handoff).

## Source and purpose

- **Official source:** [Regione Lombardia, permanent air-quality measures](https://www.regione.lombardia.it/ambiente-e-territorio/qualita-dell-aria/misure-permanenti-per-migliorare-la-qualita-dell-aria)
- **Original temporal grain:** City/region events
- **Role in the study:** Access bans by Euro emission class, exemptions and local enforcement.

## Requirements (S01)

**Status: drafted on 2026-12-01 under the dataset owner's blanket authorization to run all stages without per-step approval. The owner has not individually reviewed or confirmed these requirements.** They are derived from the [project research focus](../../../README.md#research-focus), the [Phase 01 contract](../../README.md) and the [category analysis convention](../README.md#relationship-to-other-categories); they are requirements, not claims about acquired data.

**Owner scope decision (2026-12-03):** the owner accepted the scope "Lombardy regional acts only". Municipal ZTL/LEZ (including Milan Area B and Area C) and other regions are out of scope for this dataset and are not covered; their absence is not evidence of no restriction. The geography line and RQ1–RQ4 below apply within this scope. The owner did not individually review the rest of the requirements text, which is unchanged.

### Research questions

1. **RQ1 — Chronology:** which city and regional access restrictions based on emission class exist, and when was each announced, enacted and made effective, postponed or replaced?
2. **RQ2 — Exposure:** which vehicle category, fuel and Euro class is restricted, in which area, on which days, hours and season?
3. **RQ3 — Demand channel:** how are these restrictions associated with fuel demand and EV adoption? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 — Forecast information:** which restriction calendar was already public at a given date?

National and EU vehicle policy acts belong to [environmental-regulations](../environmental-regulations/README.md).

### Variables

| Group | Variables |
| --- | --- |
| Identity | issuing authority, legal act (type, number, date, title, official URL) |
| Restriction | vehicle category, fuel, Euro class, scheme (ZTL, LEZ, regional limitation) |
| Space and time | area as defined by the act, days, hours, season |
| Legal time | `announced_date`, `enacted_date`, `effective_date` and end or postponement, kept separate |
| Conditions | exemptions, derogations, alternative compliance schemes, enforcement |
| Information time | publication time and retrieval time, separate from legal and validity dates |
| Lineage | `source_id`, `source_snapshot_sha256`, document location of each value |

### Geography, period and grain

- **Geography:** Italian cities and regions. Acquisition proceeds by explicit jurisdiction; a jurisdiction that was not acquired is not covered, which is different from having no restriction.
- **Period:** from 1970-01-01 through the latest published official act at each acquisition, only where the source covers it. No rows are fabricated before or between acts. The scientific comparison is 2019–2025 and does not limit acquisition, QA or SQL.
- **Target grain:** one row per legal act version, jurisdiction, area, vehicle category, fuel, Euro class and time regime, with the effective start date stated by that act. A postponement or replacement is a new dated version, not an overwrite.

### Required accuracy

- Classes, areas, days, hours, seasons and dates match the cited official act exactly: no estimation, imputation or inference from press or infographics.
- Every value traces to an official document in an immutable snapshot with its SHA-256.
- A value that is not stated or not verified stays null and is documented in [DISCREPANCIES.md](DISCREPANCIES.md). A planned start date is not evidence that a restriction was applied or enforced.
- Natural keys are unique. Every act in the acquired scope is represented or listed as excluded with a reason.

## Source assessment (S02, 2026-12-01)

| Source | Use | Authority and coverage seen | Access and reuse seen | Decision |
| --- | --- | --- | --- | --- |
| [Regione Lombardia, permanent air-quality measures](https://www.regione.lombardia.it/ambiente-e-territorio/qualita-dell-aria/misure-permanenti-per-migliorare-la-qualita-dell-aria) | Index and attachments: Giunta resolutions (DGR), decrees, municipality lists | Competent region; page lists documents dated 2008–2026 and is not shown to be a complete act history | `robots.txt` allows all. [Legal notice](https://www.regione.lombardia.it/attivita-istituzionali/comunicazione-istituzionale/policy/note-legali): copyright, all rights reserved unless a licence is stated; commercial use needs written permission; citation for study allowed with credit and source URL; downloadable material is free under the holder's conditions; no automated-access clause seen | **Selected** |
| [BURL, regional official bulletin](https://www.consultazioniburl.servizirl.it/ConsultazioneBurl/) | Official publication date of each act | Official bulletin | Script-driven search application; no `robots.txt` (404) | Candidate, **not acquired** |
| [Comune di Milano](https://www.comune.milano.it/) (Area B, Area C) | City LEZ and ZTL acts | Competent city; content not assessed | **Blocked:** `robots.txt` answered HTTP 403 to a generic client on 2026-12-01; no further request made by any tool (LEZ-001) | Blocked |
| [MoVe-In](https://www.movein.regione.lombardia.it/) | Kilometre-allowance alternative scheme | Regional service | Not assessed beyond the missing `robots.txt` | Context only through the DGR texts |
| Other regions and other cities (including Piemonte, Veneto, Emilia-Romagna, Roma, Torino, Bologna) | Their own restrictions | Not assessed | Not assessed | Deferred, **not covered** |
| Press, associations, aggregators found by web search | Discovery only | Not authoritative | Not applicable | Rejected as value sources |

**Acquisition method:** plain HTTP GET of public pages and files with a generic client name and a pause between requests. Before the scripted download, the same public page and legal notice were read with the session's web-fetch tool.

**Selected scope:** documents offered by the regional page above on vehicle circulation limitations. Nothing else is covered: no other region, no municipal ZTL or LEZ (including Milan Area B and Area C), no temporary smog-episode measures, no national or EU acts, and no biomass heating, open burning or livestock measures that share the same page.

**Reuse limit:** the files are kept for non-commercial study in the project's private repository, credited to Regione Lombardia with their source URL. The legal notice does not grant an open licence. The owner must check these terms before any redistribution or publication of the originals.

## Acquisition (S03, 2026-12-01)

- Run 1: 47 files stored, 0 failed, 11 page links excluded as out of scope ([manifest](raw/SNAPSHOT_MANIFEST_20261201T170940Z.csv) with URL, referrer, retrieval time, SHA-256, size and server `Last-Modified`).
- Run 2: one request for Annex 1 of DGR 4843 failed; nothing stored ([manifest](raw/SNAPSHOT_MANIFEST_20261201T171201Z.csv), LEZ-002).
- Script: [acquire_local_emission_zones.py](acquire_local_emission_zones.py); each run writes a new folder. The files are committed (3b5ba97); the pushed state has not been verified (see [certificate](CERTIFICATION.md)).

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Issues LEZ-001 to LEZ-017; [corrections.json](corrections.json) is empty |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 version, certified rows, exclusions and limits |
| [gap-recovery/](gap-recovery/README.md) | Post-S09 P01-P07: baseline, search log, snapshot `20261203T161508Z`, companion rows, SQL gate, [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) |
| `raw/` | Immutable snapshots and manifests (about 50 MB) |
| `processed/` | [S04 profile](processed/S04_PROFILE.md), [S05 QA](processed/S05_QA_REPORT.md), [S06 notes](processed/S06_NORMALIZATION_NOTES.md), [S07/S08 report](processed/S08_INTEGRATION_VALIDATION.md), three normalized CSV files |
| [normalize_local_emission_zones.py](normalize_local_emission_zones.py) | Transcription, extraction, CSV and loader generation (needs `pdftotext`) |
| [test_local_emission_zones.py](test_local_emission_zones.py) | `python -B -m unittest test_local_emission_zones` |
| [load_local_emission_zones_sqlserver.sql](load_local_emission_zones_sqlserver.sql) | Generated transactional loader |
| [validate_local_emission_zones_s08.sql](validate_local_emission_zones_s08.sql), [run_sql_validation.sh](run_sql_validation.sh) | Disposable SQL Server 2022 validation |

## Data and use limits

67 rule rows, 23 verbatim condition sections and 560 municipality-list rows.

- A row is what **one act** says. Later acts repeat earlier rules: never count or sum rows across acts, and never read a planned date as applied or enforced.
- The start of the 6846 annex and the end of the 2634 text are unknown (LEZ-003). No acquired text defines the Euro 5 rules that follow the postponement to 2027-10-01 (LEZ-004).
- Apply exemptions and derogations from the condition texts; rule rows do not include them.
- Municipality lists are the September 2026 version only (LEZ-005). The over-30,000-inhabitant filter and excluded road sections are not modelled.
- For forecasting, no row is proven public before its retrieval on 2026-12-01.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.access_restrictions`, `wds.access_restriction_conditions`, `wds.access_restriction_zone_municipalities`; view `wds.v_access_restriction_euro5_schedule`; function `wds.access_restrictions_known_at` ([054](../../database/schema/054_access_restrictions.sql)) |
| Natural record key | source, snapshot, jurisdiction, act, record type, vehicle category, fuel, Euro class, area ([profile](processed/S04_PROFILE.md)) |
| Source lineage | `source_id` and immutable `source_snapshot_sha256`; `supporting_snapshot_sha256` where a second act supports a row |
| Database state | Verified only in a disposable SQL Server 2022 container; **no persistent deployment** |

## Integration

The tested cross-dataset join is at region level (`IT-25`, project-assigned) and reduces rules to the target grain first; see the [S08 report](processed/S08_INTEGRATION_VALIDATION.md). For shared conventions, see the [Phase 01 data contract](../../README.md).
