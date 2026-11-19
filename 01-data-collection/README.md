# Phase 01 — Data Collection & Integration

This branch organizes datasets by **research domain** and then by **source**. A category README maps all its dataset folders; each dataset README documents official links, fields, local artifacts, transformations and its discrepancy ledger.

## Categories and what is beneath each one

| Category | Source folders | Data you find beneath it | Research role |
| --- | ---: | --- | --- |
| [Fuel Market & Petroleum Prices](fuel-market/README.md) | 13 | MASE/MIMIT pump prices, Brent, EUR/USD, EU prices, refined fuels, margins, refineries, stocks and OPEC | Direct determinants of retail price |
| [Fiscal Policies & Incentives](policies-and-incentives/README.md) | 9 | Tax rates, Ecobonus, public grants, regulations, low-emission zones and EU standards | Fiscal transmission and policy exposure |
| [Electric Mobility](electric-mobility/README.md) | 10 | EV registrations and fleet, charging points and tariffs, vehicle affordability | Adoption and indirect fuel-demand channel |
| [Socioeconomic Drivers & Fuel Demand](socioeconomic-demand/README.md) | 7 | Fuel deliveries, income, inflation, traffic, imports and tourism | Demand mechanisms and confounding controls |
| [Events, News & Geopolitics](events-and-news/README.md) | 6 | Verified legal events, press, GDELT coverage, OPEC announcements and sanctions | External shocks and information timing |
| **Total** | **45** | Each dataset has its own description and error register | |

[Data collection reference notebook](resources/README.md) · [Python requirements](requirements.txt) · [Repository conventions](../CONTRIBUTING.md)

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

## Shared data contract

- **Identity:** `source_id`, period, country/region and the source-specific product, policy or entity key.
- **Time:** preserve daily, weekly, monthly, annual and event-driven records at their native frequency; record observation, publication and retrieval times separately.
- **Units:** store original units; convert and name derived fields explicitly (e.g. `retail_price_eur_l`, `brent_usd_barrel`).
- **Atomicity:** one fact per key and observation period; separate `fuel_prices`, `oil_market`, `fx_rates`, `policy_events`, `ev_registrations`, `ev_fleet`, `charging_infrastructure`, `fuel_demand`, `macro_controls` and `news_events` tables.
- **Quality:** enforce unique keys, valid values, documented missing periods, source-backed correction manifests and repeatable tests.
- **Integration:** joins use shared geography and valid time; mixed-frequency indicators remain distinguishable and forecasting features respect their actual public release date.

**Price mechanism:** crude + refined product markets + currency + fiscal components + distribution conditions → pump prices. **Mobility mechanism:** regulation and incentives → EV adoption/charging → fuel demand → potential long-run price response.
