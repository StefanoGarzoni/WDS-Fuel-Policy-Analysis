# Eurostat Household Electricity Prices

**Status:** Official series available, extraction pending
**Source:** https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en
**Geography and frequency:** Italy/Europe, half-yearly

## Why collect it?
Operating cost comparison only; household prices do not represent public fast charger tariffs.

## Fields to extract
EUR/kWh, household band, taxes included/excluded, period

## Acquisition / transformation
Select one comparable consumption band; preserve semiannual grain and document price basis.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
