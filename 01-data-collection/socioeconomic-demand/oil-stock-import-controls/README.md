# Eurostat oil product imports by partner

**Status:** Source found.
**Official source:** [Eurostat oil product imports by partner](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm)
**Native coverage/frequency:** Monthly.

## Research relevance
Supply chain exposure, imported products and origin composition.

## Planned extraction
- Preserve source-reported unit, dates, country/region, product/vehicle class and published/retrieved timestamps.
- Extract only variables supported by the source documentation. Record original field names before normalization.
- Document source-level primary keys, any reported missing values and historical availability.

## Acquisition & quality checks
Avoid duplication with fuel-market stocks; this category documents demand/macro role only.

## Source readiness checklist
- [ ] Inspect original file or API schema, and document provider, license and reuse conditions.
- [ ] Record URL, download command/method, release date, fetched date, raw file checksum and snapshot version.
- [ ] Check usable coverage for Italy 2019–2025 (or clearly mark insufficient periods), unique keys and units.
- [ ] Document planned transformations, joins, publication lags and limitations.
- [ ] Add an immutable `raw/` file or reproducible retrieval script only when actual data is acquired.

No dataset has been imported simply by creating this README.
