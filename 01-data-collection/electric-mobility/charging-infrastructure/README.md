# Public Charging Infrastructure

**Status:** EAFO available; regional/time coverage to verify
**Source:** https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure
**Geography and frequency:** Italy and Europe, annual or more frequent depending on file

## Why collect it?
Test whether EV uptake differs with charging accessibility; charger supply may respond to existing EV demand.

## Fields to extract
Public active/installed charging points, AC/DC power bands, regional counts if available

## Acquisition / transformation
Prefer harmonized EAFO; cross-check Motus-E reports; reconcile station vs point vs connector, installed vs operational.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
