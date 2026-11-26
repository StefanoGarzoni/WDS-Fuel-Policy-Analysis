# Eurostat household electricity prices

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**Status: S02 · Catalogued.** Original acquisition and SQL verification pending.

## Source and scope

- [Eurostat nrg_pc_204](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) — half-yearly household electricity prices.
- [Full original compressed TSV](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_pc_204?format=TSV&compressed=true) · [SDMX download instructions](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-getting-started/sdmx2.1).
- [Official electricity price methodology](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm) — methodology changes from 2007-S2; earlier standard-consumer tariffs are not equivalent to later consumption-band prices.
- Provider browser inspected 2026-11-26 reports 1985-S1–2026-S1 overall coverage; this is **metadata, not verified raw coverage**. Check the historical companion `nrg_pc_204_h` for additional or overlapping original series before fixing the acquisition scope.
- Acquire all available geographies, periods, units, currencies, tax bases and consumption codes. No study-window filter. Household tariffs are a proxy for domestic EV charging costs, not public charging tariffs or vehicle-specific actual costs.

## Candidate SQL contract

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__ELECTRICITY_PRICES` ([registry](../../database/source_catalog.csv)) |
| Destination | `wds.electricity_prices` — candidate, subject to actual S04 profiling |
| Grain | Source dataset / snapshot × complete original series dimensions × half-year |
| Dimensions to preserve | Frequency, energy product, consumption band, tax treatment, unit, currency, geography; confirm against original header |
| Values | Original cell token and status flags; nullable exact numeric value; no missing-to-zero conversion |
| Lineage | Original dataset code, SHA-256, source row/period; observation and publication/retrieval times distinguished |
| SQL state | Not verified; [ER registry](../../database/ER.md) |

Never combine EUR, national currencies and PPS as equivalent prices. Preserve historic methodology boundaries, aggregate geographies and original codes; only compatible observations may enter comparisons. Do not use a snapshot's retrieval date as an observed historical first-release date.

## Files and next gate

- [Discrepancy register](DISCREPANCIES.md) — source scope and methodology checks pending.
- S03: acquire full unfiltered provider files unchanged, retain timestamps, URLs and SHA-256; verify gzip integrity and actual headers.
- S04–S06: profile full source, reconcile historical overlap, retain flags and missingness, normalize and test deterministically.
- S07–S09: real SQL Server load, exact reconciliation, repeat import, join and rollback tests, certificate and catalog/ER update.

No raw or processed artifact is claimed until acquired and verified.
