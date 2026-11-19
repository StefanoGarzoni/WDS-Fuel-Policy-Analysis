# Economic Conditions & Transport Demand

Controls for consumption, household purchasing power, economic cycle, traffic, freight demand and seasonality, limiting spurious policy attribution.

## Dataset cards
- [fuel-consumption](./fuel-consumption/README.md)
- [economic-controls](./economic-controls/README.md)

## Category workflow
1. Inspect the official source and confirm historical availability, terms and schema.
2. Save an immutable snapshot or documented download query; normalize to the shared data contract.
3. Verify units, primary keys, gaps, date/release chronology, source revisions and comparable measures.
4. Publish validated atomic records with provenance, then derive period-aligned analytical views.

Never create empty `raw/` folders solely for decoration; add them with the first actual snapshot.
