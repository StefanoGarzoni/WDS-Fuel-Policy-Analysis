# Fiscal Policies & Incentives

Fiscal rules and energy-transition measures, each tied to the dates and jurisdictions where it applies.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Fiscal Policies & Incentives** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain |
| --- | --- | --- | --- |
| [`fuel-taxes/`](./fuel-taxes/README.md) | [ADM fuel excise schedules and VAT](https://www.adm.gov.it/portale/-/aliquote-nazionali-anni-precedenti) | Historical petrol/diesel tax rate changes and direct pass-through. | Effective-date intervals |
| [`ev-incentives/`](./ev-incentives/README.md) | [MIMIT Ecobonus programs](https://www.mimit.gov.it/it/incentivi/ecobonus-automotive) | Eligibility, budgets, planned grant amounts, scrappage rules and dates. | Grant rounds |
| [`ecobonus-bookings/`](./ecobonus-bookings/README.md) | [Ecobonus active/completed bookings](https://ecobonus.mimit.gov.it/dati-e-numeri) | Usage of incentives, completed reservations and geographic uptake. | Dashboard snapshots |
| [`environmental-regulations/`](./environmental-regulations/README.md) | [Italian/European vehicle restrictions](https://www.normattiva.it/) | National vehicle policy acts, chronology and applicability. | Event-driven |
| [`local-emission-zones/`](./local-emission-zones/README.md) | [City/regional ZTL and LEZ](https://www.regione.lombardia.it/) | Access bans by Euro emission class, exemptions and local enforcement. | City/region events |
| [`ev-tax-benefits/`](./ev-tax-benefits/README.md) | [EV tax, parking and ownership benefits](https://www.aci.it/) | Bollo exemptions, parking advantages and other purchase/ownership benefits. | Annual/event-based |
| [`eu-co2-standards/`](./eu-co2-standards/README.md) | [EU new-car CO2 targets](https://eur-lex.europa.eu/eli/reg/2019/631/oj) | Fleet-average emission targets and amendments affecting manufacturers. | Event-driven |
| [`afir-charging-mandates/`](./afir-charging-mandates/README.md) | [AFIR charging infrastructure obligations](https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng) | EU public charging deployment obligations and national implementation. | Event-driven |
| [`charging-grants/`](./charging-grants/README.md) | [MIMIT charging infrastructure grants](https://www.mimit.gov.it/it/incentivi) | Public/domestic charger subsidies and funding windows where documented. | Grant windows |

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Relationship to other categories

Excise/VAT intervals, grant programs and bookings, EV ownership benefits, emission rules, LEZ and charging mandates.

**Analysis convention:** Represent fiscal changes as validity intervals and legal changes as dated events; distinguish announcement, adoption and effective date and validate primary legislation.

[Collection workflow and SQL-compatible data contract](../README.md).
