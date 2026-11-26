# CIF MED / published refined-product quotations — S09 · Analysis Ready

**Current certification (2026-11-26): S09, 8,213 original cells (2,718 base + 5,495 recovered).** The dated base proof below remains valid; see [additive recovery](#additive-recovery-certification--2026-11-26).

**Certified 2026-11-25** for the 2,718 source-anchored structured printed quotation observations in the frozen 2026-11-24 MIMIT and FIGISC corpus. Source ID `FUEL_MARKET__REFINED_WHOLESALE`. Not a raw daily commercial quotation feed.

## Coverage and observation conservation

| Published series | Rows | Actual coverage and unit |
| --- | ---: | --- |
| MIMIT monthly report CIF MED | 470 | Jan 2024–Oct 2026, 34 months each product, EUR/L |
| MIMIT quarterly supplements (monthly observations) | 578 | Jan 2022–Sep 2026, 57 petrol and 54 diesel distinct months, EUR/L |
| FIGISC annual CIF MED | 150 | 2000–2023 + partial Jan–Jul 2024, EUR/L and USD/t; includes 50 corroborating printed cells |
| FIGISC monthly regional refined products | 1,520 | Jan 2011–Oct 2026, 190 months × 2 fuels × 4 markets, USD/bbl |
| **Total** | **2,718** | Structured original printed observations, not distinct periods |

Combined MIMIT report families contain all 58 months Jan 2022–Oct 2026 for both fuels. 436 quarterly quote label slots without a uniquely verified printed value remain excluded and recorded. Two cross-family gasoline differences of EUR 0.01/L are retained as separate evidence; no within-family conflict at printed precision. FIGISC's mislabeled diesel $/LT header is retained and canonical EUR/L corroborated by all 25 matching entries in the second table. FIGISC regional USD/bbl is not asserted equivalent to CIF MED 10 ppm EUR/L; no unverified mass/volume or FX conversion. Missing monthly CIF MED EUR/L before 2022, annual pre-2000 and regional monthly 2000–2010 (and earlier) remain gaps in this corpus. Annual 2024 is partial, not annualized.

## Verified original source and execution

- [Immutable private GitHub Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124) · [original ZIP](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/download/cif-med-original-handoff-20261124/WDS_CIF_MED_SOURCE_HANDOFF.zip), 72,479,652 bytes, asset ID 791124570, SHA-256 `ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d`. Live Release metadata independently matched the owner-supplied archive, including name, size, digest and upload state; the asset was not redownloaded in this review.
- Original handoff: 38/64 selected PDFs, 7 HTML pages, 1,266 text-bearing PDF pages, all 46 manifest checksums passed during source inspection. 24 MIMIT monthly reports returned 404 and 2 FIGISC attachments returned 500. The 39 regional-only MIMIT supplements were deliberately outside this national/benchmark scope. Originals and failed URL inventory are retained.
- Owner-executed real SQL Server 2022 Developer (16.0.4325.4), Docker on Windows/Linux context, at 2026-11-25 10:43:16 UTC, tested commit [8dfbf795](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/8dfbf79546562f0fb35267516417f228748c9b05). Five Python contract tests passed, none skipped. The test imported both independent source IDs in a disposable database.
- Shared SQL proof: 3,875 first-load rows, 0 second-load inserts, all 20 columns of every row compared twice, deliberate value mutation detected and rolled back; 3,875 lineage matches, 49 source-ID/PDF-hash snapshots, 2,080 exact series groups, 1,042 same-report quote/margin joins. Both analytical views matched independently computed Python results.
- Independent review matched the two committed compressed export SHA-256 values and the three tested DDL SHA-256 values (Windows CRLF checkout) against the tested Git revision. Source and normalized export validation was previously replayed twice byte-identically. The SQL execution evidence is the owner-supplied console JSON, not a fresh independent SQL execution. No additional hosted GitHub Actions, no permanent WDS database.

## Scope restrictions

S09 is a **source-vintage and measure-specific certification**, not a claim that every historical report could be obtained, nor an exhaustive extraction of every incidental numeric statement or unlabeled chart line. The target acquisition horizon is 1970–latest, but only the periods below are evidenced. Missing documents/periods can be reopened in a new immutable acquisition; no invented dates, source values, quote conversions or interpolations. The related source series remain independent.

[Source-content audit and discrepancy decisions](README.md#normalization-review--2026-11-25) · [Discrepancies](DISCREPANCIES.md) · [Normalized CSV gzip](processed/wholesale_observations.csv.gz) · [Source manifest](processed/source_manifest.json) · [Extraction QA](processed/extraction_qa.json) · [Owner SQL proof](processed/sql_integration_evidence.json) · [Independent certification review](processed/s09_review.json) · [Margin certificate](../retail-margins/CERTIFICATION.md).

SQL destination: `wds.reported_fuel_market_observations`, [DDL 026](../../database/schema/026_reported_fuel_market_observations.sql) and [views 027](../../database/schema/027_reported_fuel_market_views.sql). View groups agree only within a series (NULL on conflict); same-report component joins use PDF hash, calendar period, product, service, unit and report family. No full-history pump-price identity asserted.

**Base lifecycle: S09 for the original frozen scope; extended below.**

## Additive recovery certification — 2026-11-26

**S09 for 5,495 additional source cells; 8,213 certified original cells across both frozen corpora.** The preceding certificate remains the original base proof.

2,262 FIGISC national, 1,594 MIMIT, 1,091 IEA and 548 OPEC. Annual Italian CIF MED 1996–2025, monthly FIGISC Jan 2000–May 2024 and MIMIT Jan 2022–Oct 2026; IEA/OPEC are separately identified spot benchmarks, not a CIF MED extension.

[Recovery archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) retained in pinned Git branch; [owner real SQL evidence](../gap-recovery/recovery_20261125/sql_integration_evidence.json) at tested commit `9a839e0a87e1ea36d610b03b65a669db33bc6cc3`; [independent review](../gap-recovery/recovery_20261125/s09_review.json). All 14,022 combined rows, 202 snapshots, 6,566 exact groups, 36 conflicting groups, 2,348 recovery pairs, duplicate reimport and rollback checks passed. SQL executed by owner, not independently rerun. [Final 26-column recovery export](processed/wholesale_recovery_observations.csv.gz) independently reproduced byte-identically, all fields match verified recovery preflight; SHA-256 `3f193c8e786a650563d9a189941c130b7c4ec7295d39d8a142751478647e667f`. Keep base and recovery separate, load only one representation of recovery. [DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) and [views 029](../../database/schema/029_reported_fuel_market_recovery_views.sql). [Scope and discrepancies](../gap-recovery/EXTRACTION_COMPLETION_20261126.md). 16 unsuccessful acquisition candidates, 182 exclusions and earlier uncovered years remain documented; this is not a claim of complete 1970–2026 coverage or actual permanent SQL deployment.
