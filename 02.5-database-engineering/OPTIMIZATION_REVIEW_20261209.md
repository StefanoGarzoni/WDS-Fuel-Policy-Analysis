# Analytical scope optimization — 2026-12-09

Decision: use only the fixed PC for construction. Preserve Full candidate and pre-history checkpoint; no laptop/server dependency. Reuse fixed cache and verified normalized files where available. Prior DB02 stopped voluntarily with 11 completed quarters (101,558,899 historical rows), 2017Q3 partial; no final Full certification. Do not delete the live volume or its cache.

## Dataset review

| Scope | Decision | Rationale |
| --- | --- | --- |
| MIMIT historic price + registry | Aggregate as previously defined | 480,544,944 facts; only station grain lost from default SQL |
| HICP five native flows | Lossless packed series, retain exact native coordinates, token strings, flags, projected values and missing runs | 40,810,752 numeric + 25,432,592 missing positions; 182,712 series. Avoid expanding each monthly position during SQL loading; query-time filtered expansion. No country, date, product, rate or base exclusion. |
| ACI | Preserve existing certified B03E2 checkpoint | Already integrated; source matrices contain useful distinct denominators and overlapping nonadditive vintages. Avoid destructive reaggregation. |
| Oil imports/stocks | Preserve existing run encoding and revision overlay | Zero runs already losslessly compressed; C4 reuses C1. |
| Other Eurostat/ISTAT, consumption, charging, policy, events | Keep certified grains | Smaller or already integrated; avoid conflating incompatible statistical series or policy windows. |

HICP packed storage is a physical representation change, not a scientific aggregation. The Full profile retains original 080 tables; Analytical may use a separate packed HICP representation and exact filtered expansion, with explicit capability metadata. Do not mark the 080 FULL scopes complete if they are not populated. New 083 schema candidate is not yet applied. Verify all five packed exports against frozen native matrix fingerprints and compare filtered SQL results to source reference before activation. Preserve the 44 selected all-items series (3,696 positions), exact missing tokens and the certified 1,848 Italy price-value matches. No averaging of index bases, rates, units or overlapping classifications. All Phase 2 analyses remain available at their intended scope; MIMIT station-level analyses need Full or certified targeted extract.

## Expected physical impact

HICP: 182,712 series payload rows plus five scope records and 1,775 axis positions (actual per-scope axis lengths recorded); native numeric/missing positions remain exactly reconstructible. This is not a measured SQL size or runtime estimate; existing 080 already encodes missing runs, so do not equate 66.2M positions with 66.2M old physical rows. The new packer validates and reproduces all 66.2M native positions before SQL load. Actual SQL bulk import, filtered expansion, exact payload readback and query benchmarks pending. Current MIMIT pilot is unchanged: it already processes source labels losslessly at the planned aggregate grains.

## Execution order

1. Fixed-PC MIMIT 2019Q1 benchmark; use B03F0 work gzip pair if present and exact pins match, otherwise reuse B01 cached original archives. No change to existing SQL instance.
2. HICP packed-file pilot from exact C4 structured asset; fixture and complete five-flow readback. Gate SQL loader/compatibility before persistence.
3. Measured capacity gate, restore pre-history checkpoint under independent database identity, integrate C4/C5 (packed HICP only in Analytical), load certified MIMIT aggregates. Sequential bounded workloads on one machine. Final cross-quarter weeks, historical territory and brand mapping, exact SQL readbacks, backup and actual clean restore still required.

No new runtime estimates claimed until measured MIMIT/HICP pilots. Previous 12–24 h fixed-PC analytical estimate remains a provisional planning range, not a guarantee. Source certification preserved unchanged.
