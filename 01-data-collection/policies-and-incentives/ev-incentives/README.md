# Italian EV Incentives and Ecobonus

**Status:** Official pages available; comprehensive time history to build
**Source:** https://www.mimit.gov.it/it/incentivi/ecobonus-automotive
**Geography and frequency:** Italy, grant rounds and funding windows from 2019 onward

## Why collect it?
Indirect EV-sales and fleet-demand link with delays; not assumed to move fuel prices directly.

## Fields to extract
Grant amount, budget, eligibility, scrappage requirements, booking windows and actual disbursements if published

## Acquisition / transformation
Extract from decrees and Ecobonus official dashboard; distinguish budget announced from money actually committed; log dates.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
