# B03C — four mobility scopes (2026-12-03)

**B03B certified; B03C staged, owner real SQL pending.** [B03B review](b03b_review_20261203.json) · [Runner](build_integrated_c.py).

| Dataset | Added analytical positions |
| --- | ---: |
| Electricity prices (household, non-household, components, historical annexes) | 927,768 |
| Motus-E charging | 1,849 |
| MIMIT public charging costs | 4,188 |
| Eurostat charging and regional transport | 601,078 |
| **Total** | **1,534,883** |

Additional native workbook cells 1,207; charging/report documents 256; source snapshots 357; source IDs 9. Expected total increment 1,536,712 physical rows; cumulative 6,113,542 physical rows, 18/31 selected primary datasets. No independent-sample interpretation.

Reuse exact B03B instance, cache and previous evidence. Frozen staging: 176 Git blobs / 22,807,378 bytes; eight cached Release assets verified against B01 receipts and SHA-256; no new dataset download. No DDL change. Original replay for all four scopes, compare certified exports and provenance, source-scoped typed SQL staging, exact readback twice and zero repeat inserts. Four independent transactions; roll back failing group; verify canonical schema, all earlier counts and joins and exact old shared-table row fingerprints before/after each group. Check source-specific views, vintage-bound Motus/EAFO/Ember annual comparisons, live MASE/electricity and MASE/charging cost joins. Final count census all 63 tables. Preserve successful groups, instance and volume on failure.

Reviewer: runner compilation and self-test pass; 176-file staging census and primary-key inventory match actual B01/B02 evidence; B03B evidence matches exact pinned digest; regional replay performed against available original archive, canonical manifest and column typing checked. Other full source replays and real SQL require owner environment. No claim of completed B03C, full baseline mobility replay, complete database, backup or independent restore. Prior evidence ZIP publication remains pending. Runner Git blob `b2d25584de6a7874f05093bb924f9cd3b99c7df9`, SHA-256 `fa237b56bd4f5f3a02c22afe44bcdb7c57a03705e500547129540dd04b2da1e3`.

## B03C R1 partial / R2 correction — 2026-12-03

[Evidence review](b03c_r1_review_20261203.json): Motus-E, MIMIT charging, Eurostat national/regional committed and exact readback twice with zero repeat inserts and reported CHECK violations; same instance, prior 63-table scope, schema and shared old-scope fingerprints preserved. 17/31 primary selected datasets, 5,185,762 physical rows. Electricity replay and table loads passed but its final MASE join raised SQL 468; transaction rolled back all 927,768 facts and six sources/six snapshots. R2 explicitly uses the existing binary collation on MASE.country_code at the comparison only, validates live collation metadata and binds the join before any load; no DDL/data edits. Reverify all four groups; three committed groups must have zero first and second inserts, then require 6,113,542 total rows. Local compilation/self-test (positive and negative metadata fixtures) PASS; real R2 SQL pending. No new download; preserve cache and instance. R2 runner blob `3ff5669714e1e763b10e0f3940587cbe238da761`.

## B03C certified — 2026-12-05

[Independent evidence review](b03c_review_20261205.json): B03C R2 actual SQL PASS on the same persistent instance. ZIP SHA/CRC and ten members verified; eight asset identities match B01; previous B03B counts, joins, schema, shared fingerprints and R1 input evidence reconciled. All four original replays, exact readbacks twice and 29 reported CHECK predicate evaluations PASS; all repeated inserts zero, and Motus-E, MIMIT charging and Eurostat first inserts on R2 also zero. Electricity 927,768 positions and 12 provenance rows added, actual binary-collation join 444 pairs. All 63 table counts equal expected, 6,113,542 physical rows, 18/31 originally selected primary datasets. 23 source IDs / 1,268 snapshots. Data/log allocated 2,760,704/3,678,208 KiB. No new release downloads or reviewer SQL rerun. B03D policy additive block, remaining mobility and MIMIT historical scopes, full baseline replay, B04–B06 and binary evidence publication remain open.
