# Ecobonus active/completed bookings

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **ecobonus-bookings**

**Stage: S09 · Analysis Ready for one snapshot subset only** (74 of 79 counts, captured 2026-12-01): read [CERTIFICATION.md](CERTIFICATION.md) before use. **Additive S09 `ecobonus-bookings-S09-gr1` (2026-12-03):** 34 national figures printed in two MIMIT releases of 2024 (counts, EUR, shares), [certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md). No continuous history, no current funding amounts and no complete coverage are claimed; see [open issues](DISCREPANCIES.md).

## Source and purpose

- **Official source:** [Ecobonus active/completed bookings](https://ecobonus.mimit.gov.it/dati-e-numeri)
- **Original temporal grain:** Dashboard snapshots
- **Role in the study:** Usage of incentives, completed reservations and geographic uptake.

## Requirements (S01)

**Status: approved by the dataset owner on 2026-12-01.** These are requirements derived from the [project research focus](../../../README.md#research-focus), the [Phase 01 contract](../../README.md) and the [category analysis convention](../README.md#relationship-to-other-categories), not claims about what the source publishes. Source coverage and breakdowns were verified at assessment (S02) and profiling (S04) only for what the captures show; the source definitions of the measures were not captured (EBB-004). See the S04 profile.

### Research questions

They refine the project question "How do fiscal and EV policies relate to prices and demand?" Program rules, grant amounts and planned funding belong to [ev-incentives](../ev-incentives/README.md); this dataset covers their uptake.

1. **RQ1 — Utilization:** how much of each program's funding was reserved, used or still available, and at which dates?
2. **RQ2 — Uptake distribution:** how do bookings differ by territory and by vehicle category or other entity, where the source publishes them?
3. **RQ3 — EV adoption:** how is uptake associated with EV registrations ([Electric Mobility](../../electric-mobility/README.md))? A booking is not assumed to be a registration. Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 — Forecast information:** which utilization values were already public at a given forecast date?

### Variables

| Group | Variables |
| --- | --- |
| Identity | program, territory, vehicle category or other published entity, measure |
| Utilization | reservations (active and completed as the source defines them), commitments, used and remaining budget, in the original units |
| Time | observation date, publication time and retrieval time, kept separate; validity or reporting period where stated |
| Legal time | where the source states a policy event, `announced_date`, `enacted_date` and `effective_date`, kept separate |
| Lineage | `source_id`, `source_snapshot_sha256` |

### Geography, period and grain

- **Geography:** Italy, with the finest territorial detail actually published, to be confirmed on the source. No France, Germany or Spain comparator is required from this national source.
- **Period:** from 1970-01-01 through the latest published official observation at each acquisition, only where the source actually covers it. No rows are fabricated before the source begins; authentic earlier records are retained. The 2019–2025 scientific comparison does not limit acquisition, QA or SQL.
- **Target grain (provisional until S04):** one row per source, program, observation date, geography, vehicle category or other entity, and measure. A revised value from a newer snapshot is kept as a new version, not an overwrite.
- **Snapshots and flows:** a cumulative or point-in-time value is not treated as a period flow, and unpublished differences between snapshots are not presented as source observations.

### Required accuracy

- Values, units, labels and dates match the original source exactly: no rounding, estimation or imputation. Any converted field has an explicit name and leaves the original value intact.
- Every value traces to an immutable snapshot with its SHA-256 and retrieval time.
- A value or date that is not published or not verified stays null; relevant gaps and anomalies are documented in [DISCREPANCIES.md](DISCREPANCIES.md). An observation date is not inferred to be a publication date.
- Natural keys are unique, and every published measure in the acquired scope is either represented or listed as excluded with a reason.

## Source assessment (S02, 2026-12-01)

**Source selected.** Automated acquisition is blocked ([EBB-001](DISCREPANCIES.md)); the table records what was known before the owner captures. The search for other publishers was limited and does not show that no other official utilization series exists.

| Candidate | Relevance and coverage seen | Authority and reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- |
| [Portal "Dati e numeri"](https://ecobonus.mimit.gov.it/dati-e-numeri) | The page announces active and completed bookings and the geographic distribution of booked vehicles, updated daily. The HTML holds no values, only an embedded [Power BI public report](https://app.powerbi.com/view?r=eyJrIjoiN2U2ZGM5YjgtNjNkZS00ZDQxLWE2M2QtNTI3NmVhZjAyOTVmIiwidCI6ImFmZDBhNzVjLTg2NzEtNGNjZS05MDYxLTJjYTBkOTJlNDIyZiIsImMiOjh9). **Measures, breakdowns and history were not inspected** | Ministry portal. [Legal notice](https://ecobonus.mimit.gov.it/note-legali): CC BY 3.0 for site texts unless stated otherwise; no separate statement for the report data was seen. Its `robots.txt` did not list this page in the rules read; Microsoft's terms were not reviewed | Interactive report. A request to its internal data API was denied by the working environment's permission control | **Selected** primary source |
| [Portal "Risorse stanziate", 2022-2026](https://ecobonus.mimit.gov.it/risorse-stanziate-0) | Allocations by year and vehicle group; no bookings, used or remaining amounts seen in the page text read (the 2024 page was read only in part) | Same portal and notice | HTTP | Context only; planned funding belongs to [ev-incentives](../ev-incentives/README.md) |
| [dati.gov.it](https://www.dati.gov.it/) catalog | API search for `ecobonus` returned 0 datasets | National open-data catalog | HTTP API | No usable dataset found |
| Web search for MIMIT booking exports by region | One search; no official export identified in its results | Mostly secondary reporting | Web search | Not selected |
| Internet Archive | Two captures of the `ecobonus.mimit.gov.it` page listed (2025-12-24, 2026-10-20), not opened; the query for the earlier `ecobonus.mise.gov.it` host failed because the service reported it was offline | Third-party archive | CDX API | Not evidence of utilization history |

**Update after the owner captures:** they show booking counts (total, active, completed) for two-wheelers and commercial vehicles, their subcategories, 20 regions, and retrofit counts by fuel. One capture shows the update time and states 2026 funds. No time series or money value is visible in them. Whether other report views hold more history or measures is **not verified**.

**Re-assessment (2026-12-03)**, detailed in [gap-recovery/S02_SOURCE_ASSESSMENT.md](gap-recovery/S02_SOURCE_ASSESSMENT.md) with every URL checked:
- [MIMIT press releases](https://www.mimit.gov.it/it/notizie-stampa/ecobonus-dopo-un-mese-utilizzate-il-61-delle-risorse-stanziate-l80-delle-prenotazioni-prevede-una-rottamazione) publish dated national utilization figures, counts and euro, at least in July 2024. They are an S03 candidate (not acquired) and the first official evidence of history and money values.
- Microsoft's [Publish to web documentation](https://learn.microsoft.com/en-us/power-bi/collaborate-share/service-publish-to-web) states that data export from published visuals is not supported, so manual captures remain the only route (EBB-001).
- The Power BI terms of service (HTTP 403) and the two Internet Archive captures (fetch refused) were not read.
- No official download was found on the portal, dati.gov.it or the Invitalia home page.

**P01/P02 research (2026-12-03)**, in [gap-recovery/](gap-recovery/README.md): `www.mimit.gov.it` texts are CC BY 3.0 (images and logos excluded; no clause on press releases). A bounded inventory (two official lists read in full, 60 items; eight searches) found three pages with utilization figures: two MIMIT releases of 2024 and the portal FAQ residual-fund tables for 2022-2023. They are selected for one consolidated S03 handoff together with the Power BI views; **nothing is acquired yet**.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 version, scope, exclusions and limits |
| [gap-recovery/](gap-recovery/README.md) | Post-S09 recovery of 2026-12-03: P01/P02 research, the [S02 re-assessment](gap-recovery/S02_SOURCE_ASSESSMENT.md), the S03-S09 build of the release figures and its [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) |
| [raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv](raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv) | Second snapshot: two MIMIT releases, the portal FAQ, two legal notices and two robots.txt files (HTTP) |
| [raw/](raw/SNAPSHOT_MANIFEST.csv) | Four unchanged owner screenshots and their manifest |
| [normalize_ecobonus_bookings.py](normalize_ecobonus_bookings.py) | Manual transcription; builds the CSV and the SQL loader |
| [test_ecobonus_bookings.py](test_ecobonus_bookings.py) | S05/S06 checks; `--report` writes the QA JSON |
| [run_sql_validation.sh](run_sql_validation.sh) | S07/S08 in a disposable SQL Server container ([log](processed/S07_S08_SQL_RUN.log)) |
| [processed/](processed/) | Normalized CSV and stage reports |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** program, date or snapshot, reservations, commitments, used/remaining budget.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Acquisition (S03, 2026-12-01)

- The dataset owner took four screenshots of the public report, 16:28:08-16:29:30 UTC. They are copied byte for byte into `raw/` with SHA-256, size and capture time in the [manifest](raw/SNAPSHOT_MANIFEST.csv). Times come from the file names; the +01:00 offset is that of the curating machine.
- The owner stated that retrofit vehicles are included and that the file names give the order. Filters, browser and export options were not reported.
- The screenshots are images of the report, not a provider data export. No export file was supplied.
- To extend coverage, add new captures or a provider export as a **new** snapshot folder: detail pages, toggled views, the information panel, and any update time or funding year on the retrofit page. Never replace these files.
- **Second snapshot (2026-12-03, gap recovery):** `raw/20261203T155510Z/`, 7 files fetched over HTTP. robots.txt allows the paths, and the texts are CC BY 3.0 with attribution; photos were not archived. [Manifest](raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv), [details](gap-recovery/README.md#execution-status-s03-s09-p03-p07-2026-12-03). **Not yet committed.**
- The raw files are in the project GitHub repository (commit `8901ddd`) with bytes matching the manifest, checked 2026-12-01, as the [storage contract](../../README.md#large-immutable-source-archives) requires.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.incentive_utilization` and function `wds.incentive_utilization_known_at` ([052](../../database/schema/052_incentive_utilization.sql)): screenshot counts. `wds.incentive_utilization_reported` and `wds.incentive_utilization_reported_known_at` ([068](../../database/schema/068_incentive_utilization_reported.sql)): figures printed in releases, with original unit, approximation word and publication date |
| Natural record key | source, snapshot, program, report scope, geography level and name, dimension, entity, status and measure ([profile](processed/S04_PROFILE.md)) |
| Fields | funding year, count, unit, printed share, report update time and its basis, retrieval time, extraction method, quality flag |
| Source lineage | `source_id` and the SHA-256 of the screenshot that prints the value |
| Database state | Verified only in disposable SQL Server 2022 containers, on 2026-12-01 (052) and 2026-12-03 (052 + 069, renumbered 068 on 2026-12-03 and re-run); **no persistent deployment** |

The source has a distinct identifier even when its observations join other sources in the same SQL table. Its legal/reporting dates and validity intervals remain explicit.

## Integration

Usage of incentives, completed reservations and geographic uptake. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
