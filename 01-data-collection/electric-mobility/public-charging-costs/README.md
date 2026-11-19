# MIMIT public charging price reports

**Status:** Limited archive.
**Official source:** [MIMIT public charging price reports](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture)
**Native coverage/frequency:** Monthly reports (since 2025).

## Research relevance
Current public charging prices and fee differences.

## Planned extraction
- Preserve source-reported unit, dates, country/region, product/vehicle class and published/retrieved timestamps.
- Extract only variables supported by the source documentation. Record original field names before normalization.
- Document source-level primary keys, any reported missing values and historical availability.

## Acquisition & quality checks
Not necessarily long enough for 2019–2025 models.

## Source readiness checklist
- [ ] Inspect original file or API schema, and document provider, license and reuse conditions.
- [ ] Record URL, download command/method, release date, fetched date, raw file checksum and snapshot version.
- [ ] Check usable coverage for Italy 2019–2025 (or clearly mark insufficient periods), unique keys and units.
- [ ] Document planned transformations, joins, publication lags and limitations.
- [ ] Add an immutable `raw/` file or reproducible retrieval script only when actual data is acquired.

No dataset has been imported simply by creating this README.
