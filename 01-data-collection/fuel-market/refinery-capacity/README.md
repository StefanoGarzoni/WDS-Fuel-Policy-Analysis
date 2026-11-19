# European Refining Capacity (2009–2025)

**Source catalog for confirmation:** [Eurostat Energy](https://ec.europa.eu/eurostat/web/energy/database). **Exact original origin and license of the legacy workbook remain UNVERIFIED.** Do not cite Eurostat as the definitive source until the workbook's metadata is inspected.

## Current files
- [raw/dashboard_data_EU.xlsx](raw/dashboard_data_EU.xlsx): original legacy workbook, moved without modification from `docs/`. It was committed with the refinery addition, but its worksheet schema has not yet been inspected.
- [raw/refineries_extracted.txt](raw/refineries_extracted.txt): pre-existing flattened text extraction with country blocks and years 2025 down to 2009.
- [load_to_sqlserver.py](load_to_sqlserver.py): parser and safe-by-default loader. It creates the SQL table only when missing and **does not DROP existing data**.
- [test_parser.py](test_parser.py): parser smoke tests without SQL Server connection.

## Intended variables and scope
Country, year, number of refineries, primary capacity in kbbl per calendar day, capacity in Mt per year, percentage of EU total, optional biorefineries. Annual structural supply indicator; **not** refinery utilization, output or a short-term fuel price.

## Known limitations / checks
Validate the text against the true XLSX sheet layout, all 17 years per country, missing entries, changing reporting countries and biorefinery optional columns. The legacy extracted file ends in an `undefined` group; the parser skips that malformed/non-country marker. Source provenance and reliable original file layout remain gating issues before analytical use.

## Commands
```bash
python 01-data-collection/fuel-market/refinery-capacity/test_parser.py
python 01-data-collection/fuel-market/refinery-capacity/load_to_sqlserver.py
# Optional SQL Server load; requires WDS_DB_* environment configuration:
python 01-data-collection/fuel-market/refinery-capacity/load_to_sqlserver.py --apply
```
