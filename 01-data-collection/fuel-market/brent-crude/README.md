# Brent Crude — FRED/EIA

**Status:** Identified, not yet imported
**Source:** https://fred.stlouisfed.org/series/DCOILBRENTEU
**Geography and frequency:** Global oil benchmark, daily trading observations

## Why collect it?
Key international cost driver; convert to EUR/barrel using matching ECB quote. Brent is not a wholesale petrol/diesel price.

## Fields to extract
USD/barrel spot rate; observation date; derived rolling weekly/monthly values

## Acquisition / transformation
Export CSV/official API; preserve daily observations, non-trading gaps, series identifiers and data release cutoffs.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
