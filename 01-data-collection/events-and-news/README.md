# Policy Events, News & External Shocks

Verified political, fiscal and geopolitical events; dates and media context without treating headlines as causal truths.

## Dataset catalog

Status is the **repository acquisition state**, not a blanket claim that a full historical CSV has been downloaded. Sources marked *Source found* have a published provider page, but still require a coverage and licensing audit.

| Dataset / local documentation | Official source (direct link) | Status | Native frequency | What we need it for |
| --- | --- | --- | --- | --- |
| [Normattiva/Gazzetta policy event ledger](./policy-timeline/README.md) | [Official dataset / provider](https://www.normattiva.it/) | To curate | Event-based | Verified primary legal event dates, scopes and amendments. |
| [Geopolitical event registry](./geopolitical-news/README.md) | [Official dataset / provider](https://www.consilium.europa.eu/en/policies/sanctions-against-russia/timeline-sanctions-against-russia/) | To curate | Event-based | Sanctions, supply disruptions and international events around price shocks. |
| [GDELT 2.0 global news events](./gdelt-news/README.md) | [Official dataset / provider](https://www.gdeltproject.org/data.html) | Source found | 15-minute updates / event feed | News metadata, event terms, coverage/tone and country. |
| [Italian government and EU press releases](./official-press/README.md) | [Official dataset / provider](https://www.mimit.gov.it/it/notizie-stampa) | Source found | Publication date | Announcements, official statements, press conferences, legislative explanations. |
| [OPEC production decisions and communications](./opec-decisions/README.md) | [Official dataset / provider](https://www.opec.org/) | Reports found | Announcements / monthly | Oil supply decisions and expectations affecting Brent, refinery feedstock. |
| [EU energy-sanctions and policy communications](./eu-sanctions/README.md) | [Official dataset / provider](https://www.consilium.europa.eu/en/policies/sanctions-against-russia/) | Source found | Event-based | EU-wide restrictions on Russian energy trade, dates and scope. |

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
