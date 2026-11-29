# Eurostat annual charging infrastructure

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S06 candidate — real SQL verification and final S09 review pending.** Frozen national JSON-stat scope, acquired 2026-11-29.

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

Run `python normalize_eurostat.py` from this directory. Full SQL replay uses the original ZIP, canonical schema directory and certified Motus-E SQL evidence as explicit arguments; see runner `--help`. No permanent database. The initial TSV requests failed HTTP 400; unfiltered JSON-stat is the canonical frozen source. Alternate TSV retrieval is separately recorded and never changes the frozen input.

## SQL and analytical use

Source ID `ELECTRIC_MOBILITY__EUROSTAT_CHARGING`; `wds.eurostat_charging_observations` links to `wds.source_snapshots` and retains full native keys, flat index, original token, flag and nullable DECIMAL(38,12). Existing EAFO/Motus tables are unchanged because their physical-document schema cannot represent flagged missing cells natively. `wds.v_eurostat_charging_annual_points` exposes both source tables without aggregation or deduplication across tables; select one dataset code per series. Dataset-level publication timestamp remains in raw JSON; `published_at` is NULL to avoid implying first availability. SQL test compares the two Eurostat cubes and joins two Italian years against certified Motus-E/EAFO/Ember comparison values (temporary reference table, not a full multi-source load).

Source: Eurostat, acquired 2026-11-29. Normalized data and QA are project transformations, not official Eurostat outputs; Eurostat is not responsible for transformations. Original source files unchanged. Regional experimental statistics and other providers are different scopes; no claims of their coverage or equivalence.
