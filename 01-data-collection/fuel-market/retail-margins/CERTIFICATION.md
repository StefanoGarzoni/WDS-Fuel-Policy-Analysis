# MIMIT / FIGISC published gross distribution margins — S09 · Analysis Ready

**Current certification (2026-11-26): S09, 5,809 original cells (1,157 base + 4,652 recovered).** The dated base proof below remains valid; see [additive recovery](#additive-recovery-certification--2026-11-26).

**Certified 2026-11-25** for the 1,157 source-anchored structured printed gross distribution margin observations in the frozen 2026-11-24 MIMIT and FIGISC corpus. Source ID `FUEL_MARKET__RETAIL_MARGINS`. Not actual distributor net profit, refinery margin or crack spread.

## Coverage and observation conservation

| Published series | Rows | Actual coverage |
| --- | ---: | --- |
| MIMIT monthly theoretical margin | 464 | Jan 2024–Oct 2026, 34 months each product, EUR/L |
| MIMIT quarterly chart supplements (monthly observations) | 593 | Jan 2022–Sep 2026, 57 petrol and 56 diesel distinct months, EUR/L |
| FIGISC annual gross margin | 100 | 2000–2023 + Jan–Jul partial 2024, 2 fuels × 2 service modes, EUR/L |
| **Total** | **1,157** | Original printed cells |

Combined MIMIT report families contain all 58 months Jan 2022–Oct 2026 for both fuels. 427 missing/ambiguous chart-label slots (6 monthly and 421 quarterly) are recorded, not estimated. Seven cross-family margin differences of EUR 0.01/L remain separate, not overwritten. The earliest quarterly glossary has reverse subtraction wording; retain the positive printed reported component without recalculation or sign change. Later definitions state net-of-tax pump price minus refined quotation, but no full-history component arithmetic identity is certified. FIGISC self/served and MIMIT unspecified-mode series remain distinct. Pre-2000 annual and pre-2022 monthly coverage remain gaps; partial 2024 not annualized.

## Verified original source and execution

- [Immutable private GitHub Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124) · [original ZIP](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/download/cif-med-original-handoff-20261124/WDS_CIF_MED_SOURCE_HANDOFF.zip), 72,479,652 bytes, asset ID 791124570, SHA-256 `ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d`. Live Release metadata independently matched the owner-supplied archive, including name, size, digest and upload state; the asset was not redownloaded in this review.
- Original handoff: 38/64 selected PDFs, 7 HTML pages, 1,266 text-bearing PDF pages, all 46 manifest checksums passed during source inspection. 24 MIMIT monthly reports returned 404 and 2 FIGISC attachments returned 500. The 39 regional-only MIMIT supplements were deliberately outside this national/benchmark scope. Originals and failed URL inventory are retained.
- Owner-executed real SQL Server 2022 Developer (16.0.4325.4), Docker on Windows/Linux context, at 2026-11-25 10:43:16 UTC, tested commit [8dfbf795](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/8dfbf79546562f0fb35267516417f228748c9b05). Five Python contract tests passed, none skipped. The test imported both independent source IDs in a disposable database.
- Shared SQL proof: 3,875 first-load rows, 0 second-load inserts, all 20 columns of every row compared twice, deliberate value mutation detected and rolled back; 3,875 lineage matches, 49 source-ID/PDF-hash snapshots, 2,080 exact series groups, 1,042 same-report quote/margin joins. Both analytical views matched independently computed Python results.
- Independent review matched the two committed compressed export SHA-256 values and the three tested DDL SHA-256 values (Windows CRLF checkout) against the tested Git revision. Source and normalized export validation was previously replayed twice byte-identically. The SQL execution evidence is the owner-supplied console JSON, not a fresh independent SQL execution. No additional hosted GitHub Actions, no permanent WDS database.

## Scope restrictions

S09 is a **source-vintage and measure-specific certification**, not a claim that every historical report could be obtained, nor an exhaustive extraction of every incidental numeric statement or unlabeled chart line. The target acquisition horizon is 1970–latest, but only the periods below are evidenced. Missing documents/periods can be reopened in a new immutable acquisition; no invented dates, source values, quote conversions or interpolations. The related source series remain independent.

[Source-content audit and decisions](README.md#normalization-review--2026-11-25) · [Discrepancies](DISCREPANCIES.md) · [Normalized CSV gzip](processed/margin_observations.csv.gz) · [Shared source manifest](../refined-wholesale/processed/source_manifest.json) · [Extraction QA](../refined-wholesale/processed/extraction_qa.json) · [Owner SQL proof](../refined-wholesale/processed/sql_integration_evidence.json) · [Independent certification review](../refined-wholesale/processed/s09_review.json) · [Wholesale certificate](../refined-wholesale/CERTIFICATION.md).

SQL destination: `wds.reported_fuel_market_observations`, [DDL 026](../../database/schema/026_reported_fuel_market_observations.sql) and [views 027](../../database/schema/027_reported_fuel_market_views.sql). Separate source ID; exact same-report join is validated, not an asserted full cross-source or national pump-price identity.

**Base lifecycle: S09 for the original frozen scope; extended below.**

## Additive recovery certification — 2026-11-26

**S09 for 4,652 additional source cells; 5,809 certified original cells across both frozen corpora.** The preceding certificate remains the original base proof.

754 FIGISC national, 1,594 MIMIT, 2,304 FIGISC network. Monthly FIGISC gross margin Jan 2000–May 2024, annual industrial residual 1996–2025, MIMIT Jan 2022–Oct 2026 and network/service series 2015–2025 (partial periods explicitly marked). Industrial residual, gross margin and net-of-biofuel measure remain distinct.

[Recovery archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) retained in pinned Git branch; [owner real SQL evidence](../gap-recovery/recovery_20261125/sql_integration_evidence.json) at tested commit `9a839e0a87e1ea36d610b03b65a669db33bc6cc3`; [independent review](../gap-recovery/recovery_20261125/s09_review.json). All 14,022 combined rows, 202 snapshots, 6,566 exact groups, 36 conflicting groups, 2,348 recovery pairs, duplicate reimport and rollback checks passed. SQL executed by owner, not independently rerun. [Final 26-column recovery export](processed/margin_recovery_observations.csv.gz) independently reproduced byte-identically, all fields match verified recovery preflight; SHA-256 `7a0c68b5ab9ed7942d0acc83fa64692f3cf21ea7a0c99cbdcb3cf794fba9e484`. Keep base and recovery separate, load only one representation of recovery. [DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) and [views 029](../../database/schema/029_reported_fuel_market_recovery_views.sql). [Scope and discrepancies](../gap-recovery/EXTRACTION_COMPLETION_20261126.md). 16 unsuccessful acquisition candidates, 182 exclusions and earlier uncovered years remain documented; this is not a claim of complete 1970–2026 coverage or actual permanent SQL deployment.
