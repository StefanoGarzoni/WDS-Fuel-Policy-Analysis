# Candidate physical summary schema (OPT02)

[SQL candidate](schema/082_mimit_aggregations_candidate.sql) is additive and separate from the frozen Phase 1 migrations. Not yet applied. Summary grain: period_start, province_state/source, exact fuel_label, family, unit, self/served, and source brand for weekly; group_sha256 is a stable key to be specified with final loader after label mapping gate. The source labels remain immutable; historically valid region/province and brand mapping is an additional audited layer.

| Field | Meaning |
| --- | --- |
| observation_count | All canonical price observations assigned to the group |
| eligible_count / anomaly_count | Disjoint default population and low-price flagged rows |
| matched_count | Exact-day registry matches, even if province missing |
| station_count / eligible_station_count | Distinct reporting station IDs on corresponding population |
| days_covered / eligible_days | Distinct actual observation days, no imputation |
| raw_sum_milli / raw_square_sum | Exact raw integer moments, including anomalies |
| eligible_sum_milli / eligible_square_sum | Exact eligible integer moments |
| min/max/p25/median/p75_milli | Eligible distribution, NULL for empty population |
| province_state | MATCHED, MISSING (registry found, province missing), UNMATCHED |
| aggregation_run / input / quality | Build version, frozen sources, verified quarter receipts and reconciliation metrics |

Mean EUR per unit = eligible_sum_milli / (1000 * eligible_count). Population SD in EUR per unit = sqrt(max(0, eligible_square_sum/eligible_count - (eligible_sum_milli/eligible_count)^2))/1000 using sufficient decimal precision. Unknown unit groups are not comparable to classified EUR/L or EUR/KG groups. Exact quantiles and counts cannot be combined from summaries by averaging. Expected available days and historical code mappings are finalization responsibilities.

## HICP packed series

One source-native series per row, original row ordinal and native dimension key, geography, numeric and missing position counts, exact compressed runs `[length, raw_token, projected_text_or_null]`, payload hash; time-axis native strings and source snapshot bindings separate. The original matrix fingerprint and every source position must reconstruct exactly before activation. SQL 083 candidate not applied.
