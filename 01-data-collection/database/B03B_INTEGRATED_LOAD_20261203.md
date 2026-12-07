# B03B — six-source integrated load candidate (2026-12-03)

B03A certified (eight sources); B03B candidate staged, actual owner execution pending. [B03A review](b03a_review_20261203.json) · [Runner](build_integrated_b.py) · [Build contract](BUILD_RESTORE.md).

| Dataset | New analytical rows/cells |
| --- | ---: |
| MIMIT daily prices and daily registry | 116,810 |
| Refined wholesale | 8,213 |
| Retail margins | 5,809 |
| Ember | 93,625 |
| EAFO | 17,737 |
| UNRAE | 65,720 |
| **Total** | **307,914** |

Add 10,879 separate UNRAE native tokens, 23,977 station dimension IDs, 728 report/document records, six source IDs and 902 source snapshots. Expected integrated analytical fact/series rows 4,539,929; all physical table rows 4,576,830 including 14 source IDs, 911 snapshots, calendar, documents, native tokens and dimensions. No claim of independent samples; vintages remain separate. 14/31 primary selected datasets only after a passing actual gate.

## Exact inputs and execution

Runner Git blob `e3359b071e3dd0620dad64591a7dd0cfe7722e5c`, SHA-256 `134e805b7fdfe7a42003db840d9b9e1e5f7bc65d5f05c59f4fe618b9464d21e5`. Reads the pinned B03A R2 runner, B02 and B03A evidence (exact ZIP digests), and the unchanged B01 cache. 403 Git files / 74,745,054 bytes, eight selected Release assets rehashed against frozen inventory/receipts, plus seven-part CIF reassembly rehashed. No new download. Stage uses raw Git bytes and verifies disk SHA-256. A shared lock, 20 GiB minimum host free-space guard, exact previous instance state and SQL identity/version check are mandatory. Never create a substitute database. No migrations, index changes or schema changes. Reuse existing container/volume even on partial outcome.

- Daily: original price and registry replay (including 115 source-literal pipe repairs), exact existing certified loader/readback twice, 92,833 same-day joins, no missing registries, zero repeated inserts including station dimension.
- CIF: replay all three printed-value extraction scripts from original base/recovery archives, compare decompressed CSVs and routed recovery rows. Register 202 source snapshots, insert only missing source keys using live typed staging. Exact all-field readbacks twice, unified 14,022 rows, 2,080 base groups / 1,042 base pairs, 6,566 unified groups / 36 conflicts and 2,348 recovery pairs, exact lineage. Load only one representation of recovery. No invented price conversions or conflict resolution.
- Ember/EAFO/UNRAE: reproduce new acquisition's nine export hashes, coordinate QA, and normalized Release bytes; use 40 previously certified baseline source/export pins and stage original archives (not full baseline raw-to-structured replay). Exact live SQL type staging and all-field readback twice with source-scoped snapshot queries, 698 snapshots; 12,667/952/468 view rows; 44 exact Italian monthly comparisons including four November, 61 fleet-date links, 188 real integrated MASE pairs per Ember vintage, 21 French AC native pairs. Retain all earlier limitations, blank values and native token distinction.
- Three groups can fail independently; no integrated PASS until all succeed. Shared-table provenance scoped, no updates/deletes in new CIF/C3 merge. CIF and C3 each use a transaction with rollback on error. Reconcile all 63 table counts, exact prior source registry/snapshot identities and six prior join censuses before/after; compare full canonical schema before/after. B03A fact content was already checked twice in B03A; this is count/provenance/join regression, not another full four-million-row readback. Capture table/log allocated space and exact diagnostics. Preserve successful groups and resume only against verified matching rows.

## Local verification and limitations

Compiled exact runner and self-test PASS; real B02/B03A evidence pins and 403-file/eight-asset census matched; mock source-scoped merge tested first insert, zero resume and mutation rejection. Replayed actual final-three acquired ZIP locally with exact frozen manifest, coordinate QA, normalized Release members and type conversion of all new rows against actual B02 column metadata. All 41 earlier joint SQL proof baseline pins (40 source/export plus MASE) match B01's Git audit. Actual CIF/daily raw replays, baseline mobility full replay and SQL execution require owner cache/instance; no reviewer real SQL B03B execution. The original binary B01/B02/B03A evidence still needs private repository retention. Remaining mobility/policy adapters and MIMIT historical partitioned capacity/load, B04–B06 open.

## B03B certified — 2026-12-03

[Independent evidence review](b03b_review_20261203.json): actual persistent instance PASS; ZIP SHA/CRC and all nine members verified; eight asset identities and 40 baseline export/source pins matched B01. All 63 table counts match expectation, prior nonzero analytical table counts, six joins and schema preserved, exact same instance. Six further sources integrated; 14/31 primary selected datasets, 4,539,929 analytical facts/series, 4,576,830 total physical rows, 10,879 distinct native UNRAE tokens. Zero second inserts; all reported typed checks zero. Daily and CIF original replay and latest mobility replay PASS. Mobility baseline full raw replay still pending. Data/log allocated 2,170,880/3,678,208 KiB. No new downloads or reviewer SQL rerun. B03C+ and B04–B06 open. Preserve instance, volume, cache and original evidence; binary evidence retention pending.
