# Eurostat harmonised inflation (HICP)

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **inflation-hicp**

## Source and purpose

- **Official sources:** [archived HICP index](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en), [current ECOICOP 2 HICP](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_minr), [methodology and transition](https://ec.europa.eu/eurostat/web/hicp/information-data)
- **Original temporal grain:** Monthly
- **Role in the study:** General inflation and transport-price context.

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Earlier checkpoints below are historical. Full isolated batch coverage; simultaneous complete HICP persistence remains M5.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [../collect_eurostat_macro.py](../collect_eurostat_macro.py) | Shared Eurostat original acquisition and structural census |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, month, harmonized CPI index/rate and reference base.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__INFLATION_HICP` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.cat4_euro_*` and `wds.v_cat4_euro_numeric_native` |
| Natural record key | Provider, flow, export SHA, exact native frequency/unit/classification/geography and month |
| Proposed fields | country, month, harmonized CPI index/rate and reference base. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | Verified scoped SQL; no permanent integrated deployment ([certificate](CERTIFICATION.md)) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

General inflation and transport-price context. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

Eurostat native matrix representation and full exact roundtrip PASS, two byte-identical runs. [S05 evidence](../S05_NATIVE_NORMALIZATION_20261206.md); semantic selection and actual SQL pending. No physical fact count or source closure inferred from compression.


**2026-12-07 latest checkpoint:** Five remaining HICP matrices, canonical full isolated SQL and all-items diagnostic comparison staged; classification and base remain distinct. See [numbered integration evidence](../CAT4_NUMBERED_FULL_PASS_20261207.md) and [remaining work](../CAT4_REMAINING_CANONICAL_GATE_20261207.md).


[Remaining canonical native R2 PASS](../CAT4_REMAINING_BOUNDED_PASS_20261207.md): 23/23 scopes, 65/65 batches, 45,095,923 numeric positions, SQL-extracted GDP/HICP comparison independently recomputed. M1.1 closed, no simultaneous HICP/whole-category persistence or new S09. [M1.2 material review](../CAT4_MATERIAL_REVIEW_20261207.md) staged; no repeated full SQL gate.


[Final incremental SQL and publication PASS; S08 gate](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.


**2026-12-08 latest checkpoint:** [S09 certificate](CERTIFICATION.md) supersedes previous pending stage labels; [global gap audit](../../gap-audit/M2_BASELINE_20261208.md) started. Full DB validation and any selected future recovery remain separate.
