# MIMIT aggregation methodology — proposed contract

## Input and scope

Read all 47 price and registry original quarter pairs, verified by manifest SHA-256, with certified normalization and exception ledgers. Reuse exact cached normalized artifacts where available. Dates are source 08:00 snapshots, not communication timestamps. Preserve 2015–2026 Q3 certified vintage; 2019–2025 is core study window, not a retention filter. Same-day LEFT JOIN by station ID and snapshot date using canonical registry identity; unmatched geography and brand are explicit unknown, not dropped.

Use historically valid province codes and documented territory mappings. Retain original fuel labels through normalization; only combine labels with validated comparable family/unit definitions. Unknown or unvalidated commercial labels (98,394,059 certified rows lack a validated family/unit mapping) must remain separately identifiable in non-comparable groups, with QA; never pool unknown units or force a five-family mapping. Self and served stay separate. Preserve anomalies and document the population used by default statistics; excluded/flagged counts and alternative raw-inclusive totals remain traceable.

## Persisted fields

For each unique grouping key:

| Field group | Content |
| --- | --- |
| Keys | Period start/end, historical province code, region linkage, fuel label/group, price unit, self/served; brand for weekly; mapping and aggregation versions |
| Additive statistics | Valid-price observation count, exact decimal sum, sum of squares or numerically stable mergeable variance state |
| Distribution | Mean, median, min/max, population standard deviation (explicit convention), p25/p75 (specified quantile algorithm) |
| Coverage | Distinct reporting stations, days covered, expected/available days, matched/unmatched registry observations, flagged anomalies, excluded reasons/counts |
| Provenance | Aggregation run ID, source snapshot and input asset references via lineage, source period, transformation version |

Mean = sum of eligible price observations / eligible observation count. If reporting equal-day means, publish a separate statistic with defined denominator. Neither represents volume-weighted consumer prices (station sales volumes absent). Do not average daily/weekly medians or sum distinct counts. Use exact quantiles and distinct IDs at each final grain, retaining sufficient partition-level state. Weekly ISO Monday boundaries can cross quarters; calendar month aggregates use correct daily dates, not simple averages of weekly means. Regional/national means can use additive statistics when weights and population match; regional quantiles/distinct counts require sufficient underlying state or separately computed summaries.

## Distribution and validation

Partition by quarter, process independent raw pairs locally, materialize compressed Parquet outputs/intermediates and exact lineage receipts. Cross-quarter boundary weeks require merge of sufficient states/observations before final summary. Gate totals: original canonical count = eligible + excluded/flagged-as-excluded with disjoint categories; match and unmatched reconcile; compare sums, counts, quantiles and distinct stations to exact reference for fixtures and real pilot. Verify repeat-zero, restart after partial failure, duplicates, unknown classification and unit, missing dates, territorial changes and ISO/year boundaries. Publish only checksum-pinned accepted outputs. No silent imputation.

Cardinality estimates (about 4.6M daily and 0.15M monthly without brand, weekly brand variable) are simplified five-family grids, not measured output bounds: additional unmapped commercial labels and real geographic/brand coverage may change them. Benchmark determines actual volumes.

## OPT03 pilot representation

Use source province and brand labels exactly as delivered (not an asserted harmonized historical geography). The three candidate tables retain every original fuel label, even where classified, and keep the family and unit separately. Prices are represented as integer milli-units; unknown units remain separate. Default eligible population excludes low-price flagged observations, with raw counts and exact raw sums/squares preserved. Quantiles use continuous linear interpolation (type 7) of integer milli-prices; p25/p50/p75 have exact quarter-milli resolution stored in decimal(20,2). Mean and population variance are derived from exact integer moments; no floating-point price sum. Source label harmonization, explicit region mappings and final stable grouping-key hash serialization still need validation. The pilot exports weekly previews and exact boundary rows, not globally finalized weekly output.
