# MIMIT theoretical gross distribution margin

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **retail-margins**

## Source and purpose

- **Official source:** [MIMIT theoretical gross distribution margin](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti)
- **Original temporal grain:** Quarterly reports
- **Role in the study:** Assess retail margin proxy relative to CIF MED and ex-tax pump price.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** reference period, fuel type, pump price excluding taxes, wholesale reference, theoretical margin.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Check the stated formula, compare wholesale and net retail price units, and do not confuse gross margin with net profit. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__RETAIL_MARGINS` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.reported_fuel_market_observations` — [DDL 026](../../database/schema/026_reported_fuel_market_observations.sql) and [views 027](../../database/schema/027_reported_fuel_market_views.sql); real SQL Server 2022 verified, S09 for frozen scope |
| Natural record key | Immutable PDF hash + page + printed cell locator + series/product/market/service/period/unit; SHA-256 observation_id. |
| Data fields | reference period, fuel type, pump price excluding taxes, wholesale reference, theoretical margin. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **Real isolated SQL Server 2022 integration verified; no persistent deployment**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Assess retail margin proxy relative to CIF MED and ex-tax pump price. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Shared source acquisition — 2026-11-24

The [CIF MED source collection audit](../refined-wholesale/README.md#source-acquisition-audit--2026-11-24-s02-original-byte-handoff-pending) also collects the MIMIT national component dashboards and supplementary FIGISC reports relevant to this dataset. Do not download the same original files twice or confuse benchmark quotes, gross theoretical distribution margin, refinery margins and actual distributor profits. MIMIT monthly dashboard methodology defines theoretical distribution as net-of-tax pump price minus the refined-product quote. Preserve the explicitly printed reported margin separately from any derived residual; independently verify component arithmetic with the published rounding precision. Historical acquisition milestone: original bytes and real SQL have since been verified; see the S09 certificate. University authorization for academic use is owner-reported and collection proceeds for the private academic project.

[First shared handoff review (2026-11-24)](../refined-wholesale/SOURCE_HANDOFF_AUDIT_20261124.md) confirms all quarterly report pairs, annual FIGISC served/self gross margin tables and retrospective MIMIT monthly chart labels. Distinguish gross distribution from refinery margin and resolve the earlier quarterly glossary subtraction-order discrepancy against reported values. Historical S02 milestone; superseded by the S09 certificate.

## Normalization review — 2026-11-25

The [shared source-content audit](../refined-wholesale/README.md#normalization-review--2026-11-25) explains title/actual-content differences and source gaps. **1,157 original printed gross distribution margin cells**: 464 monthly MIMIT labels (34 months Jan 2024–Oct 2026, both fuels), 593 quarterly supplement monthly labels (57 petrol months and 56 diesel months Jan 2022–Sep 2026), 100 annual FIGISC service-specific labels (24 full years 2000–2023 + partial Jan–Jul 2024; 2 fuels × 2 service modes). Combined MIMIT publications cover all 58 monthly periods Jan 2022–Oct 2026 for both products. 6 monthly and 421 quarterly margin label slots are absent or not uniquely validated in individual publications. No estimated chart heights or missing observation imputation. The FIGISC annual service-mode margin is not the MIMIT unspecified-mode theoretical margin, refinery crack spread or net profit.

The oldest quarterly glossary reverses the subtraction wording compared to newer documents. We preserve the **reported positive printed distribution component** under its own series and original provenance; do not recalculate it using an inverted definition or assert the glossary error is definitively a mathematical correction. The later definition is ex-tax pump price minus refined quotation. Seven cross-publication one-cent differences are preserved, with dates/products/values in the [shared extraction QA](../refined-wholesale/processed/extraction_qa.json). No arbitrary first-wins; period and service groups remain independent. Missing original publication vintages and pre-2000 annual history are documented, not extrapolated.

[Normalized margin CSV gzip](processed/margin_observations.csv.gz) · [shared extractor and QA](../refined-wholesale/README.md#reproducibility-and-outputs) · [local SQL handoff](../refined-wholesale/README.md#owner-side-final-execution-no-hosted-actions). Shared DDL 026 and views 027 retain independent source IDs. **S09 for the frozen structured printed corpus:** [certificate](CERTIFICATION.md), [shared real SQL proof](../refined-wholesale/processed/sql_integration_evidence.json), [independent review](../refined-wholesale/processed/s09_review.json). Original archive retained in [private Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124). No persistent DB.

## Historical expansion audit — 2026-11-25

[Shared gap recovery investigation](../gap-recovery/HISTORICAL_GAP_RECOVERY_20261125.md): additional annual/monthly FIGISC sources and network/service-specific gross versus net-of-biofuel margins require distinct series dimensions. Historical search plan; subsequent acquisition and candidate observations are tracked in the shared workspace. Prior frozen S09 scope unchanged.

## Recovered originals and new candidate FIGISC national series — 2026-11-25

[Verified recovery handoff and extraction audit](../gap-recovery/RECOVERY_HANDOFF_REVIEW_20261125.md): **754 new candidate margin cells**, complete Jan 2000–May 2024 monthly gross margin and 1996–2025 annual industrial residual for both fuels. Industrial residual, theoretical gross margin and network net-of-biofuel margin remain independent. Petrol Jan 2002 original arithmetic residual 0.14 EUR/klt retained without correction. Network statistics and archived MIMIT charts normalized and SQL verified. Prior S09 scope preserved; additive scope now certified.

[Shared gap-recovery workspace](../gap-recovery/README.md) is the single location for recovery tools, candidate exports, validation evidence, source routing and outstanding gaps. Final recertified dataset outputs will live in their respective source directories; no candidate row is currently part of the certified exports.

## Additive historical recovery — 2026-11-26

The [shared recovery workspace](../gap-recovery/README.md) independently extracted **4,652 margin original cells**. The [completion audit](../gap-recovery/EXTRACTION_COMPLETION_20261126.md) documents real source titles, report vintage and coverage, unit conversions, conflicts, excluded cells and unresolved acquisition gaps. The base S09 certificate is unchanged; total 5,809 original cells is now certified for the frozen base plus additive recovery scopes. [DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) adds a separate recovery observation table under the existing source ID, and [DDL 029](../../database/schema/029_reported_fuel_market_recovery_views.sql) supplies unified views. No duplicate load of candidate exports, no synthetic dates or substituted benchmarks. Final source-specific routing and additive certification completed.

## Final recovery certification — 2026-11-26

**S09: 5,809 original source cells** (base plus 4,652 recovered). [Final recovery export](processed/margin_recovery_observations.csv.gz) has all 26 recovery table columns and is the sole source-specific recovery load input; the earlier workspace inputs are evidence only for this purpose. [Additive certificate](CERTIFICATION.md#additive-recovery-certification--2026-11-26) · [shared evidence](../gap-recovery/README.md#final-additive-s09-review--2026-11-26). Base exports unchanged. Published values and conflicts retained, not deduplicated by period or made into an artificial continuous series. No persistent DB.
