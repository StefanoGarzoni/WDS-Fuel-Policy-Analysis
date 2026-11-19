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
