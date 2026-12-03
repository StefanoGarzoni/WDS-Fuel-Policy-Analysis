# MASE domestic petroleum consumption

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **fuel-consumption**

## Source and purpose

- **Official source:** [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi)
- **Original temporal grain:** Monthly; product breakdown
- **Role in the study:** Motor-fuel deliveries/consumption as intermediate variable from EV adoption.

**Current stage:** S03 partial — R3 acquired 684/684 selected URLs, 681 unique originals; exact CRC/hash audit passed. [R3 audit and R4 recovery/profile gate](R3_AUDIT_R4_RECOVERY_20261203.md). Additional source links, 2026 test placeholder, source aliases and methodology pages under review; no S04 or S09 claim.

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

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** month, fuel product, delivered/consumed volume or mass, unit and revisions.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.fuel_demand` — **candidate**, finalized after S04 profiling |
| Natural record key | source, reference month, country and fuel product |
| Proposed fields | month, fuel product, delivered/consumed volume or mass, unit and revisions. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Motor-fuel deliveries/consumption as intermediate variable from EV adoption. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
