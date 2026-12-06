# Category 4 — bounded disk SQL replay (2026-12-06)

Status: candidate, 4 local unittest methods PASS, partial evidence fixture PASS. Real SQL batched gate not yet executed. Supersedes the laptop execution of [full matrix candidate](S06_SPLIT_MATRIX_CANDIDATE_20261206.md), not the requirement for a cumulative database gate later.

## Owner preflight

Full candidate runner integrity PASS; exited 2 before normalization or SQL due to 35 GiB free-space threshold. Owner terminal evidence, not ZIP independently inspected: WDS_CAT4_NATIVE_FULL_20261206-150639-887496_EVIDENCE.zip, reported SHA256 feac41121b0ec302ba9770b2d756478367a8c4cceeb6ce5017434fe99ffb9fdc. Laptop C: 21.4 GiB free, Docker data backing VHDX on C: 24.45 GiB allocated; 3 images, 0 containers, 0 local volumes, 18 build cache entries. No cleanup or prune requested. Docker virtual free space is not physical host free space.

## Revised execution

Reuse all three existing pinned archives and same normalizer cache. Split each of the 11 native matrices into whole-series contiguous batches of at most 2,500,000 physical positions. Preserve original series row IDs, axes and tokens. Full partition census and source matrix hash checked before SQL. One isolated container, one temporary database (data 2048 MiB cap; log 1024 MiB cap, SIMPLE recovery), 3 GiB RAM / 2 CPUs. Recreate only candidate tables between batches to reuse allocated space. No other containers, images, databases or archives modified. Remove only created container and attached anonymous volumes. VHDX may remain expanded; no automatic compaction.

Start with at least 16 GiB on cache/output/backing volumes; stop guard at 12 GiB on host and Docker filesystem before/after batches and every 250,000 inserted physical rows. Guard is not a guarantee of absolute free space, since tempdb, Docker overhead and other processes can grow between checks. Stop with partial evidence rather than bypass limits.

Read each batch back twice; hash full matrix reconstructed from SQL across batch boundaries both times, match frozen exact original digest, verify original row ranges, numeric/missing census, direct study-count parity, constraints and exact decimal projections. Expected 69,917,722 physical positions, 42,615,214 numeric rows, 27,302,508 missing positions, 405,782 missing runs. No sampling. This is sequential coverage proof, NOT simultaneous full-volume storage or cross-batch join/performance proof, idempotent canonical load or S09. Definitive cumulative build remains coordinated with chat 11 on fixed PC. No new numbered migration.

## Code

- [run_cat4_native_batched_gate.py](run_cat4_native_batched_gate.py): SHA256 466444e507c00c724c5f3dbf7f41a699e0f912761e66165d7841dba1cf3e814e.
- [cat4_batched_matrix_gate.py](cat4_batched_matrix_gate.py): SHA256 90204c153ecbad11dc1f4a24bf9d61895d48a297b556197ccc9f717282940ba2.
- [cat4_split_matrix_gate.py](cat4_split_matrix_gate.py): revised reusable helpers, SHA256 ecdced1b135204930e7d96a79b5288e35230f13944de58318299bacaaf79f364; prior full runner still stages immutable earlier blob.
- [test_cat4_batched_matrix_gate.py](test_cat4_batched_matrix_gate.py): SQLite reconstruction across two batches twice, original ordinals, invalid full digest and too-small batch rejection. Existing 3 fixture methods plus new method PASS. All candidate Python sources compiled. Missing-archive fixture generates PARTIAL ZIP with CRC PASS. No real SQL execution performed locally.

Owner runs the batched wrapper with --repo, --downloads and same --cache as previous attempt. Required output WDS_CAT4_NATIVE_BATCHED_*_EVIDENCE.zip. Success CAT4_NATIVE_BATCHED_OWNER_PASS_REVIEW_PENDING. Partial report preserves completed batch evidence; normalized cache reusable, no automatic skip of prior SQL batches. Review before certification. Category remains 1/7 S09.

[Full batched SQL owner PASS](S06_BATCHED_OWNER_PASS_20261206.md): 35/35 batches, 11/11 matrices, 69,917,722 physical positions, double exact reconstruction, zero unprojectable numerics; independent evidence review PASS. No simultaneous cumulative build or new S09.
