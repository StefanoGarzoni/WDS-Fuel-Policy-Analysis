# Italian Petrol and Diesel Deliveries/Consumption

**Status:** Official tables identified, not yet integrated
**Source:** https://sisen.mase.gov.it/dgsaie/open-data
**Geography and frequency:** Italy, monthly/annual depending on product series

## Why collect it?
Tests EV adoption → actual fuel demand channel; deliveries are not identical to direct road usage.

## Fields to extract
Physical petrol/diesel deliveries or inland consumption, units, time, definition

## Acquisition / transformation
Retrieve official products, handle mass/volume units and revisions; distinguish road transport from heating/industrial uses.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
