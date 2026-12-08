# B03F1 — first persistent MIMIT historical quarter (2026-12-08)

**Candidate; owner SQL pending.** [B03F0 measured capacity review](b03f0_review_20261208.json) · [B03E2](b03e2_review_20261205.json) · [Runner](build_integrated_f1.py).

## Scope

Only 2019Q1, the 90-day pair already replayed in the B03F0 pilot: 8,398,152 price facts and 2,010,651 registry facts, two historical source IDs and two original quarter snapshots. The global station dimension is a union, not the sum of daily IDs. Expected persistent physical count = 24,157,335 + genuinely new station IDs (13,748,528 + 10,408,803 + 4). Both historical datasets remain incomplete (1/47 pairs after success); 29/31 frozen primary datasets remains the completed-dataset count.

## Write contract

- Pin actual B03E2 and B03F0 evidence, B01 source tree and both original cached assets. Reuse SHA-verified normalized and anomaly outputs in the B03F0 work folder, re-spool from these exports; no download or redundant full normalization. Retain the original B03F0 folder.
- Same persistent instance, SQL version, SIMPLE recovery, all 64 table counts and logical schema. Fingerprint preexisting non-historical price, registry, source and snapshot rows; preserve the exact earlier station-ID set. Non-touched tables checked by census and schema, not a new whole-database field fingerprint.
- Create a new B03E2 COPY_ONLY checksum/compressed backup, VERIFYONLY, host copy with equal SHA-256, durable marker. Never delete existing checkpoints, original sources, or volume. No actual restore claimed.
- Rebuild only the two existing small station fact tables' existing indexes with PAGE before new history. Verify six PAGE indexes and prior content. No logical DDL, no index drop or aggregation. SQL indexes on inserts may have a different compression ratio from a full rebuild; measure, not assume.
- Each day: bounded source read, add only missing dimension station IDs, insert both source facts in one transaction, field-by-field exact readback, verify temporal LEFT JOIN including unmatched prices, then commit. Repeat all 90 days through the already-present exact readback path, zero insertions. On interruption, a retry verifies only complete atomic days; refuses partial/inconsistent day, other quarter, changed provenance or station set. Earlier committed days remain; do not delete/restart the database.
- Require 100 GiB host free before spool and before any SQL write, 90 GiB before checkpoint and 80 GiB continuing headroom on host/cache/output and Docker filesystem. These are conservative gates for the first quarter, not proof of full-history capacity. Record actual allocated and reserved bytes every five days and final estimated history size, relative to durable compressed pre-history measurement. Keep evidence and original pilot; remove only fresh reproducible spool after PASS.
- All 90 days, 2,160 unmatched price facts, expected global census, unchanged earlier shared facts/schema and trusted constraints required. B03F1 is not authorization for the remaining 46 pairs.

`python build_integrated_f1.py --repo <repo> --cache <cache> --b02 <B02 evidence> --b03e2 <B03E2 evidence> --b03f0 <original pilot evidence path> --out <new folder>`

Runner blob `ec7c6c6580ddfbd1bb1d909e21ba4edfbfacf7cf`, commit `23fed00c74ba057ba1fcf7178bd1cef382204c58`. New orchestration statically reviewed against tested B03F0/source helpers; full compile, self-test and actual persistent SQL remain owner gates. Later categories, B04–B06, original replay residuals and final evidence publication remain open.
