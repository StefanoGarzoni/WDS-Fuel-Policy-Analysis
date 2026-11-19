# MIMIT Ecobonus programs

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **ev-incentives**

## Source and purpose

- **Official source:** [MIMIT Ecobonus programs](https://www.mimit.gov.it/it/incentivi/ecobonus-automotive)
- **Original temporal grain:** Grant rounds
- **Role in the study:** Eligibility, budgets, planned grant amounts, scrappage rules and dates.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** program, eligible vehicle/household, grant amount, funding, opening and closing dates.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `POLICIES_AND_INCENTIVES__EV_INCENTIVES` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `dbo.incentive_programs` — **candidate table**, physical design starts at S04 |
| Natural record key | source, program, grant round and validity dates |
| Proposed fields | program, eligible vehicle/household, grant amount, funding, opening and closing dates. |
| Source lineage | Preserve `source_id` and the immutable `source_snapshot_sha256` with the normalized record |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

The source has a distinct identifier even when its observations join other sources in the same SQL table. Its legal/reporting dates and validity intervals remain explicit.

## Integration

Eligibility, budgets, planned grant amounts, scrappage rules and dates. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
