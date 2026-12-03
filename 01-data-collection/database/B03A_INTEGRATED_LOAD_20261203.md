# B03A — first integrated source-load candidate (2026-12-03)

**B01 retrieval and B02 full schema certified. B03A implementation staged, actual owner replay/load pending.** [B02 evidence review](b02_schema_review_20261203.json) · [Frozen source inventory](build_scope_20261203.json) · [Runner](build_integrated_a.py).

## First coherent load block

| Dataset | Expected physical fact/series rows | Destination |
| --- | ---: | --- |
| MASE monthly | 740 | fuel_prices |
| MASE weekly | 2,206 | fuel_prices |
| ECB FX | 7,141 | exchange_rates |
| EIA Brent | 9,132 | oil_market_prices |
| EU Oil Bulletin | 319,465 | eu_oil_bulletin_prices (288,711), eu_oil_bulletin_fx_references (30,754) |
| EIA crude + condensate (OPEC aggregate) | 118,049 | oil_production_series (522), oil_production (117,527) |
| UNSD refinery capacity | 4,045 | refinery_capacity |
| Eurostat oil stocks/imports | 3,771,237 | oil_supply_nonzero (2,938,609), oil_supply_zero_runs (832,628) |
| **Total** | **4,232,015** | 10 analytical/series tables |

Eight source registry rows, nine snapshot rows and 392 month calendar rows expected, counted separately (4,232,424 total physical rows). The Eurostat zero-run storage reconstructs 32,320,255 published numeric cells; missing observations are not filled. OPEC is the EIA-defined aggregate, not OPEC-published crude-only data. Other 23 primary datasets remain unloaded; do not query partial build as complete.

## Runner contract

- Require exact reviewed B02 evidence ZIP SHA-256 `257bee78c1b69519392d9fb6c94e11f8669109462d2e08178084ff33c304c6d2`, nested B01 evidence, frozen source commit and bare Git cache. Stage exact 103 source blobs (140,148,727 bytes) with both Git SHA-1 and prior B01 SHA-256; verify disk readback. No Release assets consumed by B03A and no download. Verify each Release payload before its later use.
- Create or resume an isolated SQL Server 2022 container with random build identity and labeled dedicated named volume, bound only to localhost. Pin image ID and server version to B02. Store non-secret instance identity in cache; generated SA password remains in Docker container environment, never printed in runner/evidence. Verify exact ID, volume, label, name, database and port before use. Do not remove container, volume or cache, including on partial results. A lock prevents concurrent B03A runs; do not remove a stale lock without confirming no process is active. No writes to existing user databases; initial creation exclusively in new container. SQL recovery SIMPLE selected for local build staging (not production availability). Require conservative 40 GiB free on cache volume; this is not capacity certification of entire build.
- Reuse canonical corrected initializer and exact 67-migration B02 plan. Compare real objects, columns, keys, FKs, FK columns, CHECKs and modules before and after source load against B02. Only three proven system-generated primary-key names can differ (actual is_system_named check and exact table/key-column semantics). Skip legacy per-source DDL installation after schema fingerprint check. Eight source adapters use original frozen loaders and verified normalizers; run source-to-normalized replay. Cross-platform gzip replay compares full decompressed bytes, not regenerated compressor headers; parsed QA JSON compared semantically, only generated MASE UTC and Eurostat path separators ignored.
- Apply each source twice with existing exact readback, verify first insert delta and second zero, preserve commits and diagnostics for resume; check source-wise and global counts and every raw snapshot path/hash, all other tables empty. Verify six integrated join/census checks: 668 MASE/ECB month pairs, 740 MASE/Brent month pairs, 6,642 Brent/ECB same-date pairs and 9,132 left-join rows, 2,122 MASE/Bulletin valid gross weekly pairs, 32,320,255 expanded Eurostat numeric cells. Record table/file storage size, source durations, source evidence and instance ID. This is an initial integrated subset gate, not B04 full certification, backup or restore. Re-run B03A only before expanding its scope.
- Python 3.11.9, pyodbc 5.5.0, openpyxl 3.1.5, xlrd 2.0.1 (same XLS reader version as Brent S09 CI); existing venv reused. Native exact runner blob `a1c906c1279794e379dee5b0e8d14d24c21277e0`, SHA-256 `f347866df5f93dd97281e5b71aa8d59dcad790dff97d066cc6e0dd1dad1063f4`. Reviewer compiled the exact source, ran helper self-test (insertion counters, gzip replay/corruption, generated PK semantics), validated actual B02 ZIP, checked 103-file/140,148,727-byte staging census and exercised binary Git fixture and mutation rejection. GitHub blob equals tested local source. No full-source replay or real SQL in reviewer environment. Owner run required.

## Subsequent blocks

B03B: implement CIF wholesale/margins and other mobility/policy adapters and shared-table regression, preserve source-vintage provenance and separate certified policy subset masks. MIMIT current and historical require partitioned load, measured storage/log pilot, no whole-table memory sets, verified archive members, exact corrections, binary label keys. With 207 GiB initial host free and 15.54 GiB Docker RAM, final capacity must be measured before loading approximately 481 million MIMIT facts/registry rows. B03 remains open until all selected sources are integrated. B04-B06 follow.

The current B03A owner invocation consumes the exact existing B02 evidence ZIP from Downloads. Its digest and independent review are versioned, but the complete binary evidence ZIP has not yet been published; retain it and archive it privately together with subsequent build evidence before claiming GitHub-only replay. B03A payloads themselves use only the verified Git cache.

## B03A R1 outcome / R2 correction — 2026-12-03

[Owner evidence review](b03a_r1_review_20261203.json): schema and exact source replay/load for both MASE sources PASS, 2,946 facts committed, both reimports zero. ECB stopped before load because frozen 2026-11-22 acquisition was incorrectly assessed against wall clock. R2 binds original certified hashes and acquisition date for ECB and Brent, keeps all original freshness/future-date/value/QA checks and preserves the 103-file frozen staging inventory. Standalone ECB parser also fixes the default clock only for its known immutable hash. No source data or DDL changed. Exact original parser verified by Git blob and eight synthetic regression cases PASS; corrected complete integrated runner compiled and self-test PASS. R2 continues independent sources after source-scoped failure only if canonical schema remains unchanged, records phase and traceback, and refuses integrated PASS if any source fails. Resume same persistent container and volume, preserve all successful facts. Real SQL R2 pending; no fresh Release download.

## B03A certified — 2026-12-03

[Independent review](b03a_review_20261203.json): R2 evidence ZIP CRC/SHA and all eight duplicate first-result JSONs match; nine snapshot path/hashes match original B01 Git audit; persistent instance identity unchanged from R1. Eight frozen raw replays and source loads PASS, 2,946 earlier facts plus 4,229,069 new facts/series, zero second inserts, 4,232,015 fact/series rows and 4,232,424 total physical rows. All six integrated join/census checks PASS; 32,320,255 Eurostat numeric cells reconstructed. B02 schema before/after equal. Data/log allocated 1,908,736/3,678,208 KiB; not a MIMIT capacity estimate. No new download; no reviewer rerun of SQL. B03A selected subset complete; B03B+ and B04–B06 open. Preserve the instance, named volume, cache and original evidence ZIPs; complete binary evidence publication pending.
