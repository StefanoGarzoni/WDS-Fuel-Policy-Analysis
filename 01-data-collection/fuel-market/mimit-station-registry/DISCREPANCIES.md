# Discrepancy Register — mimit-station-registry

**Audit scope:** The original 2019-Q1 registry was profiled across all 90 days, and joined to the original price archive. Only this quarter has been audited; 46 other quarters remain. Original records were never altered.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REG-2019Q1-GEO | Original 2019-Q1 registry | Latitudine/Longitudine | **256** missing/invalid coordinate rows; **102** outside Italy bounding box | No replacements; retain raw coordinates and flag | [Source audit](processed/2019_Q1_price_registry_join.json) | Open data-quality issue |
| REG-2019Q1-ORPHAN | Source prices vs registry, same day | idImpianto + snapshot date | **2,160** price facts lack same-day registry (six station IDs each day) | LEFT JOIN preserves all prices; never use a future registry snapshot | [Exact-day QA](processed/2019_Q1_price_registry_join.json) | Open referential gap |
| REG-2019Q1-HISTORY | Daily registry snapshots | Bandiera, Gestore, coordinates | **338** brand changes, **355** manager changes, **142** coordinate changes between observations (counts of detected changes, not unique stations) | Keep date-specific metadata | [Original audit](processed/2019_Q1_price_registry_join.json) | Documented temporal changes |
| REG-2019Q1-KEYS | 90 original daily CSVs | idImpianto | 2,010,651 station-days; 22,976 distinct IDs; no same-day duplicates | Can model PK by source/date/station for this quarter | [Original schema](processed/2019_Q1_schema_profile.json) | Verified 2019 Q1 only |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.
