# Income, Inflation and Mobility Indicators

**Status:** Source catalog identified; indicator/table selection pending
**Source:** https://ec.europa.eu/eurostat
**Geography and frequency:** Italy national and regional where available; monthly/annual

## Why collect it?
Controls for confounding, secular trends, transport-demand shifts and cost dynamics.

## Fields to extract
Income/PPS, CPI/HICP, industrial activity, road traffic, vehicle sales, tourism, imports and inventories

## Acquisition / transformation
Select only relevant official ISTAT/Eurostat/MIT measures after coverage audit; document each table code and release lag.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
