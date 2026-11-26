# Discrepancy Register — ev-registrations

**Audit status: source metadata reviewed; raw acquisition pending.** No raw-data anomaly counts are asserted.

| ID | Source issue | Decision / next verification |
| --- | --- | --- |
| EV-001 | Dataset page lists 56 countries; October methodology lists 57, with quarterly exceptions | Census actual areas, dates and frequency; preserve both metadata vintages and reconcile scope. |
| EV-002 | National sources differ: first registrations, sales, wholesales, imports and vehicle scope | Preserve national source notes and temporal definition changes; do not treat all country counts as identical measures. |
| EV-003 | BEV+PHEV and all-drivetrain aggregates coexist with components | Preserve source aggregate marker; test identities without double-counting. |
| EV-004 | Provider fills absent drivetrains with zero and some hybrid categories combine technologies | Retain exact reported values, distinguish provider conventions from measured zeros; no invented split. |
| EV-005 | World is modelled; EU may carry forward small missing markets | Retain provider aggregates and estimate status; do not substitute a simple country sum. |
| EV-006 | Fleet/energy/oil impacts are modelled latest-period estimates; month varies by area | Separate from registration flows; keep units and reference period. |
| EV-007 | Revisions and different country publication lags | Freeze snapshot hashes; no observation-date proxy for actual publication date. |

Evidence: [dataset page](https://ember-energy.org/data/monthly-ev-sales-data/) · [provider methodology](https://storage.googleapis.com/emb-prod-bkt-publicdata/public-downloads/transport/outputs/ember_ev_sales_methodology.pdf). Apply [Phase 01 rules](../../README.md); original values remain immutable.
