# Category 4 — full Eurostat split-matrix candidate gate (2026-12-06)

Status: **candidate implemented, local fixture PASS, full SQL Server owner gate pending.** No new S09, no canonical migration, no main modifications. Builds on [real SQL sample review](S05_STORAGE_OWNER_PASS_20261206.md).

## Scope

All 11 frozen non-oil Eurostat matrices, 69,917,722 native positions. Expected 42,615,214 numeric rows and 405,782 missing runs. Keep direct numeric facts and separate missing intervals, exact source token, period axis, native series identity and pinned header. DECIMAL(38,12) only for exactly representable numeric values; otherwise NULL projection with original numeric token retained. No rounding or zero filling. Direct numeric view joins by equality; full native reconstruction by ordered intervals. The study-country/year check is a diagnostic position count, not a harmonized analytical join.

## Implementation and local evidence

- [cat4_split_matrix_gate.py](cat4_split_matrix_gate.py), SHA256 0d837b95e0e222651c2e5b0e6a6d73d6c1d3a1c5311289fd7e5562850fff771e.
- [test_cat4_split_matrix_gate.py](test_cat4_split_matrix_gate.py), SHA256 6921a13bab11d28abb68f0ef4b60d17e320f6840a75a3d9ac3d5eda08cd77607: 3 unittest methods PASS, exact decimal projection including out-of-range values and zero, six malformed-run cases, SQLite double readback, altered projection/token/overlap rejection with rollback, repeat staging rejection.
- [run_cat4_native_full_gate.py](run_cat4_native_full_gate.py), SHA256 4078d5d9882443f8608f1a078979c6dfeaca55702a8a96d54f5154e10fffaa10: compile PASS and missing-capacity prerequisite produces PARTIAL evidence ZIP with valid CRC. SQL Server path is not locally executed.

## Owner run

Use existing three exact original archives from Downloads and Python 3.11 pyodbc with ODBC Driver 18. No new retrieval. Start Docker Linux. Minimum 35 GiB available on output/cache volumes; separately ensure Docker backing disk has physical free space. Isolated uniquely named Docker container, 3 GiB RAM, 2 CPUs, loopback-only random port; disposable scratch database data cap 12 GB, log cap 4 GB, periodic 20 GiB output and Docker filesystem guards. Host free-space checks do not prove the actual Windows VHD backing volume. No interaction with the separate persistent build.

Runner stages exact blobs from Git, checks raw archives and fixture, creates or reuses validated full native gzip cache. Full SQL loads in streaming batches, validates every original matrix digest and decimal projection twice, exact native position and missing-run census, FK/CHECK trust and direct study-position count. Partial per-flow evidence retained and returned as ZIP. Only the new container is removed. No final registry binding or canonical migration, no persistent atomic/idempotent loader proof (batch commits intentionally confined to disposable database). No S09 until those gates, semantic selections, remaining sources and documentation complete.

Required output: WDS_CAT4_NATIVE_FULL_*_EVIDENCE.zip. On success CAT4_NATIVE_FULL_OWNER_PASS_REVIEW_PENDING; review actual evidence before promoting the model.

Next after full gate: integrate canonical source registry and loaders, finish ISTAT/document/oil scopes, publication and Cat4 completion under the phase closure plan.

[Low-disk sequential SQL gate](S06_BATCHED_DISK_GATE_20261206.md): laptop preflight stopped before SQL, revised batch coverage candidate tested locally; full simultaneous build still required. No new S09.
