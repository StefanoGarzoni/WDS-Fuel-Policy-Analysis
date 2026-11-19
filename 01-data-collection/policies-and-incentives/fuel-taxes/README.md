# ADM fuel excise schedules and VAT

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **fuel-taxes**

## Source and purpose

- **Official source:** [ADM fuel excise schedules and VAT](https://www.adm.gov.it/portale/-/aliquote-nazionali-anni-precedenti)
- **Original temporal grain:** Effective-date intervals
- **Role in the study:** Historical petrol/diesel tax rate changes and direct pass-through.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [`raw/Aliquote_nazionali_2026-11-08.pdf`](raw/Aliquote_nazionali_2026-11-08.pdf) | Original source file |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** fuel product, tax type, tax rate and unit, enacted/effective/expiry dates and legal citation.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Reconcile rates to official legal intervals and the fuel-price tax components, accounting for different reference periods and units. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Integration

Historical petrol/diesel tax rate changes and direct pass-through. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
## Legislative linkage

The PDF source is kept under `raw/`; event-level rates use the law's validity interval as the temporal key. Tax percentages and rates are cross-checked against observed price components to avoid adding already-included excise/VAT a second time.
