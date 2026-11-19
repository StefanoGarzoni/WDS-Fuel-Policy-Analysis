# European Commission Weekly Oil Bulletin

**Status:** Official source identified; local EU workbook not verified
**Source:** https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en
**Geography and frequency:** EU countries, weekly since 2005

## Why collect it?
Weekly Italy forecasts and limited France/Germany/Spain comparison; do not invent daily observations.

## Fields to extract
Retail price with/without taxes by fuel/country/week, tax-related fields where supplied

## Acquisition / transformation
Inspect official workbook sheets, confirm units and date conventions, preserve raw, convert with explicit mappings and check source comparability.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
