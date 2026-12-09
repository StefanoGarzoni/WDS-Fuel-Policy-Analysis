# Phase 01 — Data Collection & Integration

**Responsibility update (2026-12-08):** [Phase 1 final delivery contract](PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md). This workstream delivers audited, complete-in-scope data, schema, documentation and reproducibility on main. M5 is branch consolidation/merge and technical handoff; physical integrated database build, load and restore are the separate receiving team's tasks. Earlier M5/physical-build references are historical for this workstream, not waived technical validations.

The repository organizes datasets by **research domain** and then by **source**. A category README maps all its dataset folders; each dataset README documents official links, fields, local artifacts, transformations and its discrepancy ledger.

**Integrated database (2026-12-05):** [B03E2 certified checkpoint](database/b03e2_review_20261205.json), 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables and migrations 001–068. [B03F0 capacity PASS](database/b03f0_review_20261208.json), [B03F1 first-quarter candidate](database/B03F1_INTEGRATED_LOAD_20261208.md) and [build/restore contract](database/BUILD_RESTORE.md). Separate later-category work is not included in this count.

**Current source handoff:** 42 active scoped S09 certificates, one explicit exclusion (D13), 81 ordered migrations and 95 table definitions. See [global handoff](PHASE1_GLOBAL_HANDOFF_20261208.md) and [machine-readable index](gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json). Final source handoff acceptance PASS (2026-12-09); [closure record](PHASE1_CLOSURE_20261209.md). The physical database build is independent and remains open.

## Categories and what is beneath each one

| Category | Source folders | Data you find beneath it | Research role |
| --- | ---: | --- | --- |
| [Fuel Market & Petroleum Prices](fuel-market/README.md) | 13 (13 S09, defined source scopes) | MASE/MIMIT pump prices, Brent, EUR/USD, EU prices, refined fuels, margins, refineries, stocks and OPEC | Direct determinants of retail price |
| [Fiscal Policies & Incentives](policies-and-incentives/README.md) | 8 (8 S09; 8 post-S09 GR1 additive certificates) | Ecobonus, public grants, regulations, low-emission zones and EU standards | Fiscal transmission and policy exposure |
| [Electric Mobility](electric-mobility/README.md) | 10 (10 S09; 10 post-S09 selected dispositions) | EV registrations and fleet, charging points and tariffs, vehicle affordability | Adoption and indirect fuel-demand channel |
| [Socioeconomic Drivers & Fuel Demand](socioeconomic-demand/README.md) | 7 (7 scoped S09) | Fuel deliveries, income, inflation, traffic, imports and tourism | Demand mechanisms and confounding controls |
| [Events, News & Geopolitics](events-and-news/README.md) | 5 (4 S09, post-S09 reviewed; 1 closed by D13) | Verified legal events, press, GDELT coverage, OPEC announcements and sanctions | External shocks and information timing |
| **Total** | **43** | Each dataset has its own description and error register | |

Current Category 3 recovery checkpoints are indexed in the [Electric Mobility recovery overview](electric-mobility/gap-recovery/README.md); additive certificates preserve earlier scopes without changing the dataset count.

[Data collection reference notebook](resources/README.md) · [Python requirements](requirements.txt) · [Repository conventions](../CONTRIBUTING.md)

## Temporal acquisition and certification policy (updated 2026-11-22)

