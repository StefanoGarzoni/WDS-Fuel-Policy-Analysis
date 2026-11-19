# Fiscal Policies, Environmental Rules & EV Incentives

Dates, quantities and geographical coverage of measures that affect fuel taxation directly and EV purchases or fuel demand indirectly.

## Dataset catalog

Status is the **repository acquisition state**, not a blanket claim that a full historical CSV has been downloaded. Sources marked *Source found* have a published provider page, but still require a coverage and licensing audit.

| Dataset / local documentation | Official source (direct link) | Status | Native frequency | What we need it for |
| --- | --- | --- | --- | --- |
| [ADM fuel excise schedules and VAT](./fuel-taxes/README.md) | [Official dataset / provider](https://www.adm.gov.it/portale/-/aliquote-nazionali-anni-precedenti) | Tracked PDF | Effective-date intervals | Historical petrol/diesel tax rate changes and direct pass-through. |
| [MIMIT Ecobonus programs](./ev-incentives/README.md) | [Official dataset / provider](https://www.mimit.gov.it/it/incentivi/ecobonus-automotive) | Source found | Grant rounds | Eligibility, budgets, planned grant amounts, scrappage rules and dates. |
| [Ecobonus active/completed bookings](./ecobonus-bookings/README.md) | [Official dataset / provider](https://ecobonus.mimit.gov.it/dati-e-numeri) | Source found | Dashboard snapshots | Usage of incentives, completed reservations and geographic uptake. |
| [Italian/European vehicle restrictions](./environmental-regulations/README.md) | [Official dataset / provider](https://www.normattiva.it/) | Documents only | Event-driven | National vehicle policy acts, chronology and applicability. |
| [City/regional ZTL and LEZ](./local-emission-zones/README.md) | [Official dataset / provider](https://www.regione.lombardia.it/) | Manual timeline needed | City/region events | Access bans by Euro emission class, exemptions and local enforcement. |
| [EV tax, parking and ownership benefits](./ev-tax-benefits/README.md) | [Official dataset / provider](https://www.aci.it/) | Manual timeline needed | Annual/event-based | Bollo exemptions, parking advantages and other purchase/ownership benefits. |
| [EU new-car CO2 targets](./eu-co2-standards/README.md) | [Official dataset / provider](https://eur-lex.europa.eu/eli/reg/2019/631/oj) | Legal text | Event-driven | Fleet-average emission targets and amendments affecting manufacturers. |
| [AFIR charging infrastructure obligations](./afir-charging-mandates/README.md) | [Official dataset / provider](https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng) | Legal text | Event-driven | EU public charging deployment obligations and national implementation. |
| [MIMIT charging infrastructure grants](./charging-grants/README.md) | [Official dataset / provider](https://www.mimit.gov.it/it/incentivi) | Official portal | Grant windows | Public/domestic charger subsidies and funding windows where documented. |

## Collection and validation workflow

1. Inspect the **original provider page** and confirm period, fields, rights and native granularity.
2. Preserve an unmodified dated snapshot and record publisher, source URL, checksum, release and retrieval dates.
3. Normalize to shared atomic keys; use explicit units and stable country/product/fuel codes.
4. Validate duplicates, missing periods, abnormal values, historical revisions and cross-source consistency.
5. Publish source-specific facts and reproducible period-aligned views; **do not fabricate missing monthly observations**.

## Source-specific requirements

- **Fuel market:** convert EUR/1,000 L only after checking source; retain petrol/diesel and self/served differences.
- **Policies:** distinguish announcement, legal approval and effective date; coordinate excise overlap with the fuel market stream.
- **Mobility:** differentiate new registrations, vehicle stock, charging stations, charging points and connectors.
- **Demand:** retain source frequency and publication lag; beware endogenous indicators.
- **News:** distinguish primary documents from journalism and auto-tagged events; respect text licensing.

Each dataset folder contains a source card with expected fields, use case, acquisition notes and QA checks. Create a `raw/` subdirectory when a source file is actually acquired; do not commit empty directories.
