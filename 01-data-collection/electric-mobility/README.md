# Electric Mobility

Vehicle adoption and charging infrastructure, including the relative cost of driving electrically.

**Status (2026-12-03): 10/10 S09 and 10/10 post-S09 P01–P07 dispositions for selected scopes. Final integrated audit and backup/restore remain pending.**

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Electric Mobility** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`ev-registrations/`](./ev-registrations/README.md) | [Ember monthly EV sales](https://ember-energy.org/data/monthly-ev-sales-data/) | 93,503 sales/registration rows and 122 modelled fleet-impact estimates across two vintages; 59 countries/economies + EU and World. | Monthly/quarterly, 2005–2026; varies by area | **S09 · Analysis Ready** ([certificate](ev-registrations/gap-recovery/CERTIFICATION_POST_S09.md)) | `wds.ev_registrations` + `wds.ev_fleet_impact` (real SQL Server 2022 verified) |
| [`italy-registrations/`](./italy-registrations/README.md) | [UNRAE Italian registration reports](https://www.unrae.it/dati-statistici/immatricolazioni) | 65,720 selected source cells (65,465 domestic + 255 European comparison R8); 241 contributing PDFs; 168 indexed months, legacy comparisons from 2009, annual totals from 1928. | Monthly / annual, vintage-specific | **S09 · Analysis Ready (national tables + selected supplementary scopes)** ([certificate](italy-registrations/gap-recovery/CERTIFICATION_POST_S09.md), [R3](italy-registrations/gap-recovery/CERTIFICATION_R3.md), [R4](italy-registrations/gap-recovery/CERTIFICATION_R4.md), [R5](italy-registrations/gap-recovery/CERTIFICATION_R5.md), [R6](italy-registrations/gap-recovery/CERTIFICATION_R6.md), [R7](italy-registrations/gap-recovery/CERTIFICATION_R7.md), [R8](italy-registrations/gap-recovery/CERTIFICATION_R8.md), [R9](italy-registrations/gap-recovery/CERTIFICATION_R9.md), [R10](italy-registrations/gap-recovery/CERTIFICATION_R10.md), [R11](italy-registrations/gap-recovery/CERTIFICATION_R11.md), [R12](italy-registrations/gap-recovery/CERTIFICATION_R12.md), [R13](italy-registrations/gap-recovery/CERTIFICATION_R13.md), [R14](italy-registrations/gap-recovery/CERTIFICATION_R14.md), [R15](italy-registrations/gap-recovery/CERTIFICATION_R15.md), [R16](italy-registrations/gap-recovery/CERTIFICATION_R16.md), [gaps](italy-registrations/gap-recovery/README.md)) | `wds.unrae_registration_observations` + `wds.unrae_european_market_observations` + `wds.unrae_report_snapshots` + 067 native tokens; real SQL verified |
| [`aci-fleet/`](./aci-fleet/README.md) | [ACI Italian vehicle fleet](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | 24 annual owner-based stock archives (2002–2025), user-based 2025; 30,485 typed stock positions, 93,031 typed turnover additions, 15,576,021 stock source-native matrix positions; historical stock from 1921. | Annual / national to municipal | **S09 · Analysis Ready (defined stock scope)** ([certificate](aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md), [gaps](aci-fleet/gap-recovery/README.md)) | `wds.vehicle_fleet` + ACI source-native tables (real SQL verified) |
| [`charging-infrastructure/`](./charging-infrastructure/README.md) | [EAFO charging point inventory](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure) | 34 areas; 487 document occurrences, 17,737 positions (12,339 infrastructure / 5,398 companion); documented HDV/map gaps. | Annual 2012–2019; quarterly 2020–2026 (latest partial); other grains | **S09 · Analysis Ready (CSV + selected R3 and residual native scopes)** ([certificate](charging-infrastructure/gap-recovery/CERTIFICATION_POST_S09.md), [extension](charging-infrastructure/gap-recovery/CERTIFICATION_R3_EXTENSION.md), [residual](charging-infrastructure/gap-recovery/CERTIFICATION_RESIDUAL.md), [gaps](charging-infrastructure/gap-recovery/RECOVERY_DISPOSITION_20261130.md)) | `wds.charging_infrastructure` + source documents / companion facts (real SQL verified) |
| [`motus-e-charging/`](./motus-e-charging/README.md) | [Motus-E territorial charging reports](https://www.motus-e.org/studi_e_ricerche/le-infrastrutture-di-ricarica-a-uso-pubblico-in-italiasettima-edizione/) | 359 baseline references + 3 new originals; 1,849 selected positions + 1,207 raw workbook cells; public 2023 summary only. | Irregular from 2019-09; quarterly labels 2020-09–2026-09; selected regional and city tables | **S09 · Analysis Ready (selected quantitative scope)** ([certificate](motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md), [gaps](motus-e-charging/gap-recovery/README.md)) | `wds.charging_infrastructure` + `wds.motus_workbook_cells` (real SQL verified) |
| [`eurostat-charging/`](./eurostat-charging/README.md) | [Eurostat national charging](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev) + [power classes](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchevpow) | 601,078 native positions (4,270 national + 596,808 regional); national and regional grains separate. | Annual, source-specific | **S09 · Analysis Ready (national + regional scope)** ([certificate](eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md)) | `wds.eurostat_charging_observations` + 064 regional facts (real SQL verified) |
| [`electricity-prices/`](./electricity-prices/README.md) | [Eurostat `nrg_pc_204`](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) | 927,768 source cells (381,537 numeric), including domestic/non-domestic semester, annual price components and separate historical annexes. | Half-yearly / annual; 1985–2026-S1 (source-dependent) | **S09 · Analysis Ready (defined scope)** ([certificate](electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md)) | `wds.electricity_prices` + three complementary facts (real SQL verified) |
| [`public-charging-costs/`](./public-charging-costs/README.md) | [MIMIT public charging price reports](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture) | 15 indexed reports (10 live, 5 archived); 4,188 selected observations, exact and approximate readings separate. | Monthly, 2024-11–2026-10; report vintages 2025-08–2026-10 | **S09 · Analysis Ready (selected extraction scope)** ([certificate](public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md)) | `wds.mimit_charging_reports` + `wds.mimit_charging_observations` (real SQL verified) |
| [`global-ev-trends/`](./global-ev-trends/README.md) | [IEA Global EV Data Explorer](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer) | 95,336 native positions; EV sales/stock, charging, energy and oil displacement, annual/legacy/chart/periodic/model-assumption vintages. | Annual, legacy 2005–2019; 2026 edition 2010–2025 + scenarios 2035 | **S09 · Analysis Ready (defined trend scope)** ([certificate](global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md)) | `wds.iea_ev_observations` + 065 supplementary tables (real SQL verified) |
| [`vehicle-affordability/`](./vehicle-affordability/README.md) | [IEA EV vehicle prices and affordability](https://www.iea.org/reports/global-ev-outlook-2026) | 51,125 physical positions (48,589 annual, 1,551 baseline charts, 985 supplementary); 624 shared 065 references, not copies. | Annual/selected markets; companion chart grains vary | **S09 · Analysis Ready (defined annual/native chart scope)** ([certificate](vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md)) | `wds.iea_ev_observations` (reused) + `wds.iea_chart_documents` / `wds.iea_chart_observations` + 066 supplementary tables (real SQL verified) |

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

EV registrations, fleet stocks, charging points and capacity, electricity tariffs and vehicle costs.

**Analysis convention:** Keep registration flows distinct from stock, points distinct from stations/connectors, and household electricity distinct from public charging tariffs.

[Collection workflow and SQL-compatible data contract](../README.md).

## Residual acquisition and extraction recovery (in progress)

All ten datasets now have S09 for defined source scopes. Begin systematic gap recovery before category closure. S09 remains scoped to each certified version, not a completeness claim.

| Priority | Scope |
| --- | --- |
| High | EAFO: 25 declared CSV URLs with repeated 404; check official chart endpoints. UNRAE: 21 unresolved legacy hints, nine missing months, 12 unused PDFs and additional unselected tables. Motus-E: post-S09 selected scope closed; territorial and public-source limitations documented. MIMIT charging: post-S09 selected recovery closed; repeated vintages and access limits documented. |
| Medium | Eurostat household prices: historic annex equivalence; ACI: six missing PRA years and excluded stock material; Eurostat charging: missing national observations and separate regional statistics. |
| Additional | IEA Trends: older editions beyond 2016/2020, separate 2026 monthly products and source-native report chart data where pertinent. IEA Affordability: 2020 gap, Italy/France after 2022, Spain absent, PDF-only statistics (136 candidate pages), mixed chart units/axes and unknown geography. Ember: verify remaining provider-specific gaps. |

[Recovery overview](gap-recovery/README.md) · [Central discrepancy register](gap-recovery/DISCREPANCIES.md) · [Evidence protocol](gap-recovery/RECOVERY_PROTOCOL.md). Retain separate immutable editions, distinguish unavailable vs unextracted vs failed acquisition, and recertify only additional verified scopes. See each certificate and discrepancy register.

[Governance and reproducibility audit checkpoint](GOVERNANCE_AUDIT.md) — intermediate documentation, durable archive locations, schema reuse, replay code and ER consistency must be checked before category closure.

## Preservation checkpoint

[GitHub-first storage contract](ARCHIVE.md) · [Pinned inventory](archive_inventory.json). **Archive retrieval PASS (2026-11-30):** fresh clone and Release downloads verified 145 historical Git files, 58/58 additional entries and seven ACI historical delivery packages. [Evidence](archive_retrieval_evidence.json) · [Review](archive_retrieval_review.json). Affordability S09 now adds five exact exports, code and handoff with [new artifact manifest](vehicle-affordability/processed/s06_artifact_manifest.json). Full category replay, gap recovery, final documentation audit and integrated database build/restore remain mandatory.

**UNRAE R8 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R8.md); 255 comparative cells in canonical 047, 60,566 combined / 211 snapshots. 035/036 unchanged; real SQL PASS. Residual quantitative panels and historical gaps remain open.

**UNRAE R9 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R9.md), 484 additional press positions and four newly contributing archived PDFs; 61,050 combined / 215 snapshots. 43 cross-vintage differences preserved; 035/036/047 unchanged. Eight unused PDFs remain.

**UNRAE R10 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R10.md), 278 printed chart-label positions and seven newly contributing archived Book identities, 61,328 cells / 222 snapshots. Manual transcription and identical variants flagged; repeatable source-image identity and SQL verification, not independent pixel interpretation. One unused finance PDF remains.

**UNRAE R11 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R11.md). 26 selected credit/market press positions, 61,354 combined / 223 snapshots. All 223 previously archived identities contribute; not exhaustive content coverage. Full linked report acquisition rejected by optional identity gate; excluded from R11.

**UNRAE R12 additive S09:** [R12 certificate](italy-registrations/gap-recovery/CERTIFICATION_R12.md); 334 printed positions across all 18 selected quantitative textless panels, 61,688 / 223. Two reused snapshots, no new DDL. Identical variants and manual transcription flagged. Full report downloaded by owner into separate quarantine; independent byte review pending.

**UNRAE R13 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R13.md). 289 credit chart positions, 61,977 / 224; private source Release and real SQL verified. September 2026 report verified in quarantine; four older editions require corrected URL retrieval.

