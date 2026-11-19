# MIMIT Station-Level Fuel Price Archive

**Status:** Identified, not yet imported
**Source:** https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi
**Geography and frequency:** Italy, reported station/day snapshots since 2015

## Why collect it?
Useful for spatial/competition extension; an unweighted average of stations may not match the official national price.

## Fields to extract
Station identifiers, prices, product, self/served, location, report dates

## Acquisition / transformation
Retrieve historical source files and station registry; record delimiter revisions, station churn, missing timestamps and source terms.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
