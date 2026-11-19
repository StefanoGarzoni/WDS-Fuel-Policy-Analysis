# Eurostat crude/product imports and stocks

**Status:** Source found.
**Official source:** [Eurostat crude/product imports and stocks](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm)
**Native coverage/frequency:** Monthly.

## Research relevance
Inventory dynamics as potential oil-market supply controls; imports by origin via nrg_ti_oilm.

## Planned extraction
- Preserve source-reported unit, dates, country/region, product/vehicle class and published/retrieved timestamps.
- Extract only variables supported by the source documentation. Record original field names before normalization.
- Document source-level primary keys, any reported missing values and historical availability.

## Acquisition & quality checks
Separate stocks from imports; avoid confusing barrels, tonnes and energy units.

## Source readiness checklist
- [ ] Inspect original file or API schema, and document provider, license and reuse conditions.
- [ ] Record URL, download command/method, release date, fetched date, raw file checksum and snapshot version.
- [ ] Check usable coverage for Italy 2019–2025 (or clearly mark insufficient periods), unique keys and units.
- [ ] Document planned transformations, joins, publication lags and limitations.
- [ ] Add an immutable `raw/` file or reproducible retrieval script only when actual data is acquired.

No dataset has been imported simply by creating this README.
