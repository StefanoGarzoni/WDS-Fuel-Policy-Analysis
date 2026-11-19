# EU refinery capacity / biorefineries

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **refinery-capacity**

## Source and purpose

- **Official source:** [EU refinery capacity / biorefineries](https://ec.europa.eu/eurostat/web/energy/database)
- **Original temporal grain:** Annual; 2009–2025
- **Role in the study:** Number and technical capacity of refineries as structural supply controls.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [`raw/dashboard_data_EU.xlsx`](raw/dashboard_data_EU.xlsx) | Original source file |
| [`raw/refineries_extracted.txt`](raw/refineries_extracted.txt) | Original source file |
| [`load_to_sqlserver.py`](load_to_sqlserver.py) | SQL Server ingestion |
| [`test_parser.py`](test_parser.py) | Refinery parsing checks |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, year, number of refineries, kbbl/calendar-day, Mt/year, EU share and biorefinery count.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Check 17 year-columns against workbook, capacity units, percentages, missing biorefinery values and malformed country labels. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__REFINERY_CAPACITY` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `dbo.refinery_capacity` — **Logical design; physical DDL deferred** |
| Natural record key | source, country and year |
| Data fields | country, year, number of refineries, kbbl/calendar-day, Mt/year, EU share and biorefinery count. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `dbo.source_snapshots` |
| Logical SQL fields | `country → country_code` (ISO conversion), `year`, `refineries`, `primary_capacity_kbbl_cd`, `primary_capacity_mt_a`, `pct_eu_total`, `biorefineries` |
| Draft relationship | Annual country-level entity; see [refinery logical mapping](../../database/ER.md#draft-refinery-capacity-s04) |
| Separate loader | Existing `load_to_sqlserver.py` targets `dbo.Refineries` using country names, not the planned canonical table |
| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Number and technical capacity of refineries as structural supply controls. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
## Parser and SQL commands

```bash
python 01-data-collection/fuel-market/refinery-capacity/test_parser.py
python 01-data-collection/fuel-market/refinery-capacity/load_to_sqlserver.py
# Explicitly load into configured SQL Server:
python 01-data-collection/fuel-market/refinery-capacity/load_to_sqlserver.py --apply
```

The capacity table represents **annual potential throughput**, not actual refinery utilization. The workbook and text extraction are kept as distinct raw artifacts.
