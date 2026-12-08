# ISTAT activity and employment

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **economic-controls**

## Source and purpose

- **Official source:** [ISTAT activity and employment](https://esploradati.istat.it/)
- **Original temporal grain:** Monthly/annual by variable
- **Role in the study:** Economic production, employment and activity as price/demand controls.

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Earlier checkpoints below are historical. Scoped SQL and analytical proof; final integrated database remains M5.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [S02_ACQUISITION_20261204.md](S02_ACQUISITION_20261204.md) | Source scope, historical coverage and reuse/overlap audit |
| [collect_istat_controls.py](collect_istat_controls.py) | Bounded official SDMX/archive acquisition and evidence collector |
| [recover_istat_employment.py](recover_istat_employment.py) | Historical R3 live partition collector; strict bounds rejected four valid expanded responses |
| [audit_employment_r4.py](audit_employment_r4.py) | Offline actual-window and native-key reconciliation |
| [S03_ACQUISITION_R4_20261205.md](S03_ACQUISITION_R4_20261205.md) | Verified selected acquisition and immutable source pins |
| [r4_acquisition_qa.json](r4_acquisition_qa.json) | Exact replay QA |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** region/country, period, economic activity, employment and industrial indicators.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__ECONOMIC_CONTROLS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.cat4_istat_*`, `wds.v_cat4_istat_numeric_native`, `wds.cat4_document_objects/cells` |
| Natural record key | Provider, flow, export SHA, complete native dimensions and period; document object and physical sheet/row/column |
| Proposed fields | region/country, period, economic activity, employment and industrial indicators. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | Verified scoped SQL; no permanent integrated deployment ([certificate](CERTIFICATION.md)) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Economic production, employment and activity as price/demand controls. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

S05 partial: [quarterly GDP overlap and historical physical profiling](../S05_RECONCILIATION_20261206.md); common value selection planned, not normalized. 9 economic XLS pending full BIFF8 profiling.

Historical workbook physical profile completed: 9 workbooks, 69 sheets, 134,454 nonempty cells; [owner review](../S05_OWNER_REVIEW_20261206.md). Hours pre-1980 zero placeholders excluded from analytical selection but preserved physically. Full semantic extraction pending.

Selected historical GDP and labour normalization PASS (36,074 physical measure cells, exact readback twice), [S05 checkpoint](../S05_NATIVE_NORMALIZATION_20261206.md). Other historical tables and SDMX normalization pending; no S09 increment.

[Selected SDMX normalization](../S05_ISTAT_NATIVE_20261206.md) PASS: 18 flows, 4,339,853 native positions; 49,320 equal employment-window repeats retain all physical bindings. Historical selection and cross-flow semantics/SQL pending.

[Closure review and historical supplement](../S06_CLOSURE_REVIEW_20261206.md): Historical supplement: 4,306 additional selected SEC95 expenditure/production/value-added cells, actual local replay PASS; native SQL integration pending.

[Road and canonical document PASS](../CAT4_ROAD_CANONICAL_PASS_20261207.md): seven raw PDFs and two structured files published and remotely verified, 81,149 canonical document positions SQL PASS, incremental 43,641, repeat-zero and rollback PASS. 326 historic positions held locally. Native canonical integration and S09 pending.


**2026-12-07 latest checkpoint:** 18 remaining ISTAT scopes, canonical full isolated SQL and quarterly common-key comparison staged; historical document SQL already passed for selected published scope. See [numbered integration evidence](../CAT4_NUMBERED_FULL_PASS_20261207.md) and [remaining work](../CAT4_REMAINING_CANONICAL_GATE_20261207.md).


[Remaining canonical native R2 PASS](../CAT4_REMAINING_BOUNDED_PASS_20261207.md): 23/23 scopes, 65/65 batches, 45,095,923 numeric positions, SQL-extracted GDP/HICP comparison independently recomputed. M1.1 closed, no simultaneous HICP/whole-category persistence or new S09. [M1.2 material review](../CAT4_MATERIAL_REVIEW_20261207.md) staged; no repeated full SQL gate.


[Material review PASS and bounded candidates](../CAT4_MATERIAL_REVIEW_PASS_20261207.md): 6/6 gates, 333 actual independently extracted new candidate positions, selected macro/visual original replay staged. No S09 increment or repeated full SQL. Actual new source publication and additive SQL pending.


[Final material original replay PASS and incremental gate](../CAT4_FINAL_MATERIAL_INCREMENTAL_20261208.md): 2670 original-replayed positions, 32 additional visual printed road values, total delta 2702. Incremental SQL/publication staged, no S09 increment; no full native gate repetition.


[Final incremental SQL and publication PASS; S08 gate](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.


**2026-12-08 latest checkpoint:** [S09 certificate](CERTIFICATION.md) supersedes previous pending stage labels; [global gap audit](../../gap-audit/M2_BASELINE_20261208.md) started. Full DB validation and any selected future recovery remain separate.
