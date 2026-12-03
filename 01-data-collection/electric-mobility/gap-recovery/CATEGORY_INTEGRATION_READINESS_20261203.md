# Category 3 — integration readiness (2026-12-03)

**Dataset recovery complete for selected scopes; category closure NOT yet complete.** Seven earlier certificates located at reviewed candidate `e19f3beb1e7a49a63915921519f2f234f8b07ba1`, three final certificates linked below. Canonical migration directory contains 67 numbered SQL files, contiguous 001–067. This is a first inventory check, not an integrated rebuild or new full replay.

| Dataset | Post-S09 certificate | State |
| --- | --- | --- |
| motus-e-charging | [Certificate](../motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| public-charging-costs | [Certificate](../public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| electricity-prices | [Certificate](../electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| aci-fleet | [Certificate](../aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| eurostat-charging | [Certificate](../eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| global-ev-trends | [Certificate](../global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| vehicle-affordability | [Certificate](../vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| ev-registrations | [Certificate](../ev-registrations/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| charging-infrastructure | [Certificate](../charging-infrastructure/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |
| italy-registrations | [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_POST_S09.md) | P07 closed, selected scope |

## Next gate: B01 and integrated loader inventory

Use the existing [B01–B06 contract](../../database/BUILD_RESTORE.md); do not introduce a parallel hierarchy. B01: identify every source-specific original/derived manifest, exact archived asset ID/size/digest, canonical replay script, dependency, expected row grain and SQL destination for 13 Category 1 and ten Category 3 sources; include only verified Category 2 scopes and distinguish incomplete sources. Validate actual retrieval, not merely metadata. Resolve count inconsistencies across root/phase/catalog, source ID companions, same-byte references and dataset README historical checkpoint labels. B02: exercise existing initialize_schema.py on all 67 migrations in isolated SQL Server 2022, inspect seed/constraint semantics. B03: source/snapshot-scoped adapters; no per-dataset disposable container creation in the integrated importer. B04: exact readback, repeat zero, trusted keys and cross-source joins without mixing vintages, scope or units. B05/B06: native backup, verified private assets, fresh independent actual restore and regression. Avoid separate owner calls for each loader where one comprehensive gate is feasible.

No new owner action requested by this checkpoint. Full archive retrieval, normalization replay and integrated SQL/backup/restore remain unverified. Category 4 is not started.

## Registry count reconciliation

53 unique catalog source identifiers: 13 fuel, nine policy (eight primary + one Ecobonus companion), 18 mobility (ten primary + eight companions), seven socioeconomic and six events. The nine companions are one ACI/ISTAT comparison, five Eurostat electricity source cubes, two ACI turnover sources and one EV-incentives gap recovery source. Thus 44 primary datasets, not 45; no new dataset folder implied. Source IDs preserved. Parent counts corrected; full source-to-artifact mapping and actual fresh retrieval still required for B01.
