# MASE Monthly Italian Fuel Prices

**Status:** Available in existing docs JSON, but validation pending
**Source:** https://sisen.mase.gov.it/dgsaie/open-data
**Geography and frequency:** Italy, monthly 1996–2026 (2026 partial); separate quarterly/annual summaries

## Why collect it?
Primary monthly target for regression and forecast. Cross-check excise with fiscal chronology; avoid duplicates from quarterly summaries.

## Fields to extract
Petrol and automotive diesel price, VAT, excise and net component; product codes; original reported units

## Acquisition / transformation
Keep JSON as legacy snapshot; confirm origin and units; filter month codes 1–12; check completeness, tax decomposition and conversion to EUR/litre.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
