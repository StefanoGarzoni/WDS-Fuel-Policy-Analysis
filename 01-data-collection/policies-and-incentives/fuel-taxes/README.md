# Italian Excise and VAT Chronology

**Status:** Tax PDF already present; timeline not yet normalized
**Source:** https://www.adm.gov.it/portale/-/aliquote-nazionali-anni-precedenti
**Geography and frequency:** Italian fiscal events and rate effective intervals

## Why collect it?
Direct policy input for price decomposition/event study. Never add rate to already gross retail prices twice.

## Fields to extract
Petrol/diesel rates, unit, VAT, dates announced/effective/expired, legal instrument

## Acquisition / transformation
Cross-check ADM schedules with Gazzetta Ufficiale and Normattiva; account for amendments, special exceptions and unit conversion.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
