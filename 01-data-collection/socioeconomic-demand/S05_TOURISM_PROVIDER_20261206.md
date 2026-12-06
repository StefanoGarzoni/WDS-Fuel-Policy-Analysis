# Tourism — bounded ISTAT/Eurostat provider reconciliation (2026-12-06)

**Status:** S05 bounded comparison PASS, no automatic source merge, SQL Server NOT_RUN. The prior ISTAT native normalization commit e3e4e9cf6be9bd18c0f2458570454ef319230f55 was verified on the remote branch after an interrupted chat. Full native data, snapshots, attributes and source bindings retained.

## Reviewed scope
Actual DSD metadata for ISTAT DCSC_TUR (4985a352121cd74b7c00caa8b2af6d7a5e8c81558114d0506f247b937aeefcdf) and Eurostat arrivals/nights (70ff440f2ec6ec16d8af207497fe06470b18522987d30c047e6346eabc71cab7 / 9ace662242792d71885f9f93542bc33a3ca0fe4ab70237b1cee34bafaf0221a3) inspected directly. ISTAT AR/NI labels arrivals/nights spent, unadjusted N, FREQ=M, national IT, all accommodation/locality/coastal/urbanization and total size. Eurostat monthly NR (number) IT. Mapping candidate only for residence DOM→IT, FOR→WRL_X_ITA, TOTAL→WORLD and activity I551→551, I551-I553→551_553. Code labels support hotels and similar accommodation; combined hotels, short-stay and camping activities. No inferred mapping for remaining activity or accommodation codes; national/regional provider-vintage overlap is separately documented. Neither label agreement nor numeric equality proves identical underlying methodology for all years.

## Actual comparison
Two full runs of [compare_tourism_providers.py](compare_tourism_providers.py) (Git blob 51a0bc983a0e6b930849ecdf80c8414a2a1f8083, SHA-256 40433924c156cd9d5cca65b7ccb577dc504741de6ada69d7f9ad2cdf5430b5e1) produced byte-identical CSV and [QA](tourism_provider_qa.json). Exact CSV serialized row readback, self-test PASS (zero, equal/different counts, missing, fractional count rejection). Input export SHA pins are in runner/report; reproduce these exports from previous pinned raw originals. CSV retains exact ISTAT value, series/observation attributes, Eurostat raw cell, original TSV row and axis ordinal; ISTAT native key plus normalized source binding resolves physical XML provenance. No CSV rows inserted as new facts.

| Scope | Pairs | Equal numeric | Different numeric | Missing either |
| --- | ---: | ---: | ---: | ---: |
| 2019–2025 | 1008 | 1008 | 0 | 0 |
| Other periods | 4284 | 2787 | 585 | 912 |
| Total | 5292 | 3795 | 585 | 912 |

12 matched native series: 2 measures x 3 residence scopes x 2 activity scopes, 441 months each from 1990-01 to 2026-09. Every selected ISTAT key matches a Eurostat matrix position (which may be missing). Equality tested exactly as integer counts, not rounded/tolerance equality; source flags and native attributes are retained and not equated. Each of the 12 study series has 84 equal numeric values. Different values outside the study window remain distinct; no blanket priority or fill of missing. 

Candidate analytical selection: for those exact study keys only, expose ISTAT as primary for Italy national analysis and Eurostat as corroborating evidence, not an additional additive value. For international comparisons use homogeneous Eurostat flow/units/classifications; do not aggregate both providers, total with residence components, or hotels with the combined activity scope. The 2025 methodological discontinuity remains, even if both providers report the same value. Other periods/provider variants retain independent provenance; explicit authority decision for wider scope pending. No new S09.

Replay after previous normalization:
```sh
python compare_tourism_providers.py --self-test
python compare_tourism_providers.py --istat native_istat/tourism.jsonl.gz --matrices native_matrices --out provider_review
```
CSV SHA-256 0d12822941fd2762a9930beba9c391a97e33bd7642fa8df1e54eb900634fe770; QA SHA-256 80c42f781bb6c2167f5a1fa4eb5a7d06d67edefd02d5834e67b85de9919b0b04. Export hashes pinned to tested runtime; if a different gzip implementation yields different compressed bytes, verify semantic fingerprints and document a new replay pin instead of silently bypassing checks.

## Integration
Historical tourism workbooks, traffic quantitative document extraction, other cross-category/provider scopes, final physical SQL, evidence publication and source rights disposition remain pending. Main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431; no main edits or numbered DDL, isolated MASE 069 reconciliation pending. Category 4 1/7 S09.