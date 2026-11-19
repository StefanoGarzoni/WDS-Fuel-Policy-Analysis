# Monthly EV Sales and National Vehicle Fleet

**Status:** Official data source identified; historical completeness pending
**Source:** https://ember-energy.org/data/monthly-ev-sales-data/
**Geography and frequency:** Italy primary, EU benchmarks; monthly new registrations and annual fleet

## Why collect it?
Measures EV diffusion and possible medium-run changes in road fuel demand.

## Fields to extract
BEV/PHEV/ICE registrations, all-car totals, market shares; ACI/UNRAE/EAFO validation

## Acquisition / transformation
Download Ember series; cross-check powertrain labels and totals with UNRAE/ACI; keep registration flow distinct from fleet stock.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
