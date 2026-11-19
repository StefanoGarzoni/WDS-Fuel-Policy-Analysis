# EV Adoption & Charging Infrastructure

Measures vehicle flows, existing EV fleet and charging capacity, preserving definition and temporal frequency. Analyze indirect mechanisms through changes in mobility/fuel demand; account for reverse causation.

## Dataset cards
- [ev-registrations](./ev-registrations/README.md)
- [charging-infrastructure](./charging-infrastructure/README.md)
- [electricity-prices](./electricity-prices/README.md)

## Category workflow
1. Inspect the official source and confirm historical availability, terms and schema.
2. Save an immutable snapshot or documented download query; normalize to the shared data contract.
3. Verify units, primary keys, gaps, date/release chronology, source revisions and comparable measures.
4. Publish validated atomic records with provenance, then derive period-aligned analytical views.

Never create empty `raw/` folders solely for decoration; add them with the first actual snapshot.