- **Requested minimum date:** 1970-01-01, **subject to actual provider availability**. Do not fabricate historical rows if a source begins later; retain valid pre-1970 original observations rather than discarding them.
- **Requested upper boundary:** rolling present, interpreted as the latest *published* official observation accessible at each acquisition (not necessarily today's calendar date, since markets have nontrading days and publications are delayed).
- **Every source:** acquire, profile, validate, normalize, integrate and certify **all of its original available history** in this horizon, regardless of whether dates fall inside the 2019–2025 main research comparison. Do not limit SQL facts or QA to that scientific subset.
- **Versioned snapshots:** an original downloaded snapshot has a fixed SHA-256 and acquisition date. As newer dates become available, store new immutable snapshots; compare revised historic values and re-certify before publishing new source versions.
- **Source-specific exceptions:** e.g., original ECB EUR/USD reference fixings only begin in 1999, MIMIT station archives begin in 2015, MASE weekly sample begins in 2005. These are legitimate source-limited coverages, not invented missing rows.
- **S09 rule:** requires verified original-source dates, the explicitly documented acquired and validated scope, published QA, exact SQL load/reconciliation, cross-source checks and a versioned certification. Unavailable publications and excluded observations remain explicit; S09 does not certify unacquired history. A raw data archive or an ephemeral synthetic schema test is insufficient.

## Standard dataset lifecycle

Every source folder follows the same nine-stage process. The [category catalogs](#categories-and-what-is-beneath-each-one) report the **latest stage evidenced by versioned artifacts**, not an automatic declaration that every possible source-quality issue is resolved.

| Stage | Name | Procedure | Evidence / output |
| --- | --- | --- | --- |
| **S01** | **Requirements Definition** | Define research questions, variables, geography, period, target grain and required accuracy. | Source requirements in the dataset README. |
| **S02** | **Source Discovery & Assessment** | Find candidate providers; assess relevance, historical coverage, authority, license and acquisition method. | Selected sources and official URLs. |
| **S03** | **Data Acquisition** | Retrieve via download/API/permitted scraping; preserve original files, version, retrieval time and checksum. | Immutable `raw/` snapshots. |
| **S04** | **Data Profiling & Schema Design** | Profile real fields, types and coverage; design reusable logical SQL entities, natural keys and source-to-column mappings. | Schema profile, source mapping and ER entry; no database write. |
| **S05** | **Data Quality & Verification** | Check duplicates, gaps, outliers, cross-source consistency and arithmetic; research anomalies independently and record the decision. | Tests and `DISCREPANCIES.md`. |
| **S06** | **Cleaning & Normalization** | Apply only verified, traceable corrections; standardize units, dates, codes and keys, keeping source values intact. | Normalized `processed/` files and QA reports. |
| **S07** | **Database Integration** | Create canonical shared or source-specific SQL tables, constraints, versioned migrations and transactional loaders. | Executed schema, population logs and verified row counts. |
| **S08** | **Integration & Analytical Validation** | Check joins across datasets, geography, products and incompatible time grains; prevent information leakage from future releases. | Consistent derived analysis views and join tests. |
| **S09** | **Certification & Publication** | Re-run regression tests; review provenance, discrepancy decisions and known limitations; assign a reproducible version. | Versioned, documented **Analysis Ready** dataset. |

### Status interpretation

- **S02 · Catalogued:** source, intended variables and provider link are recorded; a source page alone is not an acquired dataset or completed rights/coverage audit.
- **S03 · Acquired:** at least one original raw artifact is stored; cleaning and quality certification are separate.
- **S04 · Parsing:** source files and parsing/test code are present; the parser is not proof of independently reconciled results.
- **S06 · Normalized:** validated analysis rows, normalized exports and QA/test evidence are present; SQL integration remains a distinct stage.
- **S09 · Analysis Ready:** reached only after validated database integration, cross-dataset checks and publication review.

Intermediate S01, S05, S07 and S08 statuses are available when their own outputs are demonstrably the latest completed work. The status is **evidence-based**, not derived from the existence of a README, an unexecuted SQL loader or an empty discrepancy log. Unresolved anomalies remain documented and can restrict only their affected observations.

### Release gates

**Validated Dataset:** passes stages S01–S06 for the intended analysis subset. **Integrated Dataset:** passes S07–S08. **Analysis Ready:** passes S09. Failing a check returns the dataset to the responsible stage; a proposed arithmetic repair never replaces independently verified source evidence.

## Research-to-data workflow

```mermaid
flowchart TD
    A["Formulate research questions and hypotheses"] --> B["Identify measurable variables, geography and time ranges"]
    B --> C["Discover candidate datasets and original sources"]
    C --> D{"Reliable, relevant and reusable?"}
    D -- "No" --> C
    D -- "Yes" --> E["Retrieve source files / APIs and preserve immutable snapshots"]
    E --> F["Profile columns, types, units, periods and coverage"]
    F --> G["Define atomic schema and SQL-compatible keys"]
    G --> H["Validate duplicates, gaps, outliers and cross-source consistency"]
    H --> I{"Discrepancy found?"}
    I -- "Yes" --> J["Record evidence in dataset DISCREPANCIES.md"]
    J --> K["Verify original values with authoritative external sources"]
    K --> L{"Replacement proven?"}
    L -- "Yes" --> M["Version an exact-match correction for processed data"]
    L -- "No" --> N["Flag uncertainty and restrict affected analyses"]
    M --> O["Re-run validation and tests"]
    N --> O
    I -- "No" --> O
    O --> P["Load normalized facts into compatible SQL tables"]
    P --> Q["Build time-aligned analytical views"]
    Q --> R["Statistical analysis, AI experiments and forecasting"]
    R --> S["Report results, limitations and provenance"]
```

## Inside every dataset directory

| Item | Content and responsibility |
| --- | --- |
| `README.md` | Dataset identity, source link, purpose, original granularity, target columns and local file map |
| `DISCREPANCIES.md` | Unique issue IDs, source rows, anomalies, verification evidence, corrections and decisions |
| `raw/` | Original source files and dated snapshots, never silently rewritten |
| `processed/` | Normalized CSV/SQL-ready facts, reconciliation reports and derived outputs |
| `*.py` / `*.sql` | Acquisition, parsing, validation, regression tests and database transformations |
| `corrections.json` | Machine-readable, exact-key verified overrides where a source needs a correction |

Only applicable data/code directories and files are maintained for each source; the `README.md` and `DISCREPANCIES.md` provide the common navigation contract.

## Database design, table reuse and provenance

**Design at S04; deploy at S07.** A source folder is an acquisition unit, not necessarily a physical SQL table. The [database architecture](database/README.md) owns the shared schema, while each dataset README records its source-to-SQL field mapping. The ER inventory distinguishes **DDL defined**, **logical draft**, **candidate table** and **verified DB deployment**.

- **Reusable facts:** MASE monthly and weekly share `wds.fuel_prices`; the EU Weekly Oil Bulletin uses `wds.eu_oil_bulletin_prices`. Period grain and source stay explicit. Station-level MIMIT reports map to `wds.station_fuel_prices` rather than losing station identity.
- **Stable lineage:** Every dataset owns a repository-wide `source_id` from [source_catalog.csv](database/source_catalog.csv). Physical rows also reference `(source_id, source_snapshot_sha256)`, linking to the exact immutable input file in `wds.source_snapshots`.
- **Shared source registry:** `wds.data_sources` maps the identifier to its category, dataset folder and provider URL. Natural/primary keys include source + geography + period + frequency + product/entity qualifiers.
- **Compatibility:** Type and unit conversions belong in source-specific ETL, not in ad hoc joins; the source README documents CSV-to-table column mappings. Table definitions and versioned changes belong in `database/schema/`.
- **No implied deployment:** Having a `CREATE TABLE`, an SQL loader or a database design in Git does not establish that tables were executed or populated in a connected SQL Server instance.

## Large immutable source archives

The private project GitHub repository is the authoritative store for all project artifacts: original source bytes, derived data, code (including historical and unused project scripts), QA, evidence, dependencies and documentation. Store manageable files in each dataset's existing `raw/`, `processed/` and code locations. Store large immutable files as GitHub Release assets in this same repository, linked by dataset manifests containing exact SHA-256, size, asset ID and retrieval instructions. Local copies are working caches or backups, not the sole authoritative store. Respect source-specific access and reuse rights; document any genuinely blocked upload explicitly. Every new version retains its original bytes and provenance tied to `wds.source_snapshots`. Both MIMIT historical feeds are independently **S09 for all 47 original quarterly pairs (2015 Q1–2026 Q3)**; the [94 immutable original archive assets](fuel-market/mimit-station-prices/manifest/github_release_assets.json) remain in GitHub Releases. See [historical price certification](fuel-market/mimit-station-prices/CERTIFICATION.md) and [historical registry certification](fuel-market/mimit-station-registry/CERTIFICATION.md). SQL validation may run locally in a disposable SQL Server 2022 environment with source-pinned proof files; hosted Actions are not required, and no permanent database is implied.

## Shared data contract

- **Identity:** `source_id`, period, country/region and the source-specific product, policy or entity key.
- **Time:** preserve daily, weekly, monthly, annual and event-driven records at their native frequency; record observation, publication and retrieval times separately.
- **Units:** store original units; convert and name derived fields explicitly (e.g. `retail_price_eur_l`, `brent_usd_barrel`).
- **Atomicity:** one fact per key and observation period; separate `fuel_prices`, `oil_market`, `fx_rates`, `policy_events`, `ev_registrations`, `ev_fleet`, `charging_infrastructure`, `fuel_demand`, `macro_controls` and `news_events` tables.
- **Quality:** enforce unique keys, valid values, documented missing periods, source-backed correction manifests and repeatable tests.
- **Integration:** joins use shared geography and valid time; mixed-frequency indicators remain distinguishable and forecasting features respect their actual public release date.

**Price mechanism:** crude + refined product markets + currency + fiscal components + distribution conditions → pump prices. **Mobility mechanism:** regulation and incentives → EV adoption/charging → fuel demand → potential long-run price response.

## Canonical SQL namespace and execution

The project's canonical tables use the **`wds` SQL Server schema**. This deliberately isolates them from older `dbo.FuelPrices` / `dbo.Refineries` tables (SQL Server names are often case-insensitive). A physical table or view is not marked deployed until a real SQL execution and data-integrity audit proves it.

For the first dataset, [MASE monthly prices](fuel-market/mase-monthly-prices/README.md) provides a transactional, repeatable `wds.fuel_prices` importer. The [SQL Server validation workflow](../.github/workflows/mase-sql-validation.yml) tests schema creation, source provenance, full-row comparison, analytical view and idempotency in an isolated database. A transient CI environment demonstrates repeatability; it does not certify a persistent shared server.

## Global Database ER & SQL Table Inventory

The continuously maintained [database ER diagram and table registry](database/ER.md) records **which tables are defined, how datasets share them, their keys and relationships, and whether deployment has been verified**. Its [source catalog](database/source_catalog.csv) maps 43 primary dataset folders, plus 17 companion source identifiers (60 registry entries), to stable `source_id` values and SQL destinations. Update this inventory when a dataset reaches S04 (logical design), S07 (executed SQL schema) or introduces a shared-table change.

## Category 1 closure — 2026-11-26

13/13 datasets S09, including 10,147 additional source cells from historical recovery (14,022 total wholesale/margin cells). [Category inventory](fuel-market/README.md) · [Recovery workspace](fuel-market/gap-recovery/README.md). The recovery workspace is not a 46th dataset. Category 2 is assigned to the other contributor; [Category 3 · Electric Mobility](electric-mobility/README.md) has 10/10 S09 for defined source scopes; systematic gap recovery, final audit and integrated database backup/restore remain open. No permanent database deployment or complete 1970–present coverage is claimed.

UNRAE R16 additive S09: 64,424 positions across domestic and European companion tables; [certificate](electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R16.md). Category 3 recovery and integrated build/restore still open.

## Post-S09 category gate

After all datasets have scoped S09, apply the [mandatory P01–P07 recovery protocol](POST_S09_RECOVERY.md) before the next category: quality and temporal audit, consolidated gap and material complementary acquisition, scoped normalization and ER review, one cumulative real SQL gate per dataset, then certification and category-wide integration/restore. Explicitly document low-value, redundant, inaccessible or disproportionate additions rather than pursuing exhaustive transcription indefinitely.

Motus-E post-S09 P01–P07 closed (selected scope): 1,849 observations, 329 source snapshots. [Certificate](electric-mobility/motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md). Next MIMIT public charging costs; UNRAE/EAFO residual disposition and integrated B01–B06 remain open.

MIMIT charging post-S09 selected scope closed: 4,188 facts, 15 reports, 32 complete 24-month series. [Certificate](electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). Next Eurostat household electricity prices; integrated category build/restore remains open.

Eurostat electricity post-S09 closed (selected scope): 927,768 physical positions, 381,537 numeric, six snapshots. [Certificate](electric-mobility/electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md). Next ACI fleet; category-wide B01–B06 pending.

ACI post-S09 closed: 93,031 typed additions, 49 snapshots, 25 complete monthly series. [Certificate](electric-mobility/aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md). Next Eurostat Charging.

**Category 3 current checkpoint (2026-12-03):** 10/10 S09 and selected P01–P07 dispositions, 67 canonical migrations; [integration readiness](electric-mobility/gap-recovery/CATEGORY_INTEGRATION_READINESS_20261203.md). Final integrated archive/replay/build/backup/restore gates remain open before Category 4.

**Category 5 post-S09 (2026-12-05):** P01 done for 4/4 certified datasets; P02–P05 automated recovery done (Normattiva, Cellar, MIMIT); owner declined the opec.org manual handoff (OPEC gaps stay documented limits). `gdelt-news` closed (D13). [Recovery workspace](events-and-news/gap-recovery/README.md). P06 SQL gates and P07 done: policy-timeline +57 events / 88 rates and eu-sanctions +7 by-reference provisions (migration 076) certified additively; official-press and opec-decisions post-S09 reviewed, no additions; migration 077 fixes the 069 view (PT-018). Category 5 **closed (2026-12-05)**: release gates B01-B06 pass from GitHub alone (fresh clone of `7647e288`, integrated build of 77 migrations, backup on private Release `events-and-news-category-close-20261205`, restore from the downloaded asset with DBCC CHECKDB and a 76-table census equal to the build); accepted limitation: opec-decisions original bytes local only (D19, D24), so B01 replay from originals is blocked by design for that source ([close report](events-and-news/gap-recovery/CATEGORY_CLOSE_20261205.md)).

**Category 4 checkpoint (2026-12-07):** [selected publication and numbered integration](socioeconomic-demand/CAT4_NUMBERED_INTEGRATION_20261207.md), [oil full bounded SQL PASS](socioeconomic-demand/CAT4_OIL_EFFECTIVE_PASS_20261207.md). 83 originals and 36 exports published plus MASE assets. 1/7 S09; 078–081 staged; no global database certification. Data publication mandatory before any category closure; previously recorded rights exceptions remain subject to explicit global audit.


**2026-12-08 latest status:** 42 scoped S09 datasets + 1 deliberately closed (GDELT D13), across 43 dataset folders. [Cat4 7/7 scope certificates](socioeconomic-demand/CAT4_S09_CERTIFICATION_20261208.md); [historical M2 audit baseline](gap-audit/M2_BASELINE_20261208.md). Full integrated category/phase build and restore pending; prior integrated census remains historical.
