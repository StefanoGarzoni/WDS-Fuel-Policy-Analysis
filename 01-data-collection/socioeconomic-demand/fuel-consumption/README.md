# MASE domestic petroleum consumption

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **fuel-consumption**

## Source and purpose

- **Official source:** [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi)
- **Original temporal grain:** Monthly; product breakdown
- **Role in the study:** Motor-fuel deliveries/consumption as intermediate variable from EV adoption.

**Current stage:** S09 — [certified selected original-source scope](CERTIFICATION.md), real SQL Server 2022 R9-R3 PASS; 983,925 candidates, 1,074,148 physical evidence links, 724 snapshots, three source IDs. [Exact SQL evidence](processed/r9_sql_evidence/sql.json) · [Publication pins](processed/r9_sql_evidence/publication.json). Category-wide P01–P07 and B01–B06 remain separate.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [S02_SOURCE_ASSESSMENT_20261203.md](S02_SOURCE_ASSESSMENT_20261203.md) | Selected original-source families, historical candidates and acquisition procedure |
| [collect_mase_consumption.py](collect_mase_consumption.py) | Browser-based acquisition and immutable evidence ZIP |
| [requirements-acquisition.txt](requirements-acquisition.txt) | Pinned acquisition dependencies (R1–R3) |
| [collect_mase_consumption_r2.py](collect_mase_consumption_r2.py) | R2 verified-cache direct HTTP collector |
| [R2_ACQUISITION_20261203.md](R2_ACQUISITION_20261203.md) | R1 audit, limitations and R2 gate |
| [collect_mase_consumption_r3.py](collect_mase_consumption_r3.py) | R3 exact archive recovery and direct acquisition |
| [R3_ACQUISITION_20261203.md](R3_ACQUISITION_20261203.md) | R3 acquisition gate and source inventory |
| [R3_AUDIT_R4_RECOVERY_20261203.md](R3_AUDIT_R4_RECOVERY_20261203.md) | Verified R3 census, targeted recovery, ER and overlap review |
| [recover_profile_mase_r4.py](recover_profile_mase_r4.py) | R4 recovery and native-position profiling |
| [R4_PRIMARY_CANDIDATE_20261203.md](R4_PRIMARY_CANDIDATE_20261203.md) | Verified source audit, candidate counts, ER and reproduction |
| [primary_r4_artifacts.json](primary_r4_artifacts.json) | Immutable original and candidate package pins, published and readback verified |
| [build_sisen_archive.py](build_sisen_archive.py) | Canonical SISEN package builder |
| [normalize_mase_primary.py](normalize_mase_primary.py) | Annual and modern-bulletin normalization |
| [deduplicate_primary_mase.py](deduplicate_primary_mase.py) | Native-scope distinct candidates and lineage links |
| [normalize_mase_legacy.py](normalize_mase_legacy.py) | Historic HTML native-scope candidate and evidence exports |
| [R5_LEGACY_20261204.md](R5_LEGACY_20261204.md) | Historical review, verified publication and main compatibility |
| [legacy_r5_qa.json](legacy_r5_qa.json) | Legacy replay and export digest pins |
| [review_mase_r6.py](review_mase_r6.py) | Exact revision decisions and selected BEN road observations |
| [extract_mase_history_r6.py](extract_mase_history_r6.py) | Pinned external historical comparison extraction |
| [R6_RECONCILIATION_20261204.md](R6_RECONCILIATION_20261204.md) | Revision policy, selected BEN/history scope, rights and reproduction |
| [r6_review_qa.json](r6_review_qa.json) | R6 input, script and output SHA pins |
| [prepare_mase_r7.py](prepare_mase_r7.py) | Consolidated candidate/evidence verification and exports |
| [probe_mase_gaps_r7.py](probe_mase_gaps_r7.py) | Targeted source delta and revision probe |
| [R7_CONSOLIDATION_20261204.md](R7_CONSOLIDATION_20261204.md) | R7 scope, analytical contract, remaining live gate |
| [r7_consolidation_qa.json](r7_consolidation_qa.json) | R7 QA and export SHA pins |
| [sql/fuel_demand_draft.sql](sql/fuel_demand_draft.sql) | Historical byte-pinned DDL executed in R9-R3, promoted unchanged to 069 |
| [normalize_mase_delta_r8.py](normalize_mase_delta_r8.py) | 2026 preliminary workbook quantity/evidence extraction |
| [assemble_mase_r8.py](assemble_mase_r8.py) | Pinned streaming cumulative assembly and collision guard |
| [R8_PRELIMINARY_DELTA_20261204.md](R8_PRELIMINARY_DELTA_20261204.md) | Live delta findings, diagnostics, reproduction and next gate |
| [r8_delta_qa.json](r8_delta_qa.json) | Exact delta/script/export pins and expected combined census |
| [build_istat_comparison.py](build_istat_comparison.py) | Original Istat companion package and exact replay |
| [load_mase_r9.py](load_mase_r9.py) | Scoped typed SQL loader, exact readback and repeat-zero |
| [run_mase_r9_gate.py](run_mase_r9_gate.py) | Single publication/replay/SQL verification |
| [test_mase_r9.py](test_mase_r9.py) | Offline contract tests |
| [R9_SQL_GATE_20261204.md](R9_SQL_GATE_20261204.md) | Historical source dispositions and selected gate |
| [r9_gate_qa.json](r9_gate_qa.json) | R9 archive/code pins and verified SQL census |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 scope, actual SQL proof and published-asset replay |
| [processed/r9_sql_evidence/manifest.json](processed/r9_sql_evidence/manifest.json) | Original evidence member pins and exact committed reports |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** month, fuel product, delivered/consumed volume or mass, unit and revisions.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION` + `_ISTAT_ENV` and `_ISTAT_HISTORY` companion suffixes ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.fuel_demand`, `wds.fuel_demand_evidence`, `wds.fuel_demand_decisions`, `wds.fuel_demand_core_map` — [078](../../database/schema/078_fuel_demand.sql) |
| Natural record key | source, native family, interval/grain, geography, product/channel, unit; value/state versions and separate physical evidence |
| Proposed fields | month, fuel product, delivered/consumed volume or mass, unit and revisions. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **Real SQL S09 in disposable instance; no permanent deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Motor-fuel deliveries/consumption as intermediate variable from EV adoption. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

**Certification:** Original [S09](CERTIFICATION.md) preserved; numbered migration 078 verified as part of 81-migration gate. [Shared Cat4 scope certification](../CAT4_S09_CERTIFICATION_20261208.md) and global M2 audit; no new additive MASE facts.