**UNRAE R14 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R14.md). 668 positions, 62,645 / 229; all six Credit & Mobility originals archived and contributing, real SQL verified. Further chart extraction and historical gaps remain open.

**UNRAE R15 additive S09:** [certificate](italy-registrations/gap-recovery/CERTIFICATION_R15.md). 985 positions, 63,630 / 229; all February chart pages represented by selected values. Real SQL verified. Other edition contents and historical gaps remain open.

**UNRAE R16 additive S09:** [credit demographics and monthly series](italy-registrations/gap-recovery/R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md), 794 positions, 44 pages, no new snapshots; 64,424 / 229. One preserved source discrepancy; real SQL and original replay PASS. [Certificate](italy-registrations/gap-recovery/CERTIFICATION_R16.md). 72 residual pages at R16 freeze; R17A separate candidate.

**Motus-E post-S09 recovery:** [audit and consolidated acquisition plan](motus-e-charging/gap-recovery/POST_S09_REVIEW_20261201.md). National quarter coverage 25/25; targeted territorial, power and activation gaps. Initial checkpoint; subsequent additive certificate below.

**Motus-E post-S09 P05:** [candidate](motus-e-charging/gap-recovery/POST_S09_CANDIDATE_20261201.md), 192 additions and three new originals; frozen candidate now certified below.

