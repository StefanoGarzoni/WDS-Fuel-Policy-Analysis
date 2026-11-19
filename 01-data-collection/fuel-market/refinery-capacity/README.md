# European Refinery Capacity

**Status:** Existing extracted refinery file; exact upstream provenance pending
**Source:** https://ec.europa.eu/eurostat/web/energy/database
**Geography and frequency:** Countries, annual 2009–2025

## Why collect it?
Structural supply background, not actual throughput. Retain annual frequency and note trailing undefined country block.

## Fields to extract
Refinery count, capacity kbbl/cd or Mt/year, EU percentage, biorefinery counts

## Acquisition / transformation
Verify primary source for docs/refineries, inspect parser structure and missing rows; do not run destructive SQL script against shared DB.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
