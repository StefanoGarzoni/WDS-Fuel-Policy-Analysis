# Category 4 — full batched SQL owner gate review (2026-12-06)

**PASS: full sequential native coverage, not cumulative database or S09 certification.** Owner evidence WDS_CAT4_NATIVE_BATCHED_20261206-152137-684660_EVIDENCE.zip (12660 bytes), SHA256 08792e9aaebbaaf597777f2566f3e44ce69694cfc1ebe55ee8b4b29f5519a41d. Original ZIP supplied by owner, independently inspected; publication of original bytes pending. CRC, exact inventory, all seven output hashes and sizes verified. Matrix QA SHA256 9cbbab1cd2b1b8821daa637a0f8faaaf9ca08087bee77ca2765afe9a14ab27a6; SQL report SHA256 ad7d71d168ac2dd82cafcc44bf2895ba64a33f6d275434c21c1fb72eb8fa990d. Runner SHA256 466444e507c00c724c5f3dbf7f41a699e0f912761e66165d7841dba1cf3e814e, commit 2ecd03c51843f377e95626534e7aeae64617d540. All eight gates PASS. Owner SQL Server 16.0.4325.4, image sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f; real SQL not independently rerun.

| Measure | Verified |
| --- | ---: |
| Flows / batches | 11 / 35 |
| Series | 364572 |
| Numeric positions | 42615214 |
| Missing positions | 27302508 |
| Missing runs | 405782 |
| Total physical positions | 69917722 |
| Unprojectable DECIMAL(38,12) | 0 |
| Study diagnostic numeric count | 1491585 |
| Max allocated data/log MiB | 128 / 320 |
| Max combined allocated MiB | 448 |
| Lowest recorded host free bytes | 18731122688 |
| Total measured load seconds | 1671.854 |
| Total measured two-readback seconds | 818.013 |

Independent report review: exact per-flow frozen matrix digest equals both SQL reconstruction digests, contiguous original row ranges from 2 through final original row, each batch count equals series times axis length, <=2500000 positions, all batch counts sum to full flow counts, every batch double-readback true, host and Docker free-space measurements above guard. No unprojectable values. Diagnostic study counts are native period/geo filters, not harmonized analytical facts. Allocated pages exclude other Docker/SQL overhead, sampled free-space measurements not continuous. SQL runtime totals exclude partitioning, normalization and cleanup.

Accept split numeric/missing layout as tested physical candidate. Do not repeat this expensive replay without a material schema or input change. Retain all original values and native axes. Definitive canonical registry bindings, semantic selections, persistent idempotent and rollback tests, and simultaneous coexistence with other categories remain required. Next grouped owner gate: ISTAT 19 scopes and selected historical/traffic/oil exports, rights-filtered archive publication and canonical loader design. Category 4 remains 1/7 S09.

[Remaining native owner gate](S06_REMAINING_NATIVE_GATE_20261206.md): ISTAT sequential native SQL and four selected export replays staged; local self-test PASS, real SQL pending. No new S09.
