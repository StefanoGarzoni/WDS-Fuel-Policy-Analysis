# IEA EV vehicle prices and affordability

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md) · **vehicle-affordability**

## Source and purpose

- **Official source:** [IEA EV vehicle prices and affordability](https://www.iea.org/reports/global-ev-outlook-2026)
- **Original temporal grain:** Annual/selected markets
- **Role in the study:** EV versus ICE purchase cost, model availability and battery-cost trends.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, year, price segment, EV/ICE vehicle price and comparative affordability.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.iea_ev_observations` — **reuse candidate**, subject to S04 compatibility and view-isolation tests; companion chart schema pending |
| Natural record key | source, country, year, vehicle segment and price indicator |
| Proposed fields | country, year, price segment, EV/ICE vehicle price and comparative affordability. |
| Source lineage | Retain `source_id` and `source_snapshot_sha256` to identify provider and immutable input version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Different sources may share this table while retaining their original metric definitions and source IDs.

## Integration

EV versus ICE purchase cost, model availability and battery-cost trends. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Acquired companion inputs (not yet certified)

The [IEA Global EV Trends certificate](../global-ev-trends/CERTIFICATION.md) pins the local original 2026 workbook and API archives. They contain 26,007 CSV price rows and 22,582 workbook price rows (3,425 API-only price-sales keys), excluded from the trend SQL table. The 2020 price series is absent in both formats. Reuse these originals and their hashes for affordability profiling, without duplicating trend facts; additional price sources and historical recovery remain to be assessed. The core originals are frozen; companion acquisition and native chart profiling are now evidenced (S03), not full semantic normalization.

## Acquisition checkpoint — 2026-11-29 (S03)

[Acquisition script](acquire_iea_affordability.py) · [Native chart profiler](profile_iea_affordability_charts.py) · [Acquisition evidence](processed/acquisition_checkpoint.json).

- Owner archive `WDS_IEA_AFFORDABILITY_20261129_201556_887972.zip`, SHA-256 `d94971f13d9c2e095356269b88f5a0097575bc025bf72caa601d9b7997cd1be8`; 49 successful manifest objects verified (12 metadata pages, four PDFs, 33 chart pages), CRC passed.
- All 33 primary charts contain embedded data: 29 CSV matrices, four options-only charts, one CSV chart also has explicit option series. 1,431 matrix positions and 78 option points, not a count of unique analytic facts. No separately downloaded CSV; preserve decoded source attributes and original HTML, not simulated browser downloads.
- Two offline extraction replays produced byte-identical files. Full native extracts remain local pending rights review. `chart_inventory.json` SHA-256 `056e4c3857f5f5e1975500cb428f065b093222caff9df59eac53e761585ad6a5`.
- S04 pending: validate axis/category labels, mixed units, duplicate labels, ragged rows, signed values, future periods, source scope and all remaining PDF content. No cross-country backfill from aggregate charts.

## Schema decision gate

Review [043](../../database/schema/043_iea_ev_observations.sql) before writing new DDL: native 2026 annual CSV/XLSX price fields are compatible candidates. Reuse common source/snapshot provenance and the existing fact if all native values and keys fit, retaining the affordability source ID. Existing trend views must be explicitly source-isolated and regression tested on their original certified counts before adding price facts. Arbitrary chart axes, signed values and compound points are not compatible with the current annual native constraints; retain separate chart-native physical provenance if required. No DDL or ER change claimed at S03; update the ER and registry atomically when the schema decision is implemented.

Replay from the dataset folder:

```powershell
python profile_iea_affordability_charts.py --archive "$HOME\Downloads\WDS_IEA_AFFORDABILITY_20261129_201556_887972.zip" --output "$HOME\Downloads\WDS_IEA_AFF_CHART_PROFILE"
```

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [Pinned artifact inventory](../archive_inventory.json) (dataset key `vehicle-affordability`). All artifacts must be retrievable from this repository (dataset paths or indexed GitHub Release assets). Local copies are staging/backup only. [GitHub artifact manifest](processed/github_archive_manifest.json): 2/2 additional pinned entries available at publication checkpoint; historical S09 scope unchanged. All entries of this particular inventory are present; final retrieval/replay audit pending.
