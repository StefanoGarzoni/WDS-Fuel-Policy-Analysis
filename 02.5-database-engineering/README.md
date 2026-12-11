# Phase 2.5 — Database Engineering & Optimization

**Status 2026-12-10: Analytical OPT06B R3 SQL candidate populated; evidence reviewed; OPT07A read-only census candidate implemented, runtime pending. Final acceptance and delivery remain open; Full not certified.** Phase 1 source handoff is complete in certified scope; Phase 2 literature review is complete. This phase delivers two independently reproducible SQL Server database profiles from the same frozen inputs. It does not collect new sources or produce Phase 3 scientific findings.

## Motivation

The 47 MIMIT quarter pairs contain 385,935,154 certified price facts and 94,609,790 station-day registry facts. The 2019 Q1 pilot demonstrated PAGE compression, but the cumulative SQL load is costly (normalization, index maintenance, exact readbacks and logging). Most cross-source research needs territorial/temporal aggregates rather than individual station histories. Preserve the information in immutable archives while reducing the default database's physical footprint.

## Two modes

| Profile | Purpose | MIMIT storage | Other certified data |
| --- | --- | --- | --- |
| [Analytical](analytical/README.md) (default) | Phase 3–6 aggregate research and ordinary use | Province-day without brand, province-week with brand, province-month without brand; QA and lineage; current daily feed retained | Same certified scope; lossless packed HICP, full ACI |
| [Full](full/README.md) | Station-level studies, granular replication and unrestricted historical queries | All certified historical price and registry facts plus the Analytical outputs | Same certified scope; original 080 HICP, full ACI |

The Full profile is a semantic superset of Analytical. Both are independently usable and have separate database identities, manifests, build/restore evidence and backups. No silent empty-table interpretation in Analytical: a profile capability manifest and documentation identify unavailable historical-grain queries; compatibility views must reject or clearly expose unavailable scope, not suggest historical completeness.

## Shared documents

- [Architecture and decisions](ARCHITECTURE.md)
- [Resource planning and benchmarks](RESOURCE_PLAN.md)
- [Implementation roadmap and acceptance gates](ROADMAP.md)
- [Installation and usage contract](SETUP_DATABASE.md)
- [Analytical methodology](analytical/AGGREGATION_METHODOLOGY.md)
- [Analytical ER](analytical/ER.md) / [Full ER](full/ER.md)
- [Literature replication matrix](../02-literature-review/SYNTHESIS.md#handoff-to-phase-03)

## Planned entry point

From repository root after following manual prerequisites:

```bash
python setup_database.py
python setup_database.py --mode analytical --rebuild
python setup_database.py --mode full
python setup_database.py --mode full --rebuild
python setup_database.py --mode analytical --verify
python setup_database.py --mode full --verify
```

These are the interface contract, **not executable commands yet**. Default mode is Analytical; default operation is verified backup download and restore. Rebuild uses certified source inputs (D19 structured route for OPEC rights exception), verify is read-only. No automatic system dependency installation. A single entry point delegates to separate profile-specific Python modules.

## Storage and provenance

All 42 active datasets remain accounted for; 43 catalog entries include GDELT excluded under D13. Preserve original bytes, hashes, scopes, source vintages, QA and code in Phase 1 and private Releases, with documented rights exceptions. Analytical aggregation is a change in persisted grain, not source deletion or blanket claim that all raw records remain queryable. Full and Analytical builds must be independently certified and restored before delivery. No live database has been modified by this design commit.

See [first executable pilot contract](analytical/PILOT_2019Q1.md). No persistent SQL changes have been applied.

**2026-12-09 revised execution decision:** fixed PC only; [scope optimization review](OPTIMIZATION_REVIEW_20261209.md) specifies lossless packed HICP in Analytical. Full keeps 080 original grain. All other non-MIMIT scopes retained. No server/laptop required. Earlier two-PC scenarios are historical alternatives, not active plans.

**OPT04 owner terminal PASS (2026-12-09):** 2019Q1 MIMIT 389,743 aggregate groups across three preview grains and all five HICP packed flows PASS. OPT05 global candidate available; evidence ZIP not yet independently reviewed. See resource plan for measured times and limitations.

**OPT05 owner terminal PASS:** 47/47 historical quarters, 19,592,220 source-label aggregate rows. OPT06A coordinated restore and MIMIT SQL bulk load candidate implemented; owner SQL runtime pending. Analytical remains unpublished until remaining C4/C5 and final acceptance.

**OPT06A owner terminal PASS:** analytical SQL database restored and 182/182 MIMIT partitions loaded; 19,592,220 aggregate groups. OPT06B coordinated loader candidate published; no final certification yet.

**OPT06B R3:** C4/C5 candidate passed; independently reviewed evidence including nested archive checks. Global physical census in R3 invalid (empty table enumeration); [OPT07](analytical/OPT07_ACCEPTANCE.md) corrects the census without reloading data. Semantic mapping, query acceptance, final backup and restore remain open.


**2026-12-11 OPT07A R2 PASS:** verified evidence archive, 107 tables, 43,069,215 physical rows, 70 views, 23 inline table-valued functions, 124 foreign keys; 52 OPT06B receipts and 182 MIMIT partitions reported PASS. OPT07B read-only core semantic/cross-source regression candidate implemented; runtime pending. See [current gate](analytical/OPT07B_SEMANTICS.md). Final delivery and Full certification remain open.


**2026-12-11 OPT07B runtime PASS:** 42 dataset routes, exact live inventories, 564 national / 11,796 regional monthly groups, 287,541,095 comparable MIMIT observations, 336 unique smoke-panel rows over 84 months. Independent ZIP SHA/CRC and eight additive-statistic CSV reconciliation PASS. Core semantic gate accepted within documented limits; OPT08A backup candidate implemented, runtime pending. See [backup gate](analytical/OPT08A_BACKUP.md). Final release and independent restore remain open; Full not certified.


**2026-12-11 OPT08A R2 PASS:** verified evidence and manifest; 5,335,990,272-byte backup, ten chunks, 138.315 seconds, 107 tables / 43,069,215 rows. Root setup and private prerelease upload/independent restore candidates implemented, runtime pending. See [delivery gate](analytical/OPT08B_DELIVERY.md). Full/rebuild remain uncertified; final release not yet promoted.
