# Eurostat annual charging infrastructure

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready (frozen national source scope).** [Certificate](CERTIFICATION.md). Frozen national JSON-stat scope, acquired 2026-11-29.

## Scope

[road_if_rchev](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev) · [road_if_rchevpow](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchevpow) · [Methodology](https://ec.europa.eu/eurostat/cache/metadata/en/road_if_esms.htm) · [Reuse terms](https://ec.europa.eu/eurostat/help/copyright-notice).

| Original table | Geography codes | Positions | Numeric | No value |
| --- | ---: | ---: | ---: | ---: |
| `road_if_rchev` | 35 | 1,960 | 486 | 1,474 |
| `road_if_rchevpow` | 33 | 2,310 | 1,181 | 1,129 |

Annual end-of-year stock, 2019–2025; source collection began in 2019. Dataset-level updates 2026-10-28 and 2026-10-27, not first-publication dates for individual years. All original dimensions, codes, labels, sparse positions and flags preserved. Pools, stations, points, power and current classes remain distinct. Missing positions include non-applicable combinations, not zeros. Italy point totals available only in 2024–2025. No cross-provider backfill.

## Artifacts and replay

- [Original JSON-stat totals](raw/road_if_rchev.json), [power classes](raw/road_if_rchevpow.json), [acquisition manifest](raw/acquisition_manifest.json). Source archive (including original methodology, copyright notice and acquisition script) retained locally: `WDS_EUROSTAT_CHARGING_20261129_160149_224567.zip`, SHA-256 `cea438963b66bf98f033bcccdf66098f83b36b0f6dd73e18196a3c662cb4b6b1`.
- [Normalizer](normalize_eurostat.py), [all positions](processed/eurostat_charging_all.csv), [QA](processed/source_quality.json), [reconciliation](processed/reconciliation.json), [candidate manifest](processed/sql_candidate_manifest.json).
- [Discrepancies](DISCREPANCIES.md), [optional TSV recovery](recover_tsv.py), [SQL runner](run_eurostat_sql_local.py), [DDL 042](../../database/schema/042_eurostat_charging.sql).

Run `python normalize_eurostat.py` from this directory. Full SQL replay uses the original ZIP, canonical schema directory and certified Motus-E SQL evidence as explicit arguments; see runner `--help`. No permanent database. The initial TSV requests failed HTTP 400; both alternate official compressed TSVs were subsequently acquired and independently reconciled with the frozen JSON-stat (488 + 1,181 numeric/flagged keys, zero differences). [TSV totals](raw/recovery/road_if_rchev.tsv.gz) · [TSV power classes](raw/recovery/road_if_rchevpow.tsv.gz) · [Recovery evidence](processed/tsv_recovery.json). JSON-stat remains the canonical SQL input. [SQL evidence](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json).

## SQL and analytical use

Source ID `ELECTRIC_MOBILITY__EUROSTAT_CHARGING`; `wds.eurostat_charging_observations` links to `wds.source_snapshots` and retains full native keys, flat index, original token, flag and nullable DECIMAL(38,12). Existing EAFO/Motus tables are unchanged because their physical-document schema cannot represent flagged missing cells natively. `wds.v_eurostat_charging_annual_points` exposes both source tables without aggregation or deduplication across tables; select one dataset code per series. Dataset-level publication timestamp remains in raw JSON; `published_at` is NULL to avoid implying first availability. SQL test compares the two Eurostat cubes and joins two Italian years against certified Motus-E/EAFO/Ember comparison values (temporary reference table, not a full multi-source load).

Source: Eurostat, acquired 2026-11-29. Normalized data and QA are project transformations, not official Eurostat outputs; Eurostat is not responsible for transformations. Original source files unchanged. Regional experimental statistics and other providers are different scopes; no claims of their coverage or equivalence.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 2/2 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.
Historical staging wrapper: [archived code](replay/history/run_handoff.ps1), retained for audit only; do not run on current main.

**Post-S09 P01–P04:** [coverage audit and consolidated acquisition](gap-recovery/POST_S09_REVIEW_20261202.md). 4,270 physical positions, no duplicates; 19/28 focus country-year point totals. Target one national refresh and regional charging/stock complementary sources; no national backfill or new S09 yet.

**Post-S09 P05 candidate:** [regional recovery](gap-recovery/REGIONAL_CANDIDATE_20261202.md). National refresh unchanged; five original regional cubes, 596,808 physical cells / 322,790 numeric; two deterministic replays and independent reverse-index verification PASS. Candidate real SQL and private archive publication pending; 042 unchanged.

**Post-S09 P07 closed (selected scope):** [certificate](gap-recovery/CERTIFICATION_POST_S09.md). 596,808 regional positions (322,790 numeric), 601,078 total national + regional; 7 snapshots, additive 064, exact SQL readback twice and zero repeat inserts. [Release manifest](gap-recovery/regional_20261202/release_manifest.json), [runner](gap-recovery/regional_20261202/run_regional_sql.py); national baseline unchanged. Use GitHub assets, not local cache, for replay. Integrated build pending.
