# Eurostat harmonised inflation (HICP)

**Status:** Source found.
**Official source:** [Eurostat harmonised inflation (HICP)](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en)
**Native coverage/frequency:** Monthly.

## Research relevance
General inflation and transport-price context.

## Planned extraction
- Preserve source-reported unit, dates, country/region, product/vehicle class and published/retrieved timestamps.
- Extract only variables supported by the source documentation. Record original field names before normalization.
- Document source-level primary keys, any reported missing values and historical availability.

## Acquisition & quality checks
Do not use fuel-inclusive inflation as an exogenous independent driver uncritically.

## Source readiness checklist
- [ ] Inspect original file or API schema, and document provider, license and reuse conditions.
- [ ] Record URL, download command/method, release date, fetched date, raw file checksum and snapshot version.
- [ ] Check usable coverage for Italy 2019–2025 (or clearly mark insufficient periods), unique keys and units.
- [ ] Document planned transformations, joins, publication lags and limitations.
- [ ] Add an immutable `raw/` file or reproducible retrieval script only when actual data is acquired.

No dataset has been imported simply by creating this README.
