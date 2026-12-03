# Fiscal Policies & Incentives

Fiscal rules and energy-transition measures, each tied to the dates and jurisdictions where it applies.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Fiscal Policies & Incentives** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`ev-incentives/`](./ev-incentives/README.md) | [MIMIT Ecobonus programs](https://www.mimit.gov.it/it/incentivi/ecobonus-automotive) | Eligibility, budgets, planned grant amounts, scrappage rules and dates. | Grant rounds | S09 · defined subset ([certificate](ev-incentives/CERTIFICATION.md)) | `wds.incentive_programs`, `wds.policy_events`, `wds.incentive_grant_terms` (DDL defined) |
| [`ecobonus-bookings/`](./ecobonus-bookings/README.md) | [Ecobonus active/completed bookings](https://ecobonus.mimit.gov.it/dati-e-numeri) | Usage of incentives, completed reservations and geographic uptake. | Dashboard snapshots | S09 · one snapshot subset ([certificate](ecobonus-bookings/CERTIFICATION.md)); additive gr1: 34 rows from two 2024 MIMIT press releases ([certificate](ecobonus-bookings/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.incentive_utilization` (DDL defined) + `wds.incentive_utilization_reported` (069) |
| [`environmental-regulations/`](./environmental-regulations/README.md) | [Italian/European vehicle restrictions](https://www.normattiva.it/) | National vehicle policy acts, chronology and applicability. | Event-driven | S09 · defined subset ([certificate](environmental-regulations/CERTIFICATION.md)) | `wds.policy_events`, `wds.vehicle_regulation_obligations` (DDL defined) |
| [`local-emission-zones/`](./local-emission-zones/README.md) | [Regione Lombardia permanent air-quality measures](https://www.regione.lombardia.it/ambiente-e-territorio/qualita-dell-aria/misure-permanenti-per-migliorare-la-qualita-dell-aria) | Lombardy regional vehicle limitations by Euro class as written in five acts; exemption texts and zone lists. No municipal ZTL/LEZ or other region. | City/region events | S09 · defined subset, Lombardy regional acts only ([certificate](local-emission-zones/CERTIFICATION.md)) | `wds.access_restrictions` and two companion tables (DDL defined) |
| [`ev-tax-benefits/`](./ev-tax-benefits/README.md) | [Normattiva, BU Piemonte/Arianna, Consiglio VdA, Codice provinciale Trento, gesetze-im-internet, BOE](./ev-tax-benefits/S02_SOURCE_ASSESSMENT.md) | Bollo exemptions, parking advantages and other purchase/ownership benefits. | Legal text versions | S09 · defined subset v2: IT national 1953→, Piemonte 2004→, Valle d'Aosta 2019→, Trento 2025→, DE current, ES; no FR/Lombardia/Bolzano, no parking ([certificate](ev-tax-benefits/CERTIFICATION.md)) | `wds.policy_benefits` + `wds.policy_events` (DDL 058 + 060; disposable SQL Server only) |
| [`eu-co2-standards/`](./eu-co2-standards/README.md) | [EU new-car CO2 targets](https://eur-lex.europa.eu/eli/reg/2019/631/oj) | Fleet-average emission targets and amendments affecting manufacturers. | Event-driven | S09 · defined subset: 443/2009, 510/2011, 2019/631 + 20 amending acts; 23 events, 27 targets ([certificate](eu-co2-standards/CERTIFICATION.md)) | `wds.policy_events` + `wds.fleet_co2_targets` (DDL 049, 061; disposable SQL Server only) |
| [`afir-charging-mandates/`](./afir-charging-mandates/README.md) | [AFIR charging infrastructure obligations](https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng) | EU public charging deployment obligations and national implementation. | Event-driven | S09 · defined subset: 17 events, 87 obligations ([certificate](afir-charging-mandates/CERTIFICATION.md)); additive GR1: TEN-T 2024/1679, 1 event, 4 obligations ([certificate](afir-charging-mandates/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.policy_events` + `wds.charging_obligations` (DDL 055; disposable SQL Server only) |
| [`charging-grants/`](./charging-grants/README.md) | [MIMIT Bonus colonnine domestiche](https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche); [MASE PNRR Investimento 4.3](https://www.mase.gov.it/pagina/investimento-4-3-installazione-di-infrastrutture-di-ricarica-elettrica-0); [Invitalia bonus imprese](https://www.invitalia.it/incentivi-e-strumenti/bonus-colonnine-imprese-e-professionisti); [PNIRE (Normattiva)](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2012-06-22;83~art17septies!vig=2013-01-01) | Public/domestic charger subsidies and funding windows where documented. | Grant windows | S09 · defined subset v2: MIMIT domestic 2022-2030, MASE PNRR 4.3, business/professional bonus 2020-2024, MIT PNIRE 2012-2018 ([certificate](charging-grants/CERTIFICATION.md)); additive GR1: DM Ambiente 2000 grant and PNIRE 2018 regional table ([certificate](charging-grants/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | `wds.incentive_programs`, `wds.policy_events`, `wds.incentive_grant_terms`, `wds.incentive_funding`, `wds.incentive_application_windows` (DDL defined; 059 new) |

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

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
