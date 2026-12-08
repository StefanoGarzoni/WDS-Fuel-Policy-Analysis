# Historical MIMIT — exact reconstruction and integration handoff

Status: 47/47 price and 47/47 registry original/normalized expected-pin bindings reconciled against the source S06/S09 ledgers, archived B01 actual byte readback and subsequent release metadata. See [machine-readable quarterly pins](M4_MIMIT_REPLAY_PINS_20261208.json). This audit does not repeat 94 large downloads or claim a new full normalization/SQL run.

## Reconstruct normalized inputs from a clean checkout

Requirements: Python 3.11 (match the certified runtime where exact compressed hashes depend on zlib version), Git, authenticated GitHub CLI with access to the private repository; enough free space for one original archive pair and its derived gzip files. Use the pinned code in the quarterly manifest, not the earlier study-subset price parser. No third-party Python dependencies in the five normalization modules. Verify every code blob with git rev-parse <ref>:<path>; use the checkout of the pinned revision or verify actual file bytes against the pinned Git object (account for checkout line-ending conversion without changing code).

From the repository root, for each selected quarter, take the asset name, release tag, asset ID, byte length and SHA-256 from the machine-readable index. Download into a new external work/cache directory via authenticated gh release download <tag> --repo StefanoGarzoni/WDS-Fuel-Policy-Analysis --pattern <exact-name> --dir <cache>. Existing files are reusable only on exact SHA-256 and length match. Fail closed on missing assets or mismatched bytes. Do not fetch a mutable upstream replacement.

For the price archive use the all-fuel normalizer:
```
python -B 01-data-collection/fuel-market/mimit-station-prices/normalize_full_original_price_quarter.py --archive <price.tar.gz> --expected-sha256 <price-raw-sha256> --out-csv <price.csv.gz> --qa <price-qa.json> --exceptions <price-exceptions.jsonl.gz>
```

For the registry archive:
```
python -B 01-data-collection/fuel-market/mimit-station-registry/normalize_registry_quarter.py --archive <registry.tar.gz> --expected-sha256 <registry-raw-sha256> --out-csv <registry.csv.gz> --qa <registry-qa.json> --quarantine <registry-anomalies.jsonl.gz>
```

Verify actual SHA-256 of both CSV gzip files against normalized_sha256, price exception gzip against exception_ledger_sha256, and source/normalized/duplicate/quarantine counts against the selected quarter record. Check registry reconstruction count and retain its anomaly ledger with newly measured SHA-256; the aggregate registry certificate gives a historical QA pin, not an anomaly-ledger pin. The QA file itself is not a stable checksum across changed filenames/runtime. An unexplained gzip mismatch is a failed pin, not permission to accept changed bytes. Preserve the outputs and record Python/zlib versions; use the known matching runtime or establish independently verified exact logical equivalence before approving any replacement representation.

The full original 2015Q1–2026Q3 scope is 385,935,154 price facts + 94,609,790 registry station-day facts; 196 price quarantines, 3 identical price duplicates, 855 registry duplicates, 30,008 registry width reconstructions. Do not add distinct station dimension IDs to these expected fact totals or sum quarter-distinct station IDs. Keep 2026-11-22 current-day dataset separate.

## Persistent receiving-team contract

The receiving database workstream owns SQL execution, space measurement, resumability and final validation. Apply shared DDL 001/007/008/009/024/025 within full numbered sequence (not a fresh scratch database for each source). Register the two source IDs and exact quarterly source hashes; load the union of station IDs, then bounded daily registry and price facts in the tested order. Preserve original commercial labels, unknown family/unit NULL, exact original timestamp precision and unmatched same-day prices; no forward/backfill of geography. Validate natural keys, source/day-scoped field readback, repeat-zero, rollback and source provenance. Do not run destructive owner test main functions on the integrated database.

Main's separate [B03F0 capacity review](../database/b03f0_review_20261208.json) has already proved one actual 2019Q1 replay with 8,398,152 prices, 2,010,651 registry rows and 2,160 unmatched price facts, and [B03F1](../database/B03F1_INTEGRATED_LOAD_20261208.md) implements a guarded first persistent quarter. Preserve that work and its evidence. B03F1 is not a universal all-quarter importer or a final capacity proof. Its reuse of already verified normalized pilot outputs is an optimization, not a local-cache prerequisite for the final build.

## Distribution

All 94 original TARs are retained in private GitHub Releases (7,455,296,144 compressed bytes); historical normalized bulk files are deterministic reconstructible outputs, not all committed or stored as release assets. This is explicitly a reconstruction route, not a promise of direct download of every normalized gzip. No new schema, facts or certification scope. A full repeated normalization merely for this audit would duplicate source certification and receiving-team work.
