# B03E2 — ACI stock and turnover streaming import (2026-12-05)

**B03E2 certified on the owner persistent instance (2026-12-05). Do not rerun this load.** [Runner](build_integrated_e2.py) · [B03E1 evidence review](b03e1_review_20261205.json) · [Build/restore contract](BUILD_RESTORE.md).

| Physical grain | Additions |
| --- | ---: |
| Source IDs / source snapshots | 4 / 112 |
| Stock snapshot metadata / sheets | 63 / 3,969 |
| Stock source rows / matrix rows | 4,194,257 / 3,135,931 |
| Typed stock facts | 30,485 |
| Turnover source rows / typed facts | 28,197 / 93,031 |
| **Total** | **7,486,049** |

Expected cumulative persistent census: **13,748,528 physical rows; 64 tables; 68 migrations; 44 source IDs; 1,885 snapshots; 29/31 frozen primary datasets.** Native rows, matrix rows and typed facts overlap scientifically and must not be summed as observations.

## Preflight and write protocol

- Exact B02, B03D and B03E1 evidence pins; same container/volume/database, SQL version and 64-table schema; SIMPLE recovery required.
- Stage ACI and original Ember comparator from the verified B01 Git tree; verify seven used private Release assets (three stock, four turnover). Seven historical delivery-part duplicates are not needed for this load; original B01 verification remains valid. No new source or Release downloads.
- Five stock exports checked against frozen compressed/original hashes; three turnover exports checked against exact decoded CSV pins; validate turnover handoff members, original ZIP CRC and 112 snapshot SHA-256 identities against actual original ZIP members. Preserve native coordinates, null semantics and stock/turnover source separation. Use certified frozen exports, not a fresh full extraction from workbooks. ACI full raw extraction replay remains open; prior stock and turnover source-level gates remain valid.
- Size two large CSVs by streaming; conservative preflight requires at least max(30 GiB, eight times decoded CSV bytes + 12 GiB) on cache/output and Docker storage, with 10 GiB minimum headroom checked throughout. This is a conservative heuristic, not a formal upper bound. No decompressed multi-million-row files written. Record measured daily station table footprint for B03F sizing.
- Before first SQL insertion, COPY_ONLY/CHECKSUM/COMPRESSION backup of B03E1; RESTORE VERIFYONLY; identical server and host copies; durable cache marker. On restart require the same verified checkpoint and exact earlier/partial census. Do not retry on a modified previous scope.
- Bounded OPENJSON batches of 2,000 records, transaction per batch, duplicate batch key rejection, typed SQL staging, binary all-string comparisons for every expected row, two passes and zero second inserts. Source-scoped shared registry and snapshot tables; dedicated ACI tables compared in full. Earlier successful batches can remain committed if a later batch fails. A rerun reprocesses and verifies all frozen input rows (not a blind skip). No update/delete, DDL, shrink, or removal of the persistent volume.
- SQL checks: 26,801,148 source-cell and 15,576,021 matrix-cell positions, payloads, lineage, 24 national stock totals, ten historical overlaps, seven real integrated Ember stock/flow pairs, 294,195 turnover native cells, 82,806 workbook row locators, 92,777 clean turnover facts, 10,225 Auto-Trend facts, 25 complete 322-month series and 725 annual reconciliations. Full exact field readback at both passes. Preserve prior source/snapshot content, policy fingerprints and IEA content. Prior dataset-level negative mutation and 27 stock-flow-pair gates remain source certification evidence, not claimed as newly rerun here.
- Evidence ZIP records checkpoint, inputs, lineage, capacity, prior/final counts, table progress, checks, instance and errors. If partial, preserve all state for review before retry.

## Run

`python build_integrated_e2.py --repo <repo> --cache <cache> --b02 <B02 ZIP> --b03d <B03D ZIP> --b03e1 <B03E1 ZIP> --out <fresh folder>`

Runner blob `af988209284764897f38b6e77f700db4cb5705f0` at commit `9178f01bf55142bf3ba3a0c9e8d32b54d54d3c26`. Exact 10,160-byte extracted subset (FNV-1a 32-bit bccbbe80) of the runner's streaming, archive and self-test code passed local Python compilation and fixtures, including positive resume and altered-existing-row rejection. Full runner compile and self-test, actual binary preflight and persistent SQL remain owner gates. No SQL or deployment claimed here.

## Certified result

[Independent evidence review](b03e2_review_20261205.json): 10-member evidence ZIP SHA/CRC and cross-archive B03D/B03E1 identities verified; 7,486,049 additions, all nine tables exact twice, zero repeat inserts, all 64 table counts and schema match. 25 complete Auto-Trend series, 725 annual reconciliations, seven real integrated Ember pairs. 112 original snapshot identities, prior content fingerprints unchanged. Backup VERIFYONLY and checksum verified; no actual restore. Frozen export load only; full raw extraction replay remains open. Next [B03F0](B03F0_CAPACITY_20261205.md).