**Motus-E post-S09 closed:** [additive certificate](motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md). 192 added positions; 1,849 / 329, real SQL and independent replay PASS. No DDL. Move to MIMIT charging; source limitations retained.

**MIMIT charging post-S09:** [P01–P05 review](public-charging-costs/gap-recovery/POST_S09_REVIEW_20261201.md). Full target-month coverage; bounded source refresh and conditional final SQL pending. No new data/schema changes.

**MIMIT P05 October candidate:** [review](public-charging-costs/gap-recovery/OCTOBER_CANDIDATE_20261201.md). 45 additional positions, 15th report, 24 months across 32 main series; final SQL pending. No new DDL.

**MIMIT P07 closed (selected scope):** [additive certificate](public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md), 4,188 facts / 15 reports, 32 x 24 months. Real SQL and replay PASS; no new DDL. Next Eurostat electricity prices.

**Eurostat electricity P01–P04:** [post-S09 review](electricity-prices/gap-recovery/POST_S09_REVIEW_20261202.md); complete 900/900 target EUR cells from 2019, earlier Italian gaps only. One consolidated official refresh, historical comparison and material complementary acquisition pending.

**Electricity P05 candidate:** [three complementary sources](electricity-prices/gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md), 554,883 cells / 240,378 numeric; exact double replay. Historical annex disposition and one cumulative SQL pending; baseline S09 unchanged.

