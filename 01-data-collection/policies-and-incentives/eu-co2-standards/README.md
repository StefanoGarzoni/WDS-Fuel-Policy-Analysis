# EU new-car and van CO2 fleet standards

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **eu-co2-standards**

**Status: S09 · Analysis Ready for a defined subset** — [certificate](CERTIFICATION.md) `eu-co2-standards-S09-v1` (2026-12-02): 23 legal events and 27 fleet-target rows from the Official Journal texts of Regulations (EC) No 443/2009, (EU) No 510/2011, (EU) 2019/631 and every act Cellar records as amending them. Limits are listed in the certificate and in [DISCREPANCIES.md](DISCREPANCIES.md).

**Post-S09 reviewed (P01-P07, 2026-12-03):** additive certificate [`eu-co2-standards-GR1`](gap-recovery/CERTIFICATION_GAP_RECOVERY.md), companion source `POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY`: 10 events and 28 targets (absolute 2025/2030 EU fleet-wide targets of Implementing Decision 2023/1623, 1999-2000 ACEA/KAMA/JAMA recommendations, super-credits) and 4 Commission-proposal `announced_date` resolutions not applied to v1 rows. Workspace: [gap-recovery/](gap-recovery/README.md).

## Source and purpose

- **Official source:** Publications Office of the EU (Cellar / EUR-Lex): [Regulation (EU) 2019/631](https://eur-lex.europa.eu/eli/reg/2019/631/oj), [Regulation (EC) No 443/2009](https://eur-lex.europa.eu/eli/reg/2009/443/oj), [Regulation (EU) No 510/2011](https://eur-lex.europa.eu/eli/reg/2011/510/oj) and their amending acts.
- **Original temporal grain:** event-driven (legal acts); targets are annual from the year written in the act.
- **Role in the study:** EU fleet-average CO2 obligations on manufacturers of new passenger cars (M1) and light commercial vehicles (N1), an upstream driver of EV supply and pricing.

## Requirements (S01)

**Status: requirements derived from the project question, as accepted by the dataset owner for the other datasets of this category on 2026-12-02.** They are requirements, not claims about acquired data.

1. **RQ1 — Chronology:** which EU fleet-wide CO2 targets for new cars and vans were adopted, published, entered into force and replaced, and when?
2. **RQ2 — Stringency:** what target level (g CO2/km, or % reduction of the 2021 target), zero- and low-emission benchmark and excess-emissions premium applied to each vehicle category and target year?
3. **RQ3 — EV supply and prices:** how are changes in announced stringency associated with EV registrations, model supply and prices in Italy? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 — Forecast information:** which target wording was already public at a given forecast date?

- **Variables:** act identity, event type, signature (enacted), Official Journal publication, entry into force (effective), announced date (Commission proposal; see EUC-001); provision, vehicle category, metric, printed value, original unit, target years, wording validity, public-known date, verbatim quote; `source_id`, `source_snapshot_sha256`.
- **Geography:** European Union (EU-wide obligations; no national variation).
- **Period:** 1970-01-01 to the latest published act. The first binding EU fleet CO2 regulation is Regulation (EC) No 443/2009; no rows are fabricated before it (EUC-006).
- **Target grain:** one row per regulation, provision, vehicle category, metric, first target year and setting act; one event row per act. A replaced wording is a new row, never an overwrite.
- **Accuracy:** every value and year is printed in the quoted Official Journal text; units are kept (NEDC/WLTP are not converted); dates are parsed from the act and cross-checked with Cellar metadata; unverified values stay NULL.

## Sources (S02)

| Source | Content | Authority | Reuse | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| Cellar content negotiation `publications.europa.eu/resource/celex/{CELEX}` | Official Journal XHTML of 23 acts | Publications Office of the EU | [EUR-Lex legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html): "Unless otherwise specified, you can re-use the legal documents published in EUR-Lex" (reuse policy Decision 2011/833/EU), read in the afir-charging-mandates snapshot of 2026-12-01 (SHA-256 `de23f6cd…c4ba54`); this folder's own notice snapshot is a bot-check page (EUC-008) | HTTP GET, 1 s delay | Selected |
| Cellar SPARQL `publications.europa.eu/webapi/rdf/sparql` | Amending acts, document/entry-into-force/end-of-validity dates, OJ publication dates, repeals | Same | Same | HTTP POST; queries stored as `.rq` | Selected (act discovery and date cross-check) |
| EUR-Lex consolidated texts (`02009R0443-20180517`, `02011R0510-20190708`, `02019R0631-20250709`) | Non-authentic consolidated wording | Same | Same, "documentation tool" | HTTP GET | Selected as **independent check only**, never as a value source |
| EEA CO2 monitoring data (cars/vans, manufacturer level) | Reported emissions per manufacturer and year | EEA | Open | Bulk download | **Excluded**: different grain (manufacturer-year performance, not legal obligations); candidate separate dataset (EUC-005) |
| Commission proposals (COM documents) | Announcement dates | Commission | Same | Not acquired | Deferred (EUC-001) |

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | This description |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Issues EUC-001…EUC-016, decisions and limits |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 certificate, fingerprints and limits |
| [acquire_eu_co2_standards.py](acquire_eu_co2_standards.py) | S03 acquisition (`eu`, `cons`, `text`) and offline `verify` |
| `raw/` | 3 immutable snapshots (38 files, 3.6 MB) with `SNAPSHOT_MANIFEST_EU_*.csv` (SHA-256, bytes, UTC retrieval time, status) |
| [normalize_eu_co2_standards.py](normalize_eu_co2_standards.py) | S06 build of `processed/` and the SQL loader |
| [test_eu_co2_standards.py](test_eu_co2_standards.py) | S05/S09 regression tests (15) |
| [corrections.json](corrections.json) | Correction manifest: empty (no correction needed) |
| [processed/eu_co2_events.csv](processed/eu_co2_events.csv) | 23 `wds.policy_events` rows |
| [processed/eu_co2_fleet_targets.csv](processed/eu_co2_fleet_targets.csv) | 27 `wds.fleet_co2_targets` rows |
| [processed/act_inventory.csv](processed/act_inventory.csv) | Every act with its target-row count |
| [processed/S04_PROFILE.md](processed/S04_PROFILE.md) | Profile, logical design and source-to-column mapping |
| [processed/S05_QA_REPORT.md](processed/S05_QA_REPORT.md) | QA results |
| [load_eu_co2_standards_sqlserver.sql](load_eu_co2_standards_sqlserver.sql) | Generated transactional, idempotent loader with full-row reconciliation |
| [validate_eu_co2_standards_s08.sql](validate_eu_co2_standards_s08.sql) · [run_sql_validation.sh](run_sql_validation.sh) | S07/S08 in a disposable SQL Server container |
| [processed/S07_S08_SQL_RUN.log](processed/S07_S08_SQL_RUN.log) | Full SQL run output |
| [.gitignore](.gitignore) · [.gitattributes](.gitattributes) | Un-ignore the SQL logs (EUC-009); keep certified bytes (EUC-010) |
| [gap-recovery/](gap-recovery/README.md) | Post-S09 P01-P07 workspace: baseline, search log, `gap-recovery/raw/` snapshots, additive build, tests, loader, P06 SQL log, [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) |

## Data fields and processing

`wds.policy_events`: act identity and dates (`enacted_date` = signature, `gazette_publication_date` = `public_known_date` = OJ publication, `effective_date` = entry into force computed from the act's own rule and matched to Cellar; `announced_date` NULL).

`wds.fleet_co2_targets` (migration [061](../../database/schema/061_fleet_co2_targets.sql)): `metric_code` ∈ `FLEET_OBJECTIVE`, `FLEET_AVERAGE`, `FLEET_WIDE_TARGET` (g CO2/km), `REDUCTION_VS_2021_TARGET` (%), `ZLEV_BENCHMARK_SHARE` (%), `EXCESS_EMISSIONS_PREMIUM` (EUR per g CO2/km per vehicle), `COMPLIANCE_AVERAGING_PERIOD` (calendar years); `target_text` as printed (e.g. `37,5 %`); `wording_valid_to` = day before a replacing act entered into force, or 2019-12-31 for the repealed regulations; `wording_ended_known_date` = publication of that replacing, deleting or repealing act. Reads for forecasting use `wds.fleet_co2_targets_known_at(@as_of)`.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.policy_events` (049) + `wds.fleet_co2_targets` (061) — **DDL defined** |
| Natural record key | source, regulation (`act_code`), provision, vehicle category, metric, period (first target year), setting event |
| Source lineage | every row carries `source_id` and the SHA-256 of the OJ text it was cut from; events also carry the date-evidence snapshot |
| Database state | Executed only in a disposable SQL Server 2022 container on 2026-12-02 ([log](processed/S07_S08_SQL_RUN.log)); **no persistent deployment** |

## Integration

Joined to other policy sources only through `wds.policy_events` dates and the forecast-safe `known_at` function; S08 verified an as-of join from ev-incentives, environmental-regulations and afir-charging-mandates events with no fan-out. Annual target years are never compared to daily dates without an explicit rule.
