# Eurostat national charging — S09 certification

**S09 · Analysis Ready (2026-11-29), frozen unfiltered national JSON-stat scope.** [Dataset](README.md) · [Discrepancies](DISCREPANCIES.md).

| Scope | Verified count |
| --- | ---: |
| Original JSON-stat cubes / matched alternate TSVs | 2 / 2 |
| Native positions | 4,270 |
| Numeric values / genuine zeros | 1,667 / 129 |
| Missing positions / flagged missing subset | 2,603 / 2 |
| Fractional NR positions (CH) | 22 |
| Annual point-total view positions | 316 |
| Reconciliation pairs / source residuals | 479 / 28 |
| SQL rows incl. provenance | 4,272 |

2019–2025, 35/33 original geography codes; source collection starts in 2019. Italy point totals only 2024–2025. No source correction or cross-provider backfill.

## Frozen version and gates

- Original ZIP: `WDS_EUROSTAT_CHARGING_20261129_160149_224567.zip`, SHA-256 `cea438963b66bf98f033bcccdf66098f83b36b0f6dd73e18196a3c662cb4b6b1`; original methodology and copyright notice remain in local ZIP. JSON-stat and alternate compressed TSV originals versioned in Git.
- [Candidate manifest](processed/sql_candidate_manifest.json) SHA-256 `c20f57bc68277eaeb2507877168a7b22c6a25c11bc2b20d4b968bfcc7453a8a4`; tested commit [0e86ab1](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/0e86ab17986b7f13125a0d2a11c9358c30317a2e).
- [DDL 042](../../database/schema/042_eurostat_charging.sql), [normalizer](normalize_eurostat.py), [SQL runner](run_eurostat_sql_local.py).

| Stage | Evidence |
| --- | --- |
| S01–S03 | Two unfiltered official national cubes; original archive hashes verified; both alternate TSVs HTTP 200 and independently matched (1,669 numeric/flagged keys) |
| S04–S05 | Complete native positions, flag/value reconstruction; 479 arithmetic/cross-cube pairs, 28 residuals retained; 22 fractional Swiss counts; no unsupported repair |
| S06 | Independent original archive replay, ten frozen artifact hashes and corresponding Git blobs match |
| S07 | SQL Server 2022 Developer 16.0.4325.4, 2 snapshots + 4,270 positions, all fields verified twice, zero second-pass inserts |
| S08 | 316 view positions; 479 exact reconciliation pairs, 28 residuals retained; two retrospective Italy comparisons against certified reference values; negative mutation rejected and rolled back |
| S09 | [SQL evidence](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json) · [TSV evidence](processed/tsv_recovery.json); parent documentation and registry aligned |

## Analytical limits

- Select one original dataset code per point-total series: 158 overlapping totals agree, not independent observations. Keep pool/station/point/power definitions separate.
- 28 inconsistent decompositions, fractional counts and missing positions remain explicit; exclude affected additive analyses until independently resolved. No imputation of absent values or inferred precision.
- Eurostat may use EAFO imputation; cross-provider comparisons are not proof of independent agreement. No pre-2019 national source history or verified first-publication dates. Not a forecasting-time availability guarantee.
- SQL evidence is owner-executed on disposable SQL Server, reviewed independently but not rerun on a second server. Cross-source values came from frozen certified Motus-E evidence, not a full simultaneous load. No permanent database deployment. Regional experimental statistics are outside this national scope.

**Additive regional scope:** [post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md), 596,808 new positions, 064 certified. The original national scope above remains unchanged.
