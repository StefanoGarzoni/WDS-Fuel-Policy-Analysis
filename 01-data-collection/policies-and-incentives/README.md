# Fiscal Policies & Incentives

Fiscal rules and energy-transition measures, each tied to the dates and jurisdictions where it applies.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Fiscal Policies & Incentives** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`ev-incentives/`](./ev-incentives/README.md) | [MIMIT Ecobonus programs](https://www.mimit.gov.it/it/incentivi/ecobonus-automotive) | Eligibility, budgets, planned grant amounts, scrappage rules and dates. | Grant rounds | S09 · defined subset ([certificate](ev-incentives/CERTIFICATION.md)); additive GR1: 2013-2015 scheme, 4 events, 18 terms, 9 funding lines ([certificate](ev-incentives/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.incentive_programs`, `wds.policy_events`, `wds.incentive_grant_terms` (DDL defined) |
| [`ecobonus-bookings/`](./ecobonus-bookings/README.md) | [Ecobonus active/completed bookings](https://ecobonus.mimit.gov.it/dati-e-numeri) | Usage of incentives, completed reservations and geographic uptake. | Dashboard snapshots | S09 · one snapshot subset ([certificate](ecobonus-bookings/CERTIFICATION.md)); additive gr1: 34 rows from two 2024 MIMIT press releases ([certificate](ecobonus-bookings/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.incentive_utilization` (DDL defined) + `wds.incentive_utilization_reported` (068, renumbered from 069) |
| [`environmental-regulations/`](./environmental-regulations/README.md) | [Italian/European vehicle restrictions](https://www.normattiva.it/) | National vehicle policy acts, chronology and applicability. | Event-driven | S09 · defined subset ([certificate](environmental-regulations/CERTIFICATION.md)); additive GR1: EU amending acts 1974-2008 and authentic D.Lgs. 187/2021, 14 events, 33 obligations ([certificate](environmental-regulations/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.policy_events`, `wds.vehicle_regulation_obligations` (DDL defined) |
| [`local-emission-zones/`](./local-emission-zones/README.md) | [Regione Lombardia permanent air-quality measures](https://www.regione.lombardia.it/ambiente-e-territorio/qualita-dell-aria/misure-permanenti-per-migliorare-la-qualita-dell-aria) | Lombardy regional vehicle limitations by Euro class as written in five acts; exemption texts and zone lists. No municipal ZTL/LEZ or other region. | City/region events | S09 · defined subset, Lombardy regional acts only ([certificate](local-emission-zones/CERTIFICATION.md)); additive GR1: DGR 4843/2025 Annex 1, 19 rules, 6 condition sections ([certificate](local-emission-zones/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.access_restrictions` and two companion tables (DDL defined) |
| [`ev-tax-benefits/`](./ev-tax-benefits/README.md) | [Normattiva, BU Piemonte/Arianna, Consiglio VdA, Codice provinciale Trento, gesetze-im-internet, BOE](./ev-tax-benefits/S02_SOURCE_ASSESSMENT.md) | Bollo exemptions, parking advantages and other purchase/ownership benefits. | Legal text versions | S09 · defined subset v2: IT national 1953→, Piemonte 2004→, Valle d'Aosta 2019→, Trento 2025→, DE current, ES; no FR/Lombardia/Bolzano, no parking ([certificate](ev-tax-benefits/CERTIFICATION.md)); additive GR1: Campania l.r. 36/2020, 2 events, 2 benefit rows ([certificate](ev-tax-benefits/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.policy_benefits` + `wds.policy_events` (DDL 058 + 060; disposable SQL Server only) |
| [`eu-co2-standards/`](./eu-co2-standards/README.md) | [EU new-car CO2 targets](https://eur-lex.europa.eu/eli/reg/2019/631/oj) | Fleet-average emission targets and amendments affecting manufacturers. | Event-driven | S09 · defined subset: 443/2009, 510/2011, 2019/631 + 20 amending acts; 23 events, 27 targets ([certificate](eu-co2-standards/CERTIFICATION.md)); additive GR1: 2023/1623 absolute targets, 1999-2000 recommendations, super-credits, 10 events, 28 targets ([certificate](eu-co2-standards/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.policy_events` + `wds.fleet_co2_targets` (DDL 049, 061; disposable SQL Server only) |
| [`afir-charging-mandates/`](./afir-charging-mandates/README.md) | [AFIR charging infrastructure obligations](https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng) | EU public charging deployment obligations and national implementation. | Event-driven | S09 · defined subset: 17 events, 87 obligations ([certificate](afir-charging-mandates/CERTIFICATION.md)); additive GR1: TEN-T 2024/1679, 1 event, 4 obligations ([certificate](afir-charging-mandates/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.policy_events` + `wds.charging_obligations` (DDL 055; disposable SQL Server only) |
| [`charging-grants/`](./charging-grants/README.md) | [MIMIT Bonus colonnine domestiche](https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche); [MASE PNRR Investimento 4.3](https://www.mase.gov.it/pagina/investimento-4-3-installazione-di-infrastrutture-di-ricarica-elettrica-0); [Invitalia bonus imprese](https://www.invitalia.it/incentivi-e-strumenti/bonus-colonnine-imprese-e-professionisti); [PNIRE (Normattiva)](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2012-06-22;83~art17septies!vig=2013-01-01) | Public/domestic charger subsidies and funding windows where documented. | Grant windows | S09 · defined subset v2: MIMIT domestic 2022-2030, MASE PNRR 4.3, business/professional bonus 2020-2024, MIT PNIRE 2012-2018 ([certificate](charging-grants/CERTIFICATION.md)); additive GR1: DM Ambiente 2000 grant and PNIRE 2018 regional table ([certificate](charging-grants/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.incentive_programs`, `wds.policy_events`, `wds.incentive_grant_terms`, `wds.incentive_funding`, `wds.incentive_application_windows` (DDL defined; 059 new) |

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

## Post-S09 recovery (P01-P07), 2026-12-03

Every dataset in this category has its [P01-P07](../POST_S09_RECOVERY.md) disposition and an additive certificate (GR1). Each certificate is valid only for its listed rows and leaves the earlier S09 unchanged. Each P06 ran in a disposable SQL Server container. No persistent database is deployed, and no independent human review was performed.

| Dataset | Additive certificate | P06 SQL proof |
| --- | --- | --- |
| ev-incentives | [GR1](ev-incentives/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](ev-incentives/gap-recovery/processed/S07_S08_GAP_RECOVERY_SQL_RUN.log) |
| ecobonus-bookings | [GR1](ecobonus-bookings/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) (same `source_id`, new table 068) | [log](ecobonus-bookings/gap-recovery/processed/GR_S07_S08_SQL_RUN.log) |
| environmental-regulations | [GR1](environmental-regulations/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](environmental-regulations/gap-recovery/processed/P06_SQL_RUN.log) |
| local-emission-zones | [GR1](local-emission-zones/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](local-emission-zones/gap-recovery/processed/P06_SQL_RUN.log) |
| ev-tax-benefits | [GR1](ev-tax-benefits/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](ev-tax-benefits/gap-recovery/processed/P06_SQL_RUN.log) |
| eu-co2-standards | [GR1](eu-co2-standards/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](eu-co2-standards/gap-recovery/processed/P06_SQL_RUN.log) |
| afir-charging-mandates | [GR1](afir-charging-mandates/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](afir-charging-mandates/gap-recovery/processed/P06_SQL_RUN.log) |
| charging-grants | [GR1](charging-grants/gap-recovery/CERTIFICATION_GAP_RECOVERY.md) | [log](charging-grants/gap-recovery/processed/P06_SQL_RUN.log) |

**Companion sources:** filter by `source_id`. Several certified v1 S08 scripts contain unfiltered checks that fail by design once the companion rows are loaded (EVI-020, ENV-017, AFIR-010, eu-co2-standards). The source-filtered copies in each `gap-recovery/` apply to the combined database.

### Outstanding limitations, by class

This classification reads the status column of each register as of 2026-12-03. The registers stay authoritative: the evidence and the decisions are in each `DISCREPANCIES.md`.

| Class | Issues | Effect |
| --- | --- | --- |
| Accepted by owner decision (2026-12-03) | AFIR-009 (building and smart-charging scope; Gazzetta Ufficiale reuse basis, which also concerns charging-grants), CG-023 (ARERA ARG/elt 242/10), DISC-EVT-012 (national decree-law of 17 September 2026), EUC-014 (Art. 4 phase-in key), LEZ-003, LEZ-015, LEZ-016 (owner handoffs: BURL start dates, history before 2020-09-27, publication dates), LEZ-013 (reuse terms) | Closed without additions: the owner closed the category as is. No rows are created and the dates stay null |
| Access blocked or source unavailable | AFIR-003 (consolidated texts HTTP 404), AFIR-IT-002 (PNIRE plan texts), DISC-EVT-002 (BGBl HTTP 403), DISC-EVT-005 (Lombardia), LEZ-001 (Comune di Milano), EBB-001 (dashboard export) | No bypass attempted; the affected values are absent |
| Authenticity or version of the text | AFIR-IT-001, ENV-001 (non-authentic Normattiva texts, flagged), ENV-002 (v1 decree rows excluded; shares certified additively from the authentic Gazzetta), AFIR-IT-004 (one update window uncovered, Gazzetta check blocked), LEZ-017 (municipal republication of the annex), EUC-008 (cross-folder evidence) | Rows are flagged; use them with the flag |
| Conflicting or ambiguous sources | EUC-011, EUC-012, EVI-003, EVI-011, EVI-013, EVI-014, EVI-015, LEZ-004, LEZ-009, LEZ-010, CG-014 | Loaded as printed, or with an explicit flag; NULL is never imputed |
| Coverage or completeness not proven | AFIR-IT-003, CG-019 (pre-2012 negative falsified; history only partly recovered), ENV-007, ENV-009, ENV-015, EVI-005, EVI-018, EVI-021, EVI-022, EBB-007, EUC-003, CG-016, LEZ-005, LEZ-007, LEZ-008, LEZ-011 | No completeness claim for any period. Bounded searches are logged; absences are unverified negatives |
| Timing evidence incomplete | AFIR-005, CG-004, CG-005, CG-008, CG-020, DISC-EVT-010, DISC-EVT-011, EUC-001, EUC-013, EVI-017, LEZ-002 | Forecast-time joins must use the proven date fields only |
| By design, no missing value | AFIR-IT-006, AFIR-010, ENV-004, ENV-008, EBB-002, EBB-004, EBB-005, DISC-EVT-001, LEZ-012 | Documented modelling choices |
| Documentation or repository | CG-018, DISC-EVT-008 (byte form of v1 fingerprints), ENV-013, EBB-010 (cross-dataset review with ev-incentives) | No data value affected |

**Integration:** the whole block (68 canonical migrations, 16 loaders twice, 19 validators) passed on a disposable full schema ([proof](integration/processed/POLICY_BLOCK_SQL_RUN.log)). The persistent-build step is staged as [B03D](../database/B03D_INTEGRATED_LOAD_20261203.md), for the owner to run after B03C R2.

**Category close is still open:** the B03D real SQL run, GitHub-first retrieval, full replay, integrated SQL build, backup and independent restore per the [database contract](../database/BUILD_RESTORE.md).

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Grant programs and bookings, EV ownership benefits, emission rules, LEZ and charging mandates.

**Analysis convention:** Represent fiscal changes as validity intervals and legal changes as dated events; distinguish announcement, adoption and effective date and validate primary legislation.

[Collection workflow and SQL-compatible data contract](../README.md).

## Persistent integration — 2026-12-05

8/8 selected datasets integrated in B03D R2, 15 source IDs, 268 snapshots and 2,008 added physical rows including provenance. [Evidence review](../database/b03d_review_20261205.json) · [Guarded execution and validator exceptions](../database/B03D_INTEGRATED_LOAD_20261203.md). Full raw re-extraction, eight legacy validator scope exceptions, B04 and final restore remain open.
