# News and International Energy Shocks

**Status:** GDELT and institutional archives available; curated corpus not yet assembled
**Source:** https://www.gdeltproject.org/data.html
**Geography and frequency:** International, event/article level since 2015

## Why collect it?
Exploratory event timelines and forecast feature ablation; news sentiment alone is not evidence of causality.

## Fields to extract
Timestamp, source/link, entity, topic, country, OPEC/sanctions/supply shock tags, verification status

## Acquisition / transformation
Use narrow topic filtering, deduplication and an official source for event validation. Respect news copyright/API terms.

## Dataset publication checklist
Before calling a dataset validated, document download URL, source owner, rights/license, retrieved and publication dates, source version, original file checksum, units, unique keys, missing periods, duplicate checks, source cross-checks and transformation script. These are **planned fields**; actual file schemas require inspection.

## Files
Store a dated immutable original in `raw/` only when downloaded. Add a fetch or parser script only if needed; never commit empty directories or undistributable data. Existing repository files remain in `docs/` until validated migration.
