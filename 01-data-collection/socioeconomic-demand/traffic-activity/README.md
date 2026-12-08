# MIT road mobility and ANAS traffic

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **traffic-activity**

## Source and purpose

- **Official source:** [MIT road mobility and ANAS traffic](https://www.mit.gov.it/)
- **Original temporal grain:** Monthly indicators if available
- **Role in the study:** Road and freight activity, particularly relevant for diesel consumption.

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Earlier checkpoints below are historical. Scoped SQL and analytical proof; final integrated database remains M5.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [../TRAFFIC_TOURISM_BATCH_20261205.md](../TRAFFIC_TOURISM_BATCH_20261205.md) | Verified source scope, overlap audit and acquisition plan |
| [../collect_traffic_tourism.py](../collect_traffic_tourism.py) | Shared original-source collector and evidence packaging |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** road/network, vehicle class, period, traffic intensity and/or freight flows.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__TRAFFIC_ACTIVITY` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.cat4_euro_*`, `wds.v_cat4_euro_numeric_native`, `wds.cat4_document_objects/cells` |
| Natural record key | Native flow/export/dimension tuple/period or report object/page/table/physical locator; network/unit/vehicle class/benchmark/edition |
| Proposed fields | road/network, vehicle class, period, traffic intensity and/or freight flows. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | Verified scoped SQL; no permanent integrated deployment ([certificate](CERTIFICATION.md)) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Road and freight activity, particularly relevant for diesel consumption. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

Eurostat native matrix representation and full exact roundtrip PASS, two byte-identical runs. [S05 evidence](../S05_NATIVE_NORMALIZATION_20261206.md); semantic selection and actual SQL pending. No physical fact count or source closure inferred from compression.

[MIT summary extraction](../S05_MIT_ROAD_SUMMARY_20261206.md) covers four recent reports and eight tables, keeping vehicle-km/TGM, benchmark, period and edition distinct. No graph estimates.

[Closure review and historical supplement](../S06_CLOSURE_REVIEW_20261206.md): Targeted review staged for CNIT motorway levels and MIT fuel-specific mileage estimates; no new extraction claim.

[Road supplement and fixed-PC inputs](../S06_ROAD_SUPPLEMENT_AND_FIXED_PC_INPUTS_20261206.md): owner targeted review PASS; 1457 selected road positions, 573 repeated equal CNIT keys, 645 distinct CNIT keys, eight MIT unit-conflict positions held. Local normalization PASS, final transfer consolidation staged; canonical SQL and S09 pending.

[Road and canonical document PASS](../CAT4_ROAD_CANONICAL_PASS_20261207.md): seven raw PDFs and two structured files published and remotely verified, 81,149 canonical document positions SQL PASS, incremental 43,641, repeat-zero and rollback PASS. 326 historic positions held locally. Native canonical integration and S09 pending.


**2026-12-07 latest checkpoint:** Two full Eurostat canonical scopes PASS (334,844 numeric observations); selected document SQL PASS; material residual document decisions and S08/S09 remain. See [numbered integration evidence](../CAT4_NUMBERED_FULL_PASS_20261207.md) and [remaining work](../CAT4_REMAINING_CANONICAL_GATE_20261207.md).


[Material review PASS and bounded candidates](../CAT4_MATERIAL_REVIEW_PASS_20261207.md): 6/6 gates, 333 actual independently extracted new candidate positions, selected macro/visual original replay staged. No S09 increment or repeated full SQL. Actual new source publication and additive SQL pending.


[Final material original replay PASS and incremental gate](../CAT4_FINAL_MATERIAL_INCREMENTAL_20261208.md): 2670 original-replayed positions, 32 additional visual printed road values, total delta 2702. Incremental SQL/publication staged, no S09 increment; no full native gate repetition.


[Final incremental SQL and publication PASS; S08 gate](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.


**2026-12-08 latest checkpoint:** [S09 certificate](CERTIFICATION.md) supersedes previous pending stage labels; [global gap audit](../../gap-audit/M2_BASELINE_20261208.md) started. Full DB validation and any selected future recovery remain separate.
