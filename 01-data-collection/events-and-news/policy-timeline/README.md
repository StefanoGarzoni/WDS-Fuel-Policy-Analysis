# Validated Political and Regulatory Event Timeline

**Status:** To build from official primary texts
**Source:** https://www.normattiva.it/
**Geography and frequency:** Italy and major EU events, event dates

## Why collect it?
Event study and forecast-safe known future policies; avoid misclassification of postponed measures.

## Fields to extract
Policy ID, announcement/approval/effective/expiry dates, jurisdiction, affected fuels/vehicles, magnitude and legal URL

## Acquisition / transformation
Cross-check Gazzetta Ufficiale, EUR-Lex, ADM/MIMIT, official press; treat announcements and enacted law separately.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