**Electricity final P05 candidate:** [review](electricity-prices/gap-recovery/FINAL_CANDIDATE_20261202.md). 688,683 new cells; 927,768 cumulative physical source positions across six snapshots; distinct historical and modern grains. Cumulative SQL and publication pending.

**Electricity P07 closed:** [additive certificate](electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md), 927,768 source cells, six snapshots; 056/057 verified. Next ACI fleet. Historical overlap and source limits retained.

**ACI P01–P04:** [bounded review](aci-fleet/gap-recovery/POST_S09_REVIEW_20261202.md). Existing stock coverage 30,485 typed positions; six earlier gaps retained, targeted annual/monthly turnover sources for policy analysis. One owner acquisition and stock audit pending.

**ACI P05 candidate:** [turnover](aci-fleet/gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md), 87,110 provisional typed counts / 278,493 native positions, 409 selected sheets. SQL and exact final reader census pending; stock S09 unchanged.

**ACI P07 closed:** [certificate](aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md). 93,031 typed additions, 294,195 native cells, complete Auto-Trend series; stock unchanged. Next Eurostat Charging.

**Eurostat Charging P01–P04:** [review](eurostat-charging/gap-recovery/POST_S09_REVIEW_20261202.md). National baseline unchanged; targeted national refresh and regional charging/vehicle-stock acquisition in one batch.

**Eurostat Charging P05:** [regional candidate](eurostat-charging/gap-recovery/REGIONAL_CANDIDATE_20261202.md), 596,808 new native positions, 322,790 numeric; national baseline unchanged. Real SQL and publication pending.

**Eurostat Charging P07 closed:** [certificate](eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md), 596,808 additional cells, 601,078 combined; national unchanged. Next IEA Global EV Trends.

**IEA Trends P01–P04:** [review](global-ev-trends/gap-recovery/POST_S09_REVIEW_20261202.md). Legacy editions and H1 2026 update selected; baseline audit and owner acquisition pending.

IEA Trends first batch verified: [review](global-ev-trends/gap-recovery/FIRST_BATCH_REVIEW_20261202.md); 2025 workbook, 36 legacy tables and 52 charts profiled, no new SQL yet.

IEA Trends cumulative P05: [review](global-ev-trends/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). 35,051 new native positions, 176 snapshots, all selected acquisition links recovered; real SQL and P07 pending.

**IEA Global EV Trends P07 closed:** [certificate](global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md). 35,051 new positions, 95,336 trend total; 065 certified. Next Vehicle Affordability.

**Vehicle Affordability P01–P04:** [review](vehicle-affordability/gap-recovery/POST_S09_REVIEW_20261202.md). Consolidated recovery staged; shared Trends originals reused.

**Vehicle Affordability P05 candidate:** [review](vehicle-affordability/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md), 985 new native positions and 624 shared chart references, proposed 066. Real SQL pending.

**IEA Vehicle Affordability P07 closed:** [certificate](vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md), 985 new positions and 624 shared references; 066 certified. Next Ember.

**Final three combined recovery:** [review](gap-recovery/FINAL_THREE_REVIEW_20261202.md). Ember, EAFO and UNRAE staged together; seven of ten post-S09 reviews closed, remaining three not yet certified.

**Final three P05 candidate:** [review](gap-recovery/FINAL_THREE_CANDIDATE_20261202.md). Ember 93,625, EAFO 17,737, UNRAE 65,720 expected physical rows; one cumulative SQL and P07 pending.

**Final three P07 closed:** [joint certificate](gap-recovery/CERTIFICATION_FINAL_THREE.md). 10/10 post-S09 dispositions complete; 67 canonical migrations; category-wide audit and integrated database still pending. Earlier checkpoints are historical.

## Persistent integration — 2026-12-05

9/10 primary mobility datasets integrated through B03E1 ([proof](../database/b03e1_review_20261205.json)); both IEA scopes and their supplementary replays passed. [B03E2](../database/B03E2_INTEGRATED_LOAD_20261205.md) stages ACI stock/turnover, the final mobility dataset. Selected S09 scope remains distinct from integrated proof.
