# ECB EUR/USD Rates

**Status:** Identified, not yet imported
**Source:** https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html
**Geography and frequency:** Euro area, daily business-day reference rates

## Why collect it?
Converts USD crude/wholesale quotes into EUR; needed for economic attribution and forecasting.

## Fields to extract
Date, USD per EUR, inverse rate if needed

## Acquisition / transformation
Download historical reference rates; explicitly record USD/EUR direction; check missing holidays and join convention.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
